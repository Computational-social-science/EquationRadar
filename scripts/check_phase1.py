"""Compare frozen synthetic controls with EquationRadar's public R2 assay."""

from __future__ import annotations

import argparse
from functools import partial
from hashlib import sha256
import json
import math
from fractions import Fraction
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bench_harness.r2_assay import (  # noqa: E402
    AuditError,
    evaluate,
    evaluate_files,
    judge_formula,
    make_example,
    manifest_bytes,
    records_bytes,
    training_payload,
)

REFERENCE = ROOT / "data/phase1/independent_reference.json"
RESULT = ROOT / "data/phase1/controls.json"
REFERENCE_SHA256 = "8a143391a3e4f4a33b69e3c0398e982b3f96059a95b0479633c09b12e26dfa9e"
REPLAY_PINS = {
    "expected_manifest_sha256": "a68a869ff959727bb4bdcb2dc69d51cbf97909fee76c27252ecb9d0f6176ad80",
    "expected_records_sha256": "f0b372de3149970c5df6454351d6e11df060a21afdca771a7ce9d142b9923118",
    "expected_score_sha256": "c40e0fec5398959879add0524c72bd40e756bbf175a07214dfc7609cc72044ff",
}
SCALAR_BAND = [-1, 6]
SCALAR_VERDICTS = {
    "equal": "exact",
    "unequal": "false_equality",
    "domain_hole": "domain_hole",
    "invalid": "syntax_error",
    "unresolved": "unresolved_proof",
}
KNOWN_DISCREPANCIES = {
    "cancellation_hole_at_one": ("domain_hole", "unresolved_proof"),
    "unsupported_transcendental": ("unresolved_proof", "invalid_reference"),
}
SCALAR_CONTROL = {
    "pole_without_cancellation": ("1/(x-1)", "1", "divergence"),
    "cancelled_endpoint_hole": ("(x-6)/(x-6)", "1", "domain_hole"),
    "nearly_equal_coefficient": ("1.9997*x", "2*x", "false_equality"),
    "native_log_candidate": ("log(exp(x))", "x", "unresolved_proof"),
}


def comparison(case_id: str, expected: object, observed: object) -> dict:
    return {
        "id": case_id,
        "expected": expected,
        "observed": observed,
        "matched": expected == observed,
    }


def network_result(row: dict) -> dict:
    """Compute the alternative via the closed-form degree-shift identity."""
    base = Fraction(row["self"]) + sum(map(Fraction, row["terms"]))
    degree = row["divisor"]
    difference = (degree - len(row["terms"])) * Fraction(row["shift"], degree)
    return {
        "base": str(base),
        "alternative": str(base + difference),
        "verdict": "separated" if difference else "indistinguishable",
    }


def corner_result(row: dict) -> dict:
    """Use the registered corner order (00, 01, 10, 11)."""
    low_low, low_high, high_low, high_high = map(Fraction, row["values"])
    contrast = (high_high - high_low) - (low_high - low_low)
    return {
        "contrast": str(contrast),
        "verdict": "incompatible" if contrast else "unresolved",
    }


def scalar_comparison(case_id: str, candidate: str, reference: str, expected: str) -> dict:
    error = None
    try:
        observed = judge_formula(candidate, reference, SCALAR_BAND)
    except ValueError as exc:
        error = str(exc)
        observed = "invalid_reference" if error == "Invalid independent reference formula." else "judge_error"
    return {
        **comparison(case_id, expected, observed),
        "candidate": candidate,
        "reference": reference,
        "error": error,
    }


def reference_checks(reference: dict) -> dict:
    """Keep each original declaration visible, including failures."""
    return {
        "network": [
            comparison(row["id"], {key: row[key] for key in ("base", "alternative", "verdict")}, network_result(row))
            for row in reference["network"]
        ],
        "corners": [
            comparison(row["id"], {"contrast": str(row["contrast"]), "verdict": row["verdict"]}, corner_result(row))
            for row in reference["corners"]
        ],
        "scalar": [
            {
                **scalar_comparison(row["id"], row["candidate"], row["reference"], SCALAR_VERDICTS[row["identity"]]),
                "declared_identity": row["identity"],
                "declared_reason": row["reason"],
            }
            for row in reference["scalar"]
        ],
    }


def additional_checks(reference: dict) -> list[dict]:
    scalar_rows = {row["id"]: row for row in reference["scalar"]}
    hole = scalar_rows["cancellation_hole_at_one"]
    transcendental = scalar_rows["unsupported_transcendental"]
    return [
        scalar_comparison("cancellation_roles_reversed", hole["reference"], hole["candidate"], "domain_hole"),
        scalar_comparison("transcendental_native_reference", transcendental["candidate"], "log(exp(x))", "unresolved_proof"),
        *(scalar_comparison(case_id, *args) for case_id, args in SCALAR_CONTROL.items()),
        comparison(
            "degree_change_without_shift_remains_unresolved", "indistinguishable",
            network_result({"self": 7, "terms": [1], "divisor": 2, "shift": 0})["verdict"],
        ),
        comparison(
            "corner_interaction_in_nonunit_rectangle", {"contrast": "-6", "verdict": "incompatible"},
            corner_result({"values": [-2, -8, -4, -16]}),
        ),
    ]


def rejection(operation: Callable) -> str | None:
    try:
        operation()
    except AuditError as exc:
        return str(exc)
    return None


def _finite_pair(row: object) -> bool:
    return (
        type(row) is list
        and len(row) == 2
        and all(type(value) in (int, float) and math.isfinite(value) for value in row)
    )


def leak_surface_checks(manifest: dict) -> dict:
    """Inspect the public payload bytes under a numeric-pair-only whitelist."""
    checks = []
    for case_id, case in manifest["cases"].items():
        for noise, rows in case["training_views"].items():
            payload = training_payload(rows)
            decoded = json.loads(payload)
            checks.append(comparison(
                f"{case_id}/{noise}",
                {"only_finite_numeric_pairs": True, "rows": len(rows), "sha256": case["input_sha256"][noise]},
                {
                    "only_finite_numeric_pairs": type(decoded) is list and all(map(_finite_pair, decoded)),
                    "rows": len(decoded),
                    "sha256": sha256(payload).hexdigest(),
                },
            ))
    inject = {
        "metadata_field": ([[1, 2, "family-1"], [3, 4]], "Training rows must be numeric pairs without metadata."),
        "named_envelope": ({"rows": [[1, 2], [3, 4]], "reference": "x"}, "Expected a bounded list of anonymous training rows."),
        "string_identifier": ([[1, "case-1"], [3, 4]], "Training rows cannot carry labels, booleans or identifiers."),
        "boolean_marker": ([[1, True], [3, 4]], "Training rows cannot carry labels, booleans or identifiers."),
        "nonfinite_number": ([[1, float("inf")], [3, 4]], "Expected a finite decimal or rational number."),
    }
    return {
        "scope": "Anonymous training payload schema and bytes. Process isolation was not exercised.",
        "views": checks,
        "rejected_injections": [
            comparison(label, message, rejection(partial(training_payload, rows)))
            for label, (rows, message) in inject.items()
        ],
    }


def _stratum_counts(stratum: dict) -> dict:
    router, fixed = (stratum["arms"][arm] for arm in ("router", "fixed"))
    return {
        "verified": stratum["verified"],
        "scheduled": stratum["scheduled_slots_in_manifest"],
        "denominator": stratum["denominator"],
        "scored": stratum["scored_principals"],
        "joint_router": router["joint"],
        "joint_fixed": fixed["joint"],
        "contrast": stratum["contrast"],
    }


def file_replay_checks(manifest: dict, records: list[dict]) -> dict:
    """Replay the open 32-slot fixture with pinned byte inputs and score."""
    with TemporaryDirectory() as work:
        manifest_path = Path(work, "manifest.json")
        ledger_path = Path(work, "records.jsonl")
        manifest_path.write_bytes(manifest_bytes(manifest))
        ledger_raw = records_bytes(records)
        ledger_path.write_bytes(ledger_raw)
        score = evaluate_files(manifest_path, ledger_path, **REPLAY_PINS)
        replay = evaluate_files(manifest_path, ledger_path, **REPLAY_PINS)
        score_error = rejection(lambda: evaluate_files(
            manifest_path, ledger_path, **{**REPLAY_PINS, "expected_score_sha256": "0" * 64},
        ))
        ledger_path.write_bytes(ledger_raw + b" ")
        ledger_error = rejection(lambda: evaluate_files(manifest_path, ledger_path, **REPLAY_PINS))
    expected = {
        "verified": True, "scheduled": 8, "denominator": 8, "scored": 8, "joint_router": 4, "joint_fixed": 4,
        "contrast": {"estimate": 0.0, "unresolved_lower": 0.0, "unresolved_upper": 0.0},
    }
    return {
        "scope": "Public synthetic fixture with preconstructed submissions for 32 slots.",
        "pins": REPLAY_PINS,
        "checks": [
            comparison("attempt_count", 32, len(score["attempts"])),
            comparison("byte_identical_score_replay", True, manifest_bytes(score) == manifest_bytes(replay)),
            comparison("wrong_score_pin", "Independently recomputed score SHA-256 mismatch.", score_error),
            comparison("changed_ledger_bytes", "ledger SHA-256 mismatch.", ledger_error),
            *(
                comparison(f"noise_{noise}", expected, _stratum_counts(score["strata"][noise]))
                for noise in ("0", "0.001", "0.01", "0.1")
            ),
        ],
    }


def wrong_submission_checks(manifest: dict, records: list[dict]) -> list[dict]:
    original, *remaining = records
    wrong = "1.0003*x0"
    selected = {**original, "selected": wrong, "archive": [original["selected"], wrong]}
    score = evaluate(manifest, [selected, *remaining])["attempts"][original["slot_id"]]
    exposed = {**original, "exposure": {**original["exposure"], "outer_access": True}}
    rejected = evaluate(manifest, [exposed, *remaining])["strata"]["0"]
    return [
        comparison("wrong_frozen_selection", {
            "joint": False, "archive_hit": True, "verdict": "false_equality", "numeric_pass_all_bands": True,
        }, {
            "joint": score["joint"], "archive_hit": score["archive_hit"], "verdict": score["selected"]["domain_verdict"],
            "numeric_pass_all_bands": all(band["numeric_pass"] for band in score["selected"]["bands"].values()),
        }),
        comparison("outer_access_declared", {"verified": False, "scored": 0, "flags_exposure": True}, {
            "verified": rejected["verified"], "scored": rejected["scored_principals"],
            "flags_exposure": any("Ineligible exposure: outer_access." in issue for issue in rejected["issues"]),
        }),
    ]


def build_report() -> dict:
    raw = REFERENCE.read_bytes()
    if sha256(raw).hexdigest() != REFERENCE_SHA256:
        raise ValueError("Frozen independent reference SHA-256 mismatch.")
    reference = json.loads(raw)
    theory = reference_checks(reference)
    totals = {group: len(rows) for group, rows in theory.items()}
    if totals != {"network": 10, "corners": 5, "scalar": 9}:
        raise ValueError(f"Unexpected reference case counts: {totals}")
    mismatches = {
        row["id"]: (row["expected"], row["observed"])
        for rows in theory.values() for row in rows if not row["matched"]
    }
    manifest, records = make_example()
    additional = additional_checks(reference)
    replay = file_replay_checks(manifest, records)
    payloads = leak_surface_checks(manifest)
    submissions = wrong_submission_checks(manifest, records)
    failures = [
        row["id"] for row in (
            *additional, *replay["checks"], *payloads["views"], *payloads["rejected_injections"], *submissions,
        ) if not row["matched"]
    ]
    unchanged_discrepancies = mismatches == KNOWN_DISCREPANCIES
    return {
        "format": "equationradar-phase1-controls-v1",
        "scope": "Synthetic measurement validation. Scientific acceptance was not assessed.",
        "status": "completed_with_documented_discrepancies" if unchanged_discrepancies and not failures else "failed",
        "reference": {"path": REFERENCE.relative_to(ROOT).as_posix(), "sha256": REFERENCE_SHA256},
        "theory_totals": totals,
        "scalar_closed_interval": SCALAR_BAND,
        "frozen_declaration_matches": sum(row["matched"] for rows in theory.values() for row in rows),
        "frozen_discrepancies": mismatches,
        "discrepancies_match_documented": unchanged_discrepancies,
        "unexplained_control_failures": failures,
        "theoretical_comparisons": theory,
        "corrected_and_additional_controls": additional,
        "synthetic_file_replay": replay,
        "wrong_submissions": submissions,
        "leak_surface_whitelist": payloads,
    }


def report_bytes(report: dict) -> bytes:
    return (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Compare recomputed bytes with the saved result.")
    mode.add_argument("--write", action="store_true", help="Save the recomputed result.")
    args = parser.parse_args()
    try:
        report = build_report()
        raw = report_bytes(report)
        if report["status"] == "failed":
            print(raw.decode("ascii"), end="", file=sys.stderr)
            return 1
        if args.check:
            if RESULT.read_bytes() != raw:
                parser.exit(1, "Saved synthetic control results differ from replay.\n")
            print(f"Phase-one synthetic control replay agrees. SHA-256 {sha256(raw).hexdigest()}")
        elif args.write:
            RESULT.write_bytes(raw)
        else:
            print(raw.decode("ascii"), end="")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Phase-one synthetic control check failed: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
