"""Synthetic position tasks and a native-extension probe. Never read speech data."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness.route_solvers import _runtime, run_fit
from scripts.measure_speech import STORE, require
from scripts.position_reference import predict

CONTROL = STORE / "position_controls.json"
SEED = 301199

# A .so filename alone does not show that the engine can import its compiled searches.
PROBE = """
import hashlib, importlib, importlib.util, json, pathlib, sys
def deny(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise RuntimeError('The native check must be offline.')
sys.addaudithook(deny)
root = pathlib.Path(importlib.util.find_spec('aifeynman').origin).parent
items = []
for path in sorted(root.glob('_symbolic_regress*.so')):
    module = importlib.import_module('aifeynman.' + path.name.split('.')[0])
    if not callable(module.go):
        raise RuntimeError('Compiled entry point missing.')
    items.append({'extension': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
lib = {line.split(maxsplit=5)[5].strip() for line in pathlib.Path('/proc/self/maps').read_text().splitlines()
       if '/libgfortran.so.5' in line}
if len(items) != 7 or len(lib) != 1:
    raise RuntimeError('Native dependency inventory differs.')
print(json.dumps({'status': 'ok', 'python': sys.version.split()[0],
                  'libgfortran_sha256': hashlib.sha256(pathlib.Path(lib.pop()).read_bytes()).hexdigest(),
                  'extensions': items}))
"""


def preflight():
    """Run inside the same configured Linux interpreter as the training job."""
    python, distro, _ = _runtime("aifeynman")
    command = [python, "-B", "-c", PROBE]
    if distro:
        command = ["wsl.exe", "--distribution", distro, "--cd", "/", "--exec", *command]
    response = subprocess.run(command, stdin=subprocess.DEVNULL, timeout=40,
                              check=True, capture_output=True)
    result = json.loads(response.stdout.strip().splitlines()[-1])
    require(result == json.loads(CONTROL.read_bytes())["native_preflight"],
            "Native extensions or Fortran runtime differ from the registered pilot.")
    return result


def synthetic(case):
    if case not in ("three-exact", "two-uneven", "three-uneven"):
        raise ValueError("Unknown synthetic control.")
    rows = [((k + .5) / 10, 11 + (r*13 + k*7) % 116, ((r+2)*7 + k*13) % 100 / 100)
            for r in range(46) for k in range(10)]
    if case == "three-exact":
        targets = [b + 50*c + 2*a for a, b, c in rows]
    else:
        rows = rows[:203]
        z = 0 if case == "two-uneven" else 5
        targets = [0 if i % 13 == 0 else 2*a + b/17 + z*c + ((i*23) % 17 - 8)/100
                   for i, (a, b, c) in enumerate(rows)]
    n = 2 if case == "two-uneven" else 3
    return {f"x{i}": [row[i] for row in rows] for i in range(n)}, targets


def controls():
    features, y = synthetic("three-exact")
    right = predict("x1 + 50*x2 + 2*x0", features)
    wrong = predict("x1 + 50*x2 - 2*x0", features)
    require(len(y) == 460 and max(abs(a-b) for a, b in zip(y, right, strict=True)) < 1e-10,
            "The known reference is wrong.")
    require(math.fsum((a-b)**2 for a, b in zip(y, wrong, strict=True)) / len(y) > 1,
            "The wrong-signed predictor escaped detection.")
    for case in ("two-uneven", "three-uneven"):
        _, noisy = synthetic(case)
        require(len(noisy) == 203 and noisy.count(0) == 16, "Changed synthetic zero targets.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--wall", type=int, choices=(300, 2100), default=300)
    parser.add_argument("--smoke", choices=("linear", "operon", "aifeynman", "pysr"))
    parser.add_argument("--case", choices=("three-exact", "two-uneven", "three-uneven"),
                        default="three-exact")
    args = parser.parse_args()
    controls()
    if args.preflight or args.smoke == "aifeynman":
        print("Loaded native extensions", len(preflight()["extensions"]))
    if args.smoke:
        x, y = synthetic(args.case)
        result = run_fit(args.smoke, x, y, SEED, args.wall)
        if result["status"] == "ok":
            pred = predict(result["formula"], x)
            result["control_rmse"] = math.sqrt(math.fsum((a-b)**2 for a, b in
                                                        zip(pred, y, strict=True)) / len(y))
        print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
