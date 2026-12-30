"""Strict input validation and frozen-ledger reconciliation for scalar R2."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from .metrics import ExpressionError, _OutsideExactFragment, parse_expression
from .r2_exact import decimal_fraction, interval, judge_parsed, rational_value

SCHEMA = "equationradar-r2-scalar-v1"
BANDS = ("id", "low", "high")
NOISE = ("0", "0.001", "0.01", "0.1")
ARMS = ("router", "fixed")
OUTCOMES = ("delivered", "failed", "abstained", "blocked")
FAILURES = {
    "timeout", "out_of_memory", "unavailable_runtime", "unsupported_input",
    "failed_optimizer", "withheld_choice", "incomplete_evidence", "other_failure",
}
RESOURCES = ("wall_clock_ms", "n_evals", "candidate_rows", "cpu_ms", "rss_bytes")
EXPOSURE = {
    "external_api_used": False,
    "pretrained_prior": "absent",
    "checkpoint": "inapplicable",
    "prompt": "inapplicable",
    "library": "absent",
    "known_family_overlap": False,
    "task_metadata_access": False,
    "reference_access": False,
    "outer_access": False,
    "paired_feedback": False,
    "inner_validation_access": True,
}
IDENTITY = ("slot_id", "case_id", "arm", "noise_sigma", "run_index", "seed")
ARM_KEYS = ("tool", "version", "commit_sha256", "config_sha256", "initial_state_sha256")
BASE_PROVENANCE = (
    "harness_sha256", "judge_sha256", "schedule_source_sha256", "runtime_sha256",
    "grammar_sha256", "runner_contract_sha256", "hardware_allocation_sha256",
)
MAX_SLOTS = 4096
MAX_BYTES = 32 * 1024 * 1024
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


class AuditError(ValueError):
    """A frozen artifact or scheduled comparison does not satisfy its contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def keys(obj, fields, label: str) -> None:
    require(type(obj) is dict and set(obj) == set(fields), f"{label} has unexpected or missing fields.")


def natural(value, label: str, *, minimum: int = 0) -> None:
    require(type(value) is int and minimum <= value <= 10**12, f"{label} is outside its integer bounds.")


def identifier(value, label: str) -> None:
    require(type(value) is str and _IDENTIFIER.fullmatch(value) is not None, f"Invalid {label} identifier.")


def digest(value, label: str) -> None:
    require(type(value) is str and _SHA.fullmatch(value) is not None, f"Invalid SHA-256 for {label}.")


def manifest_bytes(manifest: dict) -> bytes:
    return _json_bytes(manifest) + b"\n"


def records_bytes(records: list[dict]) -> bytes:
    return b"".join(manifest_bytes(record) for record in records)


def _json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("ascii")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def object_sha256(obj) -> str:
    return sha256(_json_bytes(obj))


def _pairs(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, f"Duplicate JSON key {name!r}.")
        result[name] = value
    return result


def _float(text: str) -> float:
    number = float(text)
    require(math.isfinite(number), "Nonfinite JSON number.")
    return number


def _bad_constant(text: str):
    raise AuditError(f"Forbidden JSON constant {text}.")


def parse_json(data: bytes):
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_pairs, parse_float=_float, parse_constant=_bad_constant)
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise AuditError(f"Invalid strict JSON: {exc}") from exc


def read_frozen(path: str | Path, expected: str, label: str) -> bytes:
    digest(expected, label)
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, f"{label} exceeds its input-size limit.")
    require(sha256(data) == expected, f"{label} SHA-256 mismatch.")
    return data


def training_payload(rows) -> bytes:
    """Serialize only anonymous numeric pairs. Use this result as the solver view."""
    require(type(rows) is list and 2 <= len(rows) <= 10000, "Expected a bounded list of anonymous training rows.")
    for row in rows:
        require(type(row) is list and len(row) == 2, "Training rows must be numeric pairs without metadata.")
        for item in row:
            require(type(item) in (int, float), "Training rows cannot carry labels, booleans or identifiers.")
            _number(item)
    return manifest_bytes(rows)


def _number(value):
    try:
        return decimal_fraction(value)
    except ValueError as exc:
        raise AuditError(str(exc)) from exc


def _bounds(value):
    try:
        return interval(value)
    except ValueError as exc:
        raise AuditError(str(exc)) from exc


def _validate_settings(manifest: dict) -> None:
    keys(manifest, (
        "schema", "study", "phase", "board", "anon_tier", "arms", "seeds", "n_runs", "noise_levels",
        "budgets", "limits", "provenance", "family_partitions", "cases", "schedule",
    ), "Manifest")
    require(manifest["schema"] == SCHEMA, "Unrecognized manifest schema.")
    identifier(manifest["study"], "study")
    require(manifest["phase"] in ("synthetic_smoke", "confirmation"), "Unsupported phase.")
    require(manifest["board"] == "known_law_recovery", "Wrong study board.")
    require(manifest["anon_tier"] == "C", "Phase one requires Tier C.")
    require(manifest["noise_levels"] == list(NOISE), "Missing or changed frozen noise strata.")
    keys(manifest["arms"], ARMS, "Arms")
    for arm in manifest["arms"].values():
        keys(arm, ARM_KEYS, "Arm configuration")
        identifier(arm["tool"], "tool")
        identifier(arm["version"], "version")
        for field in ARM_KEYS[2:]:
            digest(arm[field], field)
    seeds = manifest["seeds"]
    natural(manifest["n_runs"], "n_runs", minimum=1)
    require(type(seeds) is list and 1 <= len(seeds) <= 128, "Invalid seed list.")
    require(len(seeds) == manifest["n_runs"], "Seed list disagrees with planned run count.")
    for seed in seeds:
        natural(seed, "Seed")
    require(len(seeds) == len(set(seeds)), "Duplicate search seed.")
    keys(manifest["budgets"], RESOURCES, "Common resource budget")
    for resource, limit in manifest["budgets"].items():
        natural(limit, resource, minimum=1)
    keys(manifest["provenance"], BASE_PROVENANCE, "Manifest provenance")
    for field, value in manifest["provenance"].items():
        digest(value, field)
    limits = manifest["limits"]
    keys(limits, ("archive_max", "nmse", "relative_error", "scientific_restrictions"), "Limits")
    natural(limits["archive_max"], "Archive cap", minimum=1)
    require(limits["archive_max"] <= 64, "Archive cap exceeds supported bound.")
    require(limits["scientific_restrictions"] == "none", "Independent scientific restrictions are unsupported.")
    for field in ("nmse", "relative_error"):
        keys(limits[field], BANDS, field)
        for value in limits[field].values():
            require(0 <= _number(value) <= 1, f"Invalid {field} limit.")


def _families(partitions: dict) -> set[str]:
    keys(partitions, ("development", "pilot", "confirmation"), "Family partitions")
    seen: set[str] = set()
    for label, families in partitions.items():
        require(type(families) is list, f"Invalid family listing in {label}.")
        for family in families:
            identifier(family, "family")
            require(family not in seen, f"Family overlap or duplicate at {family}.")
            seen.add(family)
    result = set(partitions["confirmation"])
    require(bool(result), "Confirmation family roster is empty.")
    return result


def _coordinates(case: dict) -> dict:
    transform = case["transform"]
    keys(transform, ("input_scale", "input_offset", "target_scale", "target_offset"), "Affine transform")
    affine = {key: _number(value) for key, value in transform.items()}
    require(bool(affine["input_scale"]) and bool(affine["target_scale"]), "Affine map must be invertible.")
    require(
        affine["input_scale"] != 1 or affine["input_offset"] != 0,
        "Tier C requires a nonidentity numeric input transformation.",
    )
    require(object_sha256(transform) == case["transform_sha256"], "Transformation digest mismatch.")
    return affine


def _validate_case(case: dict, families: set[str]) -> dict:
    partitions = ("train", "inner", *BANDS)
    keys(case, (
        "family_id", "equation_id", "variant_id", "split_id", "split_sha256", "transform",
        "transform_sha256", "reference", "train_interval", "bands", "rows",
        "training_views", "input_sha256", "noise_seed", "noise_draw_sha256",
    ), "Case")
    for field in ("family_id", "equation_id", "variant_id", "split_id"):
        identifier(case[field], field)
    require(case["family_id"] in families, "Case is outside confirmation families.")
    affine = _coordinates(case)
    train = _bounds(case["train_interval"])
    keys(case["bands"], BANDS, "Closed outer bands")
    bands = {name: _bounds(case["bands"][name]) for name in BANDS}
    require(bands["low"][1] < train[0] < train[1] < bands["high"][0], "Outer bands intersect training.")
    require(train[0] <= bands["id"][0] < bands["id"][1] <= train[1], "ID band is outside training support.")
    width = train[1] - train[0]
    require(
        bands["low"] == (train[0] - width / 2, train[0] - width / 5)
        and bands["high"] == (train[1] + width / 5, train[1] + width / 2),
        "Outer bands differ from registered shift distances.",
    )
    try:
        reference = parse_expression(case["reference"], ["x"])
    except ExpressionError as exc:
        raise AuditError("Invalid sealed reference.") from exc
    hull = bands["low"][0], bands["high"][1]
    for band in (*bands.values(), train, hull):
        require(judge_parsed(reference, reference, band) == "exact", "Reference lacks a supported totality proof.")
    rows = case["rows"]
    keys(rows, partitions, "Grouped split")
    require(object_sha256(rows) == case["split_sha256"], "Grouped split digest mismatch.")
    owners = {}
    for label in partitions:
        bounds = bands.get(label, train)
        _validate_rows(rows[label], bounds, label, owners, reference)
    _validate_views(case, affine)
    return {"reference": reference, "bands": bands, "affine": affine, "rows": rows}


def _validate_rows(rows, bounds, label: str, owners: dict, reference) -> None:
    require(type(rows) is list and 2 <= len(rows) <= 10000, f"{label} requires at least two sealed rows.")
    for row in rows:
        keys(row, ("group", "x", "y"), "Sealed row")
        identifier(row["group"], "group")
        require(owners.setdefault(row["group"], label) == label, f"Group overlaps partitions: {row['group']}.")
        x, y = (_number(row[field]) for field in ("x", "y"))
        require(bounds[0] <= x <= bounds[1], f"Row is outside its {label} support.")
        try:
            expected = rational_value(reference, x)
        except (_OutsideExactFragment, ArithmeticError, ValueError) as exc:
            raise AuditError("Sealed reference is not evaluable.") from exc
        require(y == expected, f"Sealed {label} target differs from the independent reference.")
    require(len({row["group"] for row in rows}) >= 2, f"{label} requires two independent group identifiers.")
    require(len({_number(row["y"]) for row in rows}) >= 2, f"{label} needs a nonconstant target for NMSE.")


def _validate_views(case: dict, affine: dict) -> None:
    views = case["training_views"]
    keys(views, NOISE, "Anonymous training views")
    keys(case["input_sha256"], NOISE, "Frozen input checksums")
    natural(case["noise_seed"], "Noise seed")
    train = case["rows"]["train"]
    for level, rows in views.items():
        require(sha256(training_payload(rows)) == case["input_sha256"][level], "Anonymous input digest mismatch.")
        require(len(rows) == len(train), "Anonymous view changed the training row count.")
    clean = views["0"]
    for (x_masked, y_masked), row in zip(clean, train, strict=True):
        x = _number(row["x"]) * affine["input_scale"] + affine["input_offset"]
        y = _number(row["y"]) * affine["target_scale"] + affine["target_offset"]
        require(_number(x_masked) == x and _number(y_masked) == y, "Clean anonymous view differs from affine map.")
    common_draw = None
    for level in NOISE[1:]:
        sigma = Fraction(level)
        noisy = views[level]
        require([row[0] for row in noisy] == [row[0] for row in clean], "Noise altered an input coordinate.")
        draws = [(_number(n[1]) - _number(c[1])) / sigma for n, c in zip(noisy, clean, strict=True)]
        require(common_draw is None or common_draw == draws, "Paired noise levels do not share a scaled draw.")
        common_draw = draws
    require(any(common_draw), "Positive noise strata contain no perturbation.")
    require(object_sha256(list(map(str, common_draw))) == case["noise_draw_sha256"], "Noise draw digest mismatch.")


def _cell(slot: dict) -> tuple:
    return tuple(slot[field] for field in ("case_id", "arm", "noise_sigma", "run_index"))


def validate_manifest(manifest: dict) -> tuple[dict, dict, dict]:
    _validate_settings(manifest)
    families = _families(manifest["family_partitions"])
    cases = manifest["cases"]
    require(type(cases) is dict and bool(cases), "Missing confirmation cases.")
    require(len(cases) * len(ARMS) * len(NOISE) * manifest["n_runs"] <= MAX_SLOTS, "Schedule exceeds supported bound.")
    prepared = {}
    variants = set()
    for case_id, case in cases.items():
        identifier(case_id, "case")
        prepared[case_id] = _validate_case(case, families)
        variant = tuple(case[field] for field in ("family_id", "equation_id", "variant_id", "split_id"))
        require(variant not in variants, "Duplicate family/equation/variant/split in roster.")
        variants.add(variant)
        require(case["noise_seed"] not in manifest["seeds"], "Noise seed is reused for search.")
    family_counts = Counter(case["family_id"] for case in cases.values())
    require(set(family_counts) == families, "An entire confirmation family is absent from the case roster.")
    require(len(set(family_counts.values())) == 1, "Families have unequal frozen variant counts.")
    schedule = manifest["schedule"]
    require(type(schedule) is list and len(schedule) <= MAX_SLOTS, "Invalid external schedule.")
    index = {}
    cells = set()
    issues = {noise: [] for noise in NOISE}
    for slot in schedule:
        keys(slot, IDENTITY, "Schedule slot")
        identifier(slot["slot_id"], "slot")
        natural(slot["run_index"], "Run index")
        natural(slot["seed"], "Assigned seed")
        noise = slot["noise_sigma"]
        require(noise in NOISE, "Unregistered noise in external schedule.")
        identifier(slot["case_id"], "scheduled case")
        require(slot["case_id"] in cases and slot["arm"] in ARMS, "Foreign case or arm in schedule.")
        require(slot["slot_id"] not in index, "Duplicate slot identifier in external schedule.")
        index[slot["slot_id"]] = slot
        cell = _cell(slot)
        if cell in cells:
            issues[noise].append(f"duplicate_cell:{slot['slot_id']}")
        cells.add(cell)
        if slot["run_index"] >= len(manifest["seeds"]) or slot["seed"] != manifest["seeds"][slot["run_index"]]:
            issues[noise].append(f"seed_or_index_mismatch:{slot['slot_id']}")
    cross_product = itertools.product(cases, ARMS, NOISE, range(manifest["n_runs"]))
    for case_id, arm, noise, index_number in cross_product:
        if (case_id, arm, noise, index_number) not in cells:
            issues[noise].append(f"missing_slot:{case_id}/{arm}/{index_number}")
    return prepared, index, issues


def record_provenance(manifest: dict, slot: dict, manifest_id: str) -> dict:
    case = manifest["cases"][slot["case_id"]]
    arm = manifest["arms"][slot["arm"]]
    return {
        **manifest["provenance"],
        **arm,
        "manifest_id": manifest_id,
        "input_sha256": case["input_sha256"][slot["noise_sigma"]],
        "split_sha256": case["split_sha256"],
        "transform_sha256": case["transform_sha256"],
        "tier": manifest["anon_tier"],
    }


def _formula(value) -> bool:
    return type(value) is str and 0 < len(value) <= 4096


def _validate_record(record: dict, slot: dict, manifest: dict, manifest_id: str) -> None:
    keys(record, (
        *IDENTITY, "attempt", "retry_of", "retry_reason", "reason", "status", "selected", "archive", "usage", "provenance", "exposure",
    ), "Submission")
    for field in IDENTITY:
        require(type(record[field]) is type(slot[field]) and record[field] == slot[field], f"Ledger identity mismatch: {field}.")
    natural(record["attempt"], "Attempt number", minimum=1)
    status = record["status"]
    require(status in OUTCOMES, "Unknown execution status.")
    if record["attempt"] == 1:
        require(record["retry_of"] is None and record["retry_reason"] is None, "Principal attempt cannot carry retry metadata.")
    else:
        require(type(record["retry_of"]) is int and record["retry_of"] == record["attempt"] - 1, "Retry must link its immediate predecessor.")
        require(type(record["retry_reason"]) is str and record["retry_reason"] in FAILURES, "Invalid retry reason.")
    reason = record["reason"]
    require(
        reason is None if status == "delivered" else type(reason) is str and reason in FAILURES,
        "Missing or unexpected execution reason.",
    )
    require((reason == "withheld_choice") == (status == "abstained"), "Delivery status disagrees with withheld-choice reason.")
    expected_provenance = record_provenance(manifest, slot, manifest_id)
    require(record["provenance"] == expected_provenance, "Submission provenance differs from frozen schedule.")
    exposure = record["exposure"]
    keys(exposure, EXPOSURE, "Exposure audit")
    for field, expected in EXPOSURE.items():
        require(type(exposure[field]) is type(expected), f"Invalid exposure type: {field}.")
        if field != "inner_validation_access":
            require(exposure[field] == expected, f"Ineligible exposure: {field}.")
    keys(record["usage"], RESOURCES, "Resource usage")
    for name, amount in record["usage"].items():
        natural(amount, name)
        require(amount <= manifest["budgets"][name], f"Resource cap exceeded: {name}.")
    archive = record["archive"]
    require(type(archive) is list and len(archive) <= manifest["limits"]["archive_max"], "Invalid archive size.")
    require(all(map(_formula, archive)), "Archive contains an invalid formula envelope.")
    require(len(set(archive)) == len(archive), "Archive contains duplicate formula strings.")
    if status == "delivered":
        require(_formula(record["selected"]), "Delivered attempt requires a selected formula.")
        require(record["selected"] in archive, "Selected formula absent from frozen archive.")
    else:
        require(record["selected"] is None, "Undelivered attempt cannot contain a selected answer.")
    if status == "blocked":
        require(not archive and not any(record["usage"].values()), "Blocked attempt acquired execution products.")
        require(not exposure["inner_validation_access"], "Blocked attempt reports inner validation access.")


def reconcile(records: list[dict], manifest: dict, index: dict, issues: dict) -> tuple[dict, list]:
    require(type(records) is list and len(records) <= MAX_SLOTS * 3, "Invalid or oversized ledger.")
    per_slot = {slot_id: {} for slot_id in index}
    manifest_id = object_sha256(manifest)
    for record in records:
        require(type(record) is dict and type(record.get("slot_id")) is str, "Unattributable ledger record.")
        slot_id = record["slot_id"]
        require(slot_id in index, "Ledger contains a slot absent from the frozen schedule.")
        slot = index[slot_id]
        noise = slot["noise_sigma"]
        try:
            _validate_record(record, slot, manifest, manifest_id)
            attempt = record["attempt"]
            require(attempt not in per_slot[slot_id], "Duplicate attempt.")
            per_slot[slot_id][attempt] = record
        except AuditError as exc:
            issues[noise].append(f"{slot_id}: {exc}")
    principals = {}
    retries = []
    for slot_id, attempts in per_slot.items():
        noise = index[slot_id]["noise_sigma"]
        if 1 not in attempts:
            issues[noise].append(f"missing_principal:{slot_id}")
        else:
            principals[slot_id] = attempts[1]
        for number, record in sorted(attempts.items()):
            if number == 1:
                continue
            parent = attempts.get(record["retry_of"])
            if parent is None or parent["status"] not in ("failed", "blocked"):
                issues[noise].append(f"invalid_retry_parent:{slot_id}/{number}")
            else:
                retries.append({
                    "slot_id": slot_id, "attempt": number, "status": record["status"],
                    "reason": record["reason"], "retry_reason": record["retry_reason"],
                })
    return principals, retries
