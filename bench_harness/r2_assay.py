"""Frozen-file entry point for the R2 scalar known-law recovery assay."""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from pathlib import Path

from .metrics import (
    Expression,
    ExpressionError,
    ast_complexity,
    evaluate_rows,
    parse_expression,
    score_predictions,
    tree_edit_distance,
)
from .r2_exact import decimal_fraction, judge_formula, judge_parsed
from .r2_ledger import (
    ARMS,
    BANDS,
    EXPOSURE,
    MAX_SLOTS,
    NOISE,
    OUTCOMES,
    RESOURCES,
    SCHEMA,
    AuditError,
    digest,
    manifest_bytes,
    object_sha256,
    parse_json,
    read_frozen,
    reconcile,
    record_provenance,
    records_bytes,
    require,
    sha256,
    training_payload,
    validate_manifest,
)

__all__ = [
    "AuditError", "evaluate", "evaluate_files", "judge_formula", "make_example",
    "manifest_bytes", "records_bytes", "training_payload",
]


def _constant(value: Fraction) -> Expression:
    return Expression("number", value=value)


def _affine(expression: Expression, scale: Fraction, offset: Fraction) -> Expression:
    if scale != 1:
        expression = Expression("*", (_constant(scale), expression))
    if offset:
        expression = Expression("+", (expression, _constant(offset)))
    return expression


def _substitute(expression: Expression, value: Expression) -> Expression:
    if expression.operator == "variable":
        return value
    return Expression(
        expression.operator,
        tuple(_substitute(operand, value) for operand in expression.arguments),
        expression.value,
    )


def _original_expression(submitted: Expression, affine: dict) -> Expression:
    x = Expression("variable", value="x")
    x_masked = _affine(x, affine["input_scale"], affine["input_offset"])
    original = _substitute(submitted, x_masked)
    inverse_scale = 1 / affine["target_scale"]
    return _affine(original, inverse_scale, -affine["target_offset"] * inverse_scale)


def _score_band(expression, case: dict, name: str, limits: dict) -> dict:
    rows = case["rows"][name]
    truth = [float(decimal_fraction(row["y"])) for row in rows]
    xs = [{"x": float(decimal_fraction(row["x"]))} for row in rows]
    tolerance = float(decimal_fraction(limits["relative_error"][name]))
    predictions = evaluate_rows(expression, xs)
    metrics = score_predictions(truth, predictions, [tolerance])
    groups = {row["group"] for row in rows}
    incomplete = {row["group"] for row, pred in zip(rows, predictions, strict=True) if pred is None}
    numeric_pass = (
        metrics.predicted == metrics.total
        and metrics.nmse is not None
        and metrics.nmse <= float(decimal_fraction(limits["nmse"][name]))
        and metrics.all_points_acc[tolerance] == 1
    )
    verdict = judge_parsed(expression, case["reference"], case["bands"][name])
    return {
        "verdict": verdict,
        "rows": metrics.total,
        "finite_predictions": metrics.predicted,
        "nonfinite_predictions": metrics.total - metrics.predicted,
        "groups": len(groups),
        "fully_predicted_groups": len(groups - incomplete),
        "nmse": metrics.nmse,
        "nmse_undefined": metrics.nmse_undefined,
        "all_points_acc": metrics.all_points_acc[tolerance],
        "pointwise_acc": metrics.pointwise_acc[tolerance],
        "numeric_pass": numeric_pass,
    }


def _score_candidate(formula: str, case: dict, limits: dict) -> dict:
    try:
        submitted = parse_expression(formula, ["x0"])
    except ExpressionError:
        return {
            "bands": {
                name: {
                    "verdict": "syntax_error",
                    "rows": len(case["rows"][name]),
                    "finite_predictions": 0,
                    "nonfinite_predictions": 0,
                    "groups": len({row["group"] for row in case["rows"][name]}),
                    "fully_predicted_groups": 0,
                    "nmse": None,
                    "nmse_undefined": "syntax_error",
                    "all_points_acc": 0,
                    "pointwise_acc": 0,
                    "numeric_pass": False,
                }
                for name in BANDS
            },
            "strict": False,
            "domain_verdict": "syntax_error",
            "exact": False,
            "possible_strict": False,
            "search_ast_nodes": None,
            "original_ast_nodes": None,
            "original_ted": None,
        }
    expression = _original_expression(submitted, case["affine"])
    bands = {name: _score_band(expression, case, name, limits) for name in BANDS}
    domain = (case["bands"]["low"][0], case["bands"]["high"][1])
    domain_verdict = judge_parsed(expression, case["reference"], domain)
    exact = domain_verdict == "exact" and all(band["verdict"] == "exact" for band in bands.values())
    numeric = all(band["numeric_pass"] for band in bands.values())
    unrefuted = ("exact", "unresolved_proof")
    possible = numeric and domain_verdict in unrefuted and all(band["verdict"] in unrefuted for band in bands.values())
    return {
        "bands": bands,
        "strict": exact and numeric,
        "domain_verdict": domain_verdict,
        "exact": exact,
        "possible_strict": possible,
        "search_ast_nodes": ast_complexity(submitted),
        "original_ast_nodes": ast_complexity(expression),
        "original_ted": tree_edit_distance(expression, case["reference"]),
    }


def _score_attempt(record: dict, case: dict, limits: dict) -> dict:
    scores = [_score_candidate(formula, case, limits) for formula in record["archive"]]
    selected = record["selected"]
    chosen = None if selected is None else scores[record["archive"].index(selected)]
    return {
        "status": record["status"],
        "reason": record["reason"],
        "selected": chosen,
        "joint": bool(chosen and chosen["strict"]),
        "possible_joint": bool(chosen and chosen["possible_strict"]),
        "archive_hit": any(candidate["strict"] for candidate in scores),
        "archive_exact_hit": any(candidate["exact"] for candidate in scores),
        "archive_possible_hit": any(candidate["possible_strict"] for candidate in scores),
        "archive_count": len(scores),
    }


def _family_summary(scores: list[dict], scheduled: int) -> dict:
    return {
        "scheduled": scheduled,
        "joint": sum(score["joint"] for score in scores),
        "possible_joint": sum(score["possible_joint"] for score in scores),
        "archive_hits": sum(score["archive_hit"] for score in scores),
        "archive_exact_hits": sum(score["archive_exact_hit"] for score in scores),
        "execution": dict(Counter(score["status"] for score in scores)),
    }


def _stratum(manifest: dict, noise: str, issues: list, index: dict, principals: dict, attempts: dict) -> dict:
    scheduled = sum(slot["noise_sigma"] == noise for slot in index.values())
    observed = Counter(
        record["status"] for record in principals.values() if record["noise_sigma"] == noise
    )
    by_arm = {}
    for arm in ARMS:
        by_family = {}
        for family in manifest["family_partitions"]["confirmation"]:
            family_cases = {key for key, case in manifest["cases"].items() if case["family_id"] == family}
            scores = [
                attempts[slot_id] for slot_id, slot in index.items()
                if slot_id in attempts and slot["case_id"] in family_cases
                and slot["arm"] == arm and slot["noise_sigma"] == noise
            ]
            denominator = len(family_cases) * manifest["n_runs"]
            by_family[family] = _family_summary(scores, denominator)
        total = {
            count: sum(family[count] for family in by_family.values())
            for count in ("scheduled", "joint", "possible_joint", "archive_hits", "archive_exact_hits")
        }
        outcomes = Counter()
        for family in by_family.values():
            outcomes.update(family["execution"])
        total["execution"] = {status: outcomes[status] for status in OUTCOMES}
        total["families"] = by_family
        total["family_mean"] = None if issues else {
            label: sum(Fraction(family[label], family["scheduled"]) for family in by_family.values()) / len(by_family)
            for label in ("joint", "possible_joint")
        }
        by_arm[arm] = total
    contrast = None
    if not issues:
        router, fixed = (by_arm[arm]["family_mean"] for arm in ARMS)
        contrast = {
            "estimate": float(router["joint"] - fixed["joint"]),
            "unresolved_lower": float(router["joint"] - fixed["possible_joint"]),
            "unresolved_upper": float(router["possible_joint"] - fixed["joint"]),
        }
        for summary in by_arm.values():
            summary["family_mean"] = {name: float(rate) for name, rate in summary["family_mean"].items()}
    return {
        "verified": not issues, "issues": issues, "scheduled_slots_in_manifest": scheduled,
        "denominator": sum(arm["scheduled"] for arm in by_arm.values()),
        "observed_principals": {status: observed[status] for status in OUTCOMES},
        "scored_principals": sum(slot_id in attempts and slot["noise_sigma"] == noise for slot_id, slot in index.items()),
        "arms": by_arm, "contrast": contrast,
    }


def evaluate(manifest: dict, records: list[dict]) -> dict:
    """Run the scalar assay in memory. Use evaluate_files for frozen artifacts."""
    prepared, index, issues = validate_manifest(manifest)
    principals, retries = reconcile(records, manifest, index, issues)
    clean_records = [record for record in principals.values() if not issues[record["noise_sigma"]]]
    work = sum(
        len(record["archive"]) * sum(len(prepared[record["case_id"]]["rows"][name]) for name in BANDS)
        for record in clean_records
    )
    require(work <= 1_000_000, "Scalar assessor point-check limit exceeded.")
    attempts = {
        record["slot_id"]: _score_attempt(record, prepared[record["case_id"]], manifest["limits"])
        for record in clean_records
    }
    return {
        "schema": SCHEMA,
        "study": manifest["study"],
        "phase": manifest["phase"],
        "verification_scope": "manifest-and-ledger-reconciliation",
        "strata": {noise: _stratum(manifest, noise, issues[noise], index, principals, attempts) for noise in NOISE},
        "attempts": attempts,
        "retries": retries,
    }


def evaluate_files(
    manifest_path: str | Path,
    records_path: str | Path,
    *,
    expected_manifest_sha256: str,
    expected_records_sha256: str,
    expected_score_sha256: str | None = None,
) -> dict:
    """Verify out-of-band byte hashes, audit and independently derive scores."""
    manifest_raw = read_frozen(manifest_path, expected_manifest_sha256, "manifest")
    records_raw = read_frozen(records_path, expected_records_sha256, "ledger")
    require(not records_raw or records_raw.endswith(b"\n"), "Ledger must end in a newline.")
    manifest = parse_json(manifest_raw)
    require(records_raw.count(b"\n") <= MAX_SLOTS * 3, "Ledger exceeds its record cap.")
    records = [parse_json(line) for line in records_raw.splitlines()]
    result = evaluate(manifest, records)
    result["inputs"] = {"manifest_sha256": expected_manifest_sha256, "records_sha256": expected_records_sha256}
    result_hash = sha256(manifest_bytes(result))
    if expected_score_sha256 is not None:
        digest(expected_score_sha256, "score")
        require(result_hash == expected_score_sha256, "Independently recomputed score SHA-256 mismatch.")
    return result


def _example_case(index: int) -> dict:
    coordinates = {"train": [-1, 1], "inner": [-0.75, 0.75], "id": [-0.5, 0.5], "low": [-2, -1.5], "high": [1.5, 2]}
    slope, offset = index + 1, index
    target = f"{slope}*x+{offset}"
    rows = {
        name: [
            {"group": f"g{index}-{name}-{i}", "x": x, "y": slope * x + offset}
            for i, x in enumerate(points)
        ]
        for name, points in coordinates.items()
    }
    affine = {"input_scale": 2, "input_offset": 1, "target_scale": 1, "target_offset": 0}
    views = {
        level: [
            [2 * row["x"] + 1, float(decimal_fraction(row["y"]) + Fraction(level) * draw)]
            for row, draw in zip(rows["train"], [1, -1], strict=True)
        ]
        for level in NOISE
    }
    return {
        "family_id": f"family-{index}", "equation_id": f"equation-{index}", "variant_id": "v0", "split_id": "s0",
        "split_sha256": object_sha256(rows), "transform": affine, "transform_sha256": object_sha256(affine),
        "reference": target, "train_interval": [-1, 1],
        "bands": {"id": [-0.5, 0.5], "low": [-2, -1.4], "high": [1.4, 2]},
        "rows": rows, "training_views": views, "input_sha256": {noise: sha256(training_payload(view)) for noise, view in views.items()},
        "noise_seed": index + 100, "noise_draw_sha256": object_sha256(["1", "-1"]),
    }


def make_example() -> tuple[dict, list[dict]]:
    """Build an open synthetic all-success fixture with no sealed source material."""
    fixture_hash = object_sha256("r2-public-fixture")
    arms = {
        arm: {
            "tool": arm, "version": "v1", "commit_sha256": fixture_hash,
            "config_sha256": object_sha256(arm), "initial_state_sha256": fixture_hash,
        }
        for arm in ARMS
    }
    cases = {f"case-{i}": _example_case(i) for i in (1, 2)}
    manifest = {
        "schema": SCHEMA, "study": "r2-public-fixture", "phase": "synthetic_smoke",
        "board": "known_law_recovery", "anon_tier": "C", "arms": arms, "seeds": [7, 17], "n_runs": 2,
        "noise_levels": list(NOISE), "budgets": dict.fromkeys(RESOURCES, 1000),
        "limits": {
            "archive_max": 5, "nmse": dict.fromkeys(BANDS, "0.001"),
            "relative_error": dict.fromkeys(BANDS, "0.01"), "scientific_restrictions": "none",
        },
        "provenance": {
            "harness_sha256": fixture_hash, "judge_sha256": fixture_hash,
            "schedule_source_sha256": fixture_hash, "runtime_sha256": fixture_hash,
            "grammar_sha256": fixture_hash, "runner_contract_sha256": fixture_hash,
            "hardware_allocation_sha256": fixture_hash,
        },
        "family_partitions": {"development": ["family-0"], "pilot": [], "confirmation": ["family-1", "family-2"]},
        "cases": cases, "schedule": [],
    }
    records = []
    for case_id, formula in (("case-1", "x0"), ("case-2", "1.5*x0+0.5")):
        for arm in ARMS:
            for noise in NOISE:
                for run_index, seed in enumerate(manifest["seeds"]):
                    slot = {
                        "slot_id": f"s{len(records):03}", "case_id": case_id, "arm": arm,
                        "noise_sigma": noise, "run_index": run_index, "seed": seed,
                    }
                    manifest["schedule"].append(slot)
                    records.append({
                        **slot, "attempt": 1, "retry_of": None, "retry_reason": None, "reason": None, "status": "delivered",
                        "selected": formula, "archive": [formula], "usage": dict.fromkeys(RESOURCES, 1),
                        "exposure": EXPOSURE.copy(),
                    })
    manifest_id = object_sha256(manifest)
    for slot, record in zip(manifest["schedule"], records, strict=True):
        record["provenance"] = record_provenance(manifest, slot, manifest_id)
    return manifest, records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("records", type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--records-sha256", required=True)
    parser.add_argument("--score-sha256")
    args = parser.parse_args()
    try:
        result = evaluate_files(
            args.manifest, args.records,
            expected_manifest_sha256=args.manifest_sha256,
            expected_records_sha256=args.records_sha256,
            expected_score_sha256=args.score_sha256,
        )
    except (AuditError, OSError) as exc:
        parser.exit(2, f"R2 assay rejected input: {exc}\n")
    print(manifest_bytes(result).decode("ascii"), end="")
    return 0 if all(s["verified"] for s in result["strata"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
