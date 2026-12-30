"""Check the pinned AI Feynman pretrained epoch conversion offline."""

from __future__ import annotations

import argparse
import ast
from collections.abc import Mapping
from hashlib import sha256
import json
from pathlib import Path

from bench_harness import native_fit


def _expression_line(tree: ast.AST, expression: str) -> int:
    expected = ast.dump(ast.parse(expression, mode="eval").body)
    for node in ast.walk(tree):
        if isinstance(node, ast.expr) and ast.dump(node) == expected:
            return node.lineno
    raise ValueError(f"Pinned source is missing the expected expression {expression!r}.")


def check(sources: Mapping[str, bytes]) -> dict[str, object]:
    """Demonstrate the conditional failure using only verified source and synthetic controls."""
    pins = native_fit.FEYNMAN_SOURCE
    for filename, digest in pins.items():
        if filename not in sources or sha256(sources[filename]).hexdigest() != digest:
            raise ValueError(f"Source digest mismatch for {filename}.")

    caller_file = "S_run_aifeynman.py"
    trainer_file = "S_NN_train.py"
    caller = ast.parse(sources[caller_file], filename=caller_file)
    trainer = ast.parse(sources[trainer_file], filename=trainer_file)
    source_lines = {
        caller_file: {
            expression: _expression_line(caller, expression)
            for expression in (
                "len(data[0]) < 3",
                'path.exists("results/NN_trained_models/models/" + filename + "_pretrained.h5")',
                "NN_epochs / 2",
            )
        },
        trainer_file: {
            expression: _expression_line(trainer, expression)
            for expression in (
                "len(variables) < 5000",
                "epochs * 3",
                "n_variables == 0 or n_variables == 1",
                "range(epochs)",
            )
        },
    }

    configured_epochs = native_fit.FEYNMAN["NN_epochs"]
    if type(configured_epochs) is not int or configured_epochs <= 0:
        raise ValueError("Expected a positive integer NN_epochs setting.")
    # Model the verified guards and operations for a short, synthetic recursive child.
    rows = 12
    multiplier = 3 if rows < 5000 else 1
    reduced_inputs = 3 - 1
    pretrained_epochs = configured_epochs / 2
    loop_epochs = pretrained_epochs * multiplier
    try:
        range(loop_epochs)
    except TypeError:
        exception = "TypeError"
    else:
        raise ValueError("The conditional epoch conversion did not raise TypeError.")

    one_input_columns = (2 - 1) + 1  # One remaining input plus the target.
    return {
        "scope": "synthetic conditional check",
        "source_sha256": dict(pins),
        "source_lines": source_lines,
        "synthetic_rows": rows,
        "conditional_pretrained_branch": {
            "reduced_inputs": reduced_inputs,
            "enters_neural_path": reduced_inputs + 1 >= 3,
            "assuming_checkpoint_load_succeeds": True,
            "configured_epochs": configured_epochs,
            "pretrained_epochs": pretrained_epochs,
            "loop_epochs": loop_epochs,
            "exception": exception,
        },
        "integer_epoch_control": {"range_length": len(range(int(loop_epochs)))},
        "one_input_control": {"skips_neural_path": one_input_columns < 3},
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="Directory containing the pinned Python source files")
    args = parser.parse_args(argv)
    try:
        sources = {name: (args.package / name).read_bytes() for name in native_fit.FEYNMAN_SOURCE}
        result = check(sources)
    except (OSError, ValueError, SyntaxError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
