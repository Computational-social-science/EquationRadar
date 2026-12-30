"""Probe the pinned pretrained epoch failure on a tiny synthetic table."""

from __future__ import annotations

from contextlib import chdir, redirect_stderr, redirect_stdout
from hashlib import sha256
from importlib.util import find_spec
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import traceback

from bench_harness import native_fit
from scripts.check_feynman_epochs import check


def _probe() -> dict[str, object]:
    spec = find_spec("aifeynman")
    if spec is None or spec.origin is None:
        raise RuntimeError("The pinned AI Feynman package is unavailable.")
    package = Path(spec.origin).resolve().parent
    sources = {name: (package / name).read_bytes() for name in native_fit.FEYNMAN_SOURCE}
    evidence = check(sources)
    trainer_path = package / "S_NN_train.py"
    range_line = evidence["source_lines"][trainer_path.name]["range(epochs)"]
    if range_line != 119:
        raise RuntimeError("Unexpected trainer source location.")

    seed = 182
    _, runtime = native_fit._feynman_engine(seed)
    import numpy as np
    import torch
    from aifeynman.S_NN_train import NN_train

    if Path(NN_train.__code__.co_filename).resolve() != trainer_path:
        raise RuntimeError("The imported trainer does not match the verified source.")

    rows = [(i / 12, (i % 4 + 1) / 4) for i in range(1, 13)]
    table = np.array([(x, y, 1 + x + 2 * y) for x, y in rows])
    np.savetxt("checkpoint.txt", table)
    np.savetxt("two_inputs.txt", table)
    np.savetxt("one_input.txt", table[:, [0, 2]])

    # Initialize both arms from the same locally generated weights.
    # The trainer creates the two subdirectories. Its normal caller creates results.
    Path("results").mkdir(exist_ok=True)
    weights = Path("results/NN_trained_models/models")
    checkpoint = weights / "checkpoint.txt.h5"
    NN_train("./", "checkpoint.txt", epochs=1, N_red_lr=1)
    digest = sha256(checkpoint.read_bytes()).hexdigest()
    options = {"lrs": 1e-3, "N_red_lr": 3, "pretrained_path": str(checkpoint)}
    half_epochs = native_fit.FEYNMAN["NN_epochs"] / 2

    torch.manual_seed(seed)
    try:
        NN_train("./", "two_inputs.txt", epochs=half_epochs, **options)
    except TypeError as exc:
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        if (
            frame.name != "NN_train"
            or frame.lineno != range_line
            or Path(frame.filename).resolve() != trainer_path
        ):
            raise
    else:
        raise RuntimeError("The pretrained float arm returned successfully.")

    torch.manual_seed(seed)
    result = NN_train("./", "two_inputs.txt", epochs=int(half_epochs), **options)
    if not isinstance(result, torch.nn.Module) or not (weights / "two_inputs.txt.h5").is_file():
        raise RuntimeError("The pretrained integer arm did not train.")

    result = NN_train("./", "one_input.txt", epochs=half_epochs, **options)
    if type(result) is not int or result != 0 or (weights / "one_input.txt.h5").exists():
        raise RuntimeError("The one-input arm did not bypass training.")
    if sha256(checkpoint.read_bytes()).hexdigest() != digest:
        raise RuntimeError("The shared checkpoint changed.")

    return {
        "status": "passed",
        "scope": "synthetic conditional trainer probe",
        "versions": {name: runtime[name] for name in ("aifeynman", "numpy", "sympy", "torch")}
        | {"python": sys.version.split()[0]},
        "source_sha256": evidence["source_sha256"],
        "checkpoint_sha256": digest,
        "float_epoch_arm": {"exception": "TypeError", "file": trainer_path.name, "line": range_line},
        "integer_epoch_arm": "trained",
        "one_input_arm": "skipped training",
    }


def main() -> None:
    sys.addaudithook(native_fit._deny_network)
    os.environ.update(dict.fromkeys(native_fit.THREAD_KEYS, "1"))
    os.environ.update(CUDA_VISIBLE_DEVICES="", MPLBACKEND="Agg", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1")
    try:
        with TemporaryDirectory(prefix="feynman-trainer-probe-") as scratch, chdir(scratch):
            os.environ["MPLCONFIGDIR"] = str(Path(scratch).resolve())
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                result = _probe()
    except (Exception, SystemExit) as exc:
        print(json.dumps({"status": "failed", "error_type": type(exc).__name__}))
        raise SystemExit(1) from None
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
