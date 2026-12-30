"""Training-only solver dispatch, isolation, and formula validation."""

from __future__ import annotations

import ctypes
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PurePosixPath

from .metrics import EvaluationError, ExpressionError, evaluate, parse_expression

METHODS = (
    "linear", "quadratic", "sparse", "power", "exponential", "reciprocal",
    "pysr", "operon", "aifeynman",
)
_NATIVE = frozenset(METHODS[6:])
_WORKER = Path(__file__).resolve().with_name("route_worker.py")
_NATIVE_WORKER = _WORKER.with_name("native_fit.py")
_MAX_ROWS = 100_000
_MAX_FEATURES = 16
_MAX_OUTPUT = 64 * 1024
_STATUSES = frozenset(("ok", "unavailable", "timeout", "failed", "unsupported"))
_THREADS = dict.fromkeys(
    (
        "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
        "BLIS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS",
        "JULIA_NUM_THREADS", "PYTHON_JULIACALL_THREADS",
    ),
    "1",
)
_ENV_KEYS = (
    "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "USERPROFILE",
    "APPDATA", "LOCALAPPDATA", "HOME", "LANG", "LC_ALL",
)


class RuntimeUnavailable(ValueError):
    """No configured runtime can launch the requested native solver."""


def _issue(status, reason):
    return {"status": status, "reason": reason}


def _numbers(values, n_rows):
    return (
        isinstance(values, list) and len(values) == n_rows
        and all(type(value) in (int, float) and math.isfinite(value) for value in values)
    )


def _input_problem(features, targets, seed):
    if type(seed) is not int or not 0 <= seed < 2**32:
        return "Seed must be an unsigned 32-bit integer."
    if not isinstance(targets, list) or not 1 <= len(targets) <= _MAX_ROWS:
        return "Training row count is outside the solver budget."
    if not isinstance(features, dict) or not 1 <= len(features) <= _MAX_FEATURES:
        return "Training feature count is outside the solver budget."
    if list(features) != [f"x{i}" for i in range(len(features))]:
        return "Training aliases must be unique, contiguous and ordered starting at x0."
    try:
        if _numbers(targets, len(targets)) and all(_numbers(values, len(targets)) for values in features.values()):
            return None
    except OverflowError:
        pass
    return "Training arrays must have equal lengths and contain only finite real numbers."


def _bounded_json(path):
    with path.open("rb") as stream:
        raw = stream.read(_MAX_OUTPUT + 1)
    if len(raw) > _MAX_OUTPUT:
        raise ValueError("JSON file exceeds the byte budget.")
    return json.loads(raw)


def _runtime_entry(entry):
    if not isinstance(entry, dict):
        raise ValueError
    python, distro, env = entry.get("python"), entry.get("wsl"), entry.get("env", {})
    if not isinstance(python, str) or not python or "\0" in python:
        raise ValueError
    prefix = ("JULIA_", "PYTHON_JULIAPKG_", "PYTHON_JULIACALL_")
    if not isinstance(env, dict) or any(
        not key.startswith(prefix) or not key.isascii() or not key.replace("_", "").isalnum()
        or not isinstance(value, str) or "\0" in value
        for key, value in env.items()
    ):
        raise ValueError
    return python, distro, env


def _runtime(method):
    config = os.environ.get("EQUATIONRADAR_RUNTIMES")
    if not config:
        raise RuntimeUnavailable("No trusted native runtime configuration was supplied.")
    try:
        path = Path(config)
        if not path.is_absolute():
            raise ValueError
        options = _bounded_json(path)
        entry = options.get(method) if isinstance(options, dict) else None
        python, distro, env = _runtime_entry(entry)
        if distro is not None:
            if os.name != "nt" or not isinstance(distro, str) or not distro or "\0" in distro:
                raise ValueError
            if not PurePosixPath(python).is_absolute():
                raise ValueError
        elif not Path(python).is_absolute() or not Path(python).is_file():
            raise ValueError
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise RuntimeUnavailable("Configured native runtime is missing or invalid.") from exc
    if not _NATIVE_WORKER.is_file():
        raise RuntimeUnavailable("Native solver worker is unavailable.")
    return python, distro, env


class _WindowsJob:
    """Own the solver and its local descendants from input release through cleanup."""

    def __init__(self):
        from ctypes import wintypes

        class BasicLimits(ctypes.Structure):
            _fields_ = [
                ("per_process_time", ctypes.c_longlong), ("per_job_time", ctypes.c_longlong),
                ("flags", wintypes.DWORD), ("min_working_set", ctypes.c_size_t),
                ("max_working_set", ctypes.c_size_t), ("active_processes", wintypes.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                ("scheduling", wintypes.DWORD),
            ]

        class ExtendedLimits(ctypes.Structure):
            _fields_ = [
                ("basic", BasicLimits), ("io_counters", ctypes.c_ulonglong * 6),
                ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
                ("peak_process_memory", ctypes.c_size_t), ("peak_job_memory", ctypes.c_size_t),
            ]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self._create = kernel.CreateJobObjectW
        self._create.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self._create.restype = wintypes.HANDLE
        self._set = kernel.SetInformationJobObject
        self._set.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self._set.restype = wintypes.BOOL
        self._assign = kernel.AssignProcessToJobObject
        self._assign.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self._assign.restype = wintypes.BOOL
        self._close = kernel.CloseHandle
        self._close.argtypes = [wintypes.HANDLE]
        self._close.restype = wintypes.BOOL
        self.handle = self._create(None, None)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self._set(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            error = ctypes.get_last_error()
            self.close()
            raise ctypes.WinError(error)

    def attach(self, process):
        if not self._assign(self.handle, int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self._close(self.handle)
            self.handle = None


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise subprocess.TimeoutExpired("solver", 0)
    return remaining


def _linux_command(python, distro, native_env, source, output, deadline, env):
    wsl = Path(env.get("SYSTEMROOT", "C:/Windows")) / "System32" / "wsl.exe"
    prefix = [str(wsl), "--distribution", distro, "--cd", "/", "--exec"]

    def translate(path):
        result = subprocess.run(
            [*prefix, "/usr/bin/wslpath", "-a", str(path)], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=_remaining(deadline),
            env=env, check=False,
        )
        if result.returncode or len(result.stdout) > 4096:
            raise RuntimeUnavailable("WSL runtime or path translation is unavailable.")
        try:
            translated = result.stdout.decode("utf-8").strip()
        except UnicodeError as exc:
            raise RuntimeUnavailable("WSL did not return a UTF-8 file path.") from exc
        if not translated.startswith("/") or any(c in translated for c in "\r\n\0"):
            raise RuntimeUnavailable("WSL did not return an absolute file path.")
        return translated

    script, train, result = map(translate, (_NATIVE_WORKER, source, output))
    remaining = _remaining(deadline)
    grace = min(3.0, remaining / 4)
    inner_limit = remaining - grace - min(0.25, remaining / 4)
    settings = [f"{key}={value}" for key, value in {**native_env, **_THREADS}.items()]
    return [
        *prefix, "/usr/bin/timeout", f"--kill-after={grace:.6f}s", f"{inner_limit:.6f}s",
        "/usr/bin/env", *settings, python, "-B", script, train, result,
    ]


def _execute(argv, directory, env, staged, source, deadline, *, wsl=False):
    job = _WindowsJob() if os.name == "nt" else None
    process = None
    attached = False
    try:
        _remaining(deadline)
        if wsl:
            staged.replace(source)
        process = subprocess.Popen(
            argv, cwd=Path(directory).parent if wsl else directory, env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=job is None,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        if job is not None:
            job.attach(process)
            attached = True
        if not wsl:
            staged.replace(source)
        return process.wait(timeout=_remaining(deadline))
    finally:
        if job is not None:
            job.close()
            if process is not None and not attached:
                process.kill()
        elif process is not None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if process is not None:
            process.wait()


def _error_code(exc):
    codes = [
        f"{key}={number}"
        for key in ("winerror", "errno")
        if type(number := getattr(exc, key, None)) is int
    ]
    return ", ".join([type(exc).__name__, *codes])


def _cleanup_workspace(workspace, deadline):
    # DrvFs can hold a Windows directory briefly after the WSL launcher exits.
    cleanup_deadline = min(deadline, time.monotonic() + 1.0)
    while True:
        try:
            workspace.cleanup()
            return None
        except FileNotFoundError:
            return None
        except OSError as exc:
            remaining = cleanup_deadline - time.monotonic()
            if getattr(exc, "winerror", None) not in (5, 32, 33) or remaining <= 0:
                return f"Temporary workspace cleanup failed ({_error_code(exc)})."
            time.sleep(min(0.05, remaining))


def _launch(method, payload, deadline):
    env = {key: os.environ[key] for key in _ENV_KEYS if key in os.environ}
    env.update(_THREADS, PYTHONNOUSERSITE="1")
    python, distro, native_env = _runtime(method) if method in _NATIVE else (sys.executable, None, {})
    workspace = tempfile.TemporaryDirectory(prefix="equationradar-fit-")
    try:
        result = _run_worker(method, payload, deadline, Path(workspace.name), env, python, distro, native_env)
    finally:
        cleanup_problem = _cleanup_workspace(workspace, deadline)
    if cleanup_problem and isinstance(result, dict):
        diagnostics = result.get("diagnostics")
        diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
        result["diagnostics"] = {**diagnostics, "workspace_cleanup": cleanup_problem}
    return result


def _run_worker(method, payload, deadline, temp, env, python, distro, native_env):
    source = temp / "input.json"
    staged = temp / "stage.json"
    output = temp / "output.json"
    staged.write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")
    if distro:
        argv = _linux_command(python, distro, native_env, source, output, deadline, env)
    else:
        env.update(native_env)
        env.update(_THREADS)
        env.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp))
        prefix = [sys.executable, "-B", str(_WORKER), str(source), str(output)]
        argv = [*prefix, python, "-B", str(_NATIVE_WORKER), str(source), str(output)] if method in _NATIVE else prefix
    try:
        code = _execute(argv, temp, env, staged, source, deadline, wsl=bool(distro))
    except FileNotFoundError:
        return _issue("unavailable", "Solver interpreter could not be started.")
    if distro and code == 124:
        return _issue("timeout", "WSL solver exceeded its wall-time budget (exit 124).")
    if distro and code == 137:
        return _issue("failed", "WSL solver was forcibly terminated (exit 137, cause unknown).")
    if distro and code == 127:
        return _issue("unavailable", "WSL solver interpreter could not be started.")
    if code:
        return _issue("failed", f"Solver process exited with code {code}.")
    try:
        return _bounded_json(output)
    except (OSError, UnicodeError, ValueError, RecursionError):
        return _issue("failed", "Solver did not return a bounded JSON result.")


def _validated(result, features, deadline):
    status = result.get("status") if isinstance(result, dict) else None
    if not isinstance(status, str) or status not in _STATUSES:
        return _issue("failed", "Solver returned an invalid status.")
    if status != "ok":
        reason = result.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            return _issue("failed", "Solver returned no failure reason.")
        validated = _issue(status, " ".join(reason.split())[:256])
    else:
        formula = result.get("formula")
        try:
            expression = parse_expression(formula, tuple(features))
            for index, values in enumerate(zip(*features.values())):
                if index % 32 == 0:
                    _remaining(deadline)
                evaluate(expression, dict(zip(features, values)))
        except (ExpressionError, EvaluationError):
            return _issue("failed", "Solver returned invalid or non-finite training arithmetic.")
        validated = {"status": "ok", "formula": formula.strip()}
    return {**validated, **_metadata(result)}


def _metadata(result):
    metadata_fields = {}
    for key in ("implementation", "version"):
        value = result.get(key)
        if isinstance(value, str):
            metadata_fields[key] = " ".join(value.split())[:128]
    for key in ("settings", "diagnostics"):
        metadata = result.get(key)
        if isinstance(metadata, dict):
            try:
                if len(json.dumps(metadata, allow_nan=False)) <= 4096:
                    metadata_fields[key] = metadata
            except (ValueError, RecursionError):
                pass
    return metadata_fields


def run_fit(
    method: str, features: dict[str, list[float]], targets: list[float],
    seed: int, timeout: float,
) -> dict:
    """Fit in an isolated process using only finite training data and a fixed seed."""
    start = time.monotonic()
    diagnostics = {"implementation": method if method in METHODS else None, "version": None, "settings": {}}
    if method not in METHODS:
        result = _issue("unsupported", "Unknown solver method.")
    elif type(timeout) not in (int, float) or not 0 < timeout <= 86_400:
        result = _issue("unsupported", "Timeout must be positive and at most one day.")
    elif (problem := _input_problem(features, targets, seed)) is not None:
        result = _issue("unsupported", problem)
    else:
        deadline = start + timeout
        payload = {"method": method, "features": features, "targets": targets, "seed": seed}
        try:
            result = _validated(_launch(method, payload, deadline), features, deadline)
            _remaining(deadline)
        except subprocess.TimeoutExpired:
            result = _issue("timeout", "Solver exceeded its wall-time budget.")
        except RuntimeUnavailable as exc:
            result = _issue("unavailable", str(exc))
        except (OSError, subprocess.SubprocessError) as exc:
            result = _issue("failed", f"Solver process or isolation failed ({_error_code(exc)}).")
    return {**diagnostics, **result, "elapsed_s": time.monotonic() - start}
