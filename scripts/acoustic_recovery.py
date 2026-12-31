"""Diagnostic AI Feynman replay with one pinned-source branch correction."""

import argparse
from collections import Counter
from importlib import import_module
import inspect
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness import native_fit
from scripts import acoustic_fit as original


METHOD = "aifeynman"
BRANCH = "results_gen_sym.dat"
TARGET = f'np.loadtxt("{BRANCH}", dtype="str")'
REPAIR = "_local_gen_sym_candidates()"
LIMIT = 240


def candidates(directory, loader, counters):
    """An absent branch artifact contributes zero candidates."""
    expected = directory / BRANCH
    try:
        return loader(expected, dtype="str")
    except FileNotFoundError as exc:
        if expected.is_file() or not exc.args or exc.args[0] != f"{expected} not found.":
            raise
        counters["absent_generalized_symmetry_frontiers"] += 1
        return ()


def patch_source(caller, counters):
    source = inspect.getsource(caller.run_AI_all)
    if source.count(TARGET) != 1:
        raise native_fit.NativeUnavailable("Expected exactly one pinned generalized symmetry read.")
    # Compile just the checked function into the existing module globals. This retains
    # the recursive caller and every native budget, including this branch's own limit.
    caller._local_gen_sym_candidates = lambda: candidates(Path("."), caller.np.loadtxt, counters)
    code = compile(source.replace(TARGET, REPAIR), caller.__file__, "exec")
    exec(code, vars(caller))


def worker():
    base_engine = native_fit._feynman_engine
    base_fit = native_fit._fit
    implementation, version, settings, base_solver = native_fit._METHODS[METHOD]
    counters = Counter(absent_generalized_symmetry_frontiers=0)
    failure = {}

    def configure(seed):
        engine, runtime = original._with_integer_epochs(*base_engine(seed))
        caller = import_module("aifeynman.S_run_aifeynman")
        patch_source(caller, counters)
        runtime.update(engineering_replay=True, guarded_read=BRANCH)
        return engine, runtime

    def solver(*args):
        try:
            return base_solver(*args)
        except Exception as exc:
            frame = exc.__traceback__
            while frame.tb_next:
                frame = frame.tb_next
            function = frame.tb_frame.f_code
            failure.update(type=type(exc).__name__, file=Path(function.co_filename).name,
                           line=frame.tb_lineno, function=function.co_name)
            raise

    def record(payload):
        outcome = base_fit(payload)
        outcome.setdefault("diagnostics", {}).update(counters)
        if failure:
            outcome["diagnostics"]["exception_site"] = failure
        return outcome

    settings.update(original.BUDGETS[METHOD])
    native_fit._METHODS[METHOD] = (implementation, version, settings, solver)
    native_fit._fit = record
    native_fit._feynman_engine = configure
    native_fit.main()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("train_csv", type=Path)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--seed", type=int, choices=original.SEEDS)
    args = parser.parse_args()
    if args.ledger.exists():
        raise FileExistsError(args.ledger)
    previous = original.__file__
    try:
        # Reuse original record, feature, seed and training digest contracts.
        original.__file__ = __file__
        result = original.fit(args.train_csv, LIMIT, METHOD, args.seed)
    finally:
        original.__file__ = previous
    result["engineering_replay"] = {"scope": "diagnostic native failure recovery",
                                    "guarded_read": BRANCH}
    with args.ledger.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    # The existing runtime dispatcher supplies two anonymous JSON file paths.
    if len(sys.argv) == 3 and Path(sys.argv[1]).name == "input.json":
        worker()
    else:
        main()
