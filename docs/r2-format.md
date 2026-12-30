# R2 scalar assessor format

The scalar assessor audits an externally scheduled, frozen ledger and independently scores a fixed selection against sealed references. The only supported board is known-law recovery in Tier C. The implementation handles one input, an invertible affine input and target map, local non-model submissions, and a continuous closed reference domain. Mechanics checks use the generated `synthetic_smoke` fixture.

## Replay

Use `bench_harness.r2_assay.make_example()` to obtain a complete open manifest and matching records without accessing study data. Write the returned objects with `manifest_bytes()` and `records_bytes()`. Freeze the manifest digest before accepting submissions, then freeze the complete ledger digest before opening the evaluator. Keep both pins under independent control. Run from the repository root with Python 3.12.4. The synthetic check uses only the standard library.

```powershell
python -B -X utf8 -m bench_harness.r2_assay manifest.json records.jsonl --manifest-sha256 MANIFEST_HASH --records-sha256 RECORDS_HASH
```

The command emits the computed score as JSON. An optional `--score-sha256` compares its canonical JSON bytes with a separately recorded score digest. Exit 0 means each stratum passed the mechanical audit. Exit 1 means one or more comparisons are unverified and the report includes the affected strata. Each stratum separately reports admitted principal records, scored principal records and the frozen denominator. Exit 2 means the input could not be admitted for scoring. Python callers can use `evaluate_files()` with the same three digest arguments or `evaluate()` for in-memory fixture checks. The latter does not authenticate byte artifacts.

## What the reference check establishes

Run `python -B scripts/check_phase1.py --check` to reproduce the [synthetic record](../data/phase1/controls.json). The [frozen reference](../data/phase1/independent_reference.json) preserves the source line endings. Its SHA-256 is `8a143391a3e4f4a33b69e3c0398e982b3f96059a95b0479633c09b12e26dfa9e`. The initial hand transcription required repair before freezing, including missing zero terms, one degree and invalid JSON formatting. Rechecking the repaired hand calculations is a control on the assessor. It supplies no blind solver benchmark.

The original declarations agreed on 10 of 10 aggregation identities, 5 of 5 four-corner contrasts and 7 of 9 scalar cases. Two declared answers remain visible as mismatches.

- The reference in `cancellation_hole_at_one` has an undefined point in the stated interval. The assessor returns `unresolved_proof`. Reversing the roles makes the submission responsible for the hole and yields `domain_hole`.
- The reference in `unsupported_transcendental` uses an unrecognised function name. The parser rejects that reference. A separate test with the native spelling remains outside the rational proof fragment.

The replay covers 32 synthetic slots across four noise settings, with identical success counts for the two constructed arms. Five altered payloads were rejected. This checks the permitted fields. Isolation of a running solver requires separate evidence. The [accounting proof](../proofs/RecoveryAccounting.lean) and [mechanism controls](../proofs/MechanismIdentification.lean) apply to their stated hypotheses.

## Manifest

The schema is `equationradar-r2-scalar-v1`. The constructor is an executable specification for field names. The manifest has the following sections.

- `study`, `phase`, `board` and `anon_tier` identify the study. `arms` pins the router and fixed comparator configurations, tool revisions and reset states. Top-level `provenance` records digests for the harness, judge, external schedule source, runtime, grammar, resource accounting contract and hardware allocation.
- `seeds` and `n_runs` freeze the search seed order. `noise_levels` contains the strings `0`, `0.001`, `0.01` and `0.1`. `family_partitions` reserves disjoint development, pilot and confirmation family rosters. A case includes private family, equation, variant and split IDs. All registered confirmation families need the same number of scheduled cases.
- Each case holds a sealed `reference` in original variable `x`, `transform`, training support and closed bands, plus groups and exact target witnesses in `rows`. Group identifiers cannot cross partitions of a split. The ID band lies inside training support. Both outer bands span 20–50% of the training width past its nearest edge.
- `training_views` is a mapping from noise level to ordered arrays of finite numeric `[x0, y]` pairs. Use the bytes from `training_payload()` to supply an anonymous numeric view. The scorer checks the clean affine map, equal training coordinates across noise strata, shared scaled response-unit perturbations, the declared noise seed separation and hashes. Its inputs include no evidence establishing a Gaussian sampler. The evaluator keeps case IDs, original coordinates, group IDs, reference and outer rows sealed separately from the anonymous view.
- `budgets` freezes wall and CPU milliseconds, evaluable objectives `n_evals`, scored `candidate_rows` and peak resident bytes `rss_bytes`. `limits` fixes archive size, NMSE and pointwise relative error on each band. Only cases with `scientific_restrictions = "none"` are supported. Carrying a scientific predicate forward requires a separate validated judge.
- Each `schedule` entry supplies `slot_id`, `case_id`, `arm`, `noise_sigma`, `run_index` and `seed`. Compare the explicit schedule with the full registered case × arm × noise × run roster. Removing matching entries on both arms still invalidates that stratum.

## Ledger and scoring

Every JSONL record repeats the slot fields and supplies execution `status`, `reason`, `attempt`, `retry_of`, `retry_reason`, `selected`, `archive`, `usage`, `provenance`, and `exposure`. The first attempt is mandatory even if blocked. A retry links the previous failed or blocked attempt and carries its retry reason. The retry stays outside the principal numerator and denominator. A delivered attempt must contain its selected formula in its frozen archive. A failed, blocked or abstained attempt has no selected answer and earns zero joint credit. The manifest digest embedded in record provenance binds every slot to its manifest. Strict JSON ingestion rejects duplicate keys and nonfinite numbers. Closed field sets reject unregistered metadata and self-reported scores.

The independent judge uses exact rational coefficients, preserves the nonzero constraints of original divisions and negative powers, and checks their roots on the closed domain. It checks the full interval spanning both outer bands as well as the three designated bands. `judge_formula(candidate, reference, band)` provides the scalar original-coordinate API. A pole returns `divergence`, a removable exclusion returns `domain_hole`, and a proved coefficient difference on the band returns `false_equality`. Parser rejection produces `syntax_error`. A valid formula outside the bounded proof fragment produces `unresolved_proof`. The scorer applies the inverse target transformation and original input substitution before proof and evaluation. A numerically accurate formula can fail exact recovery.

A confirmed joint success requires exact identity across the full reference domain, finite predictions on every row, and all frozen accuracy limits on all three bands for the same selected expression. Accuracy and NMSE use row weights. Group counts and complete-group coverage remain explicit, and the contrast weights independent law families equally. The archive diagnostic applies the same judge to each retained expression. The output records the selected and archive outcomes separately. Unresolved bounds are identification bounds for unknown verdicts with passed numeric checks. A confidence interval requires an independently registered inference step.

Keep solver access, runtime provenance and manifest freezing auditable outside this program. The scorer checks the supplied states, commitments, payload schema and declared exposure. Operational evidence for isolation, group independence and resource measurement must come from the runner. The public synthetic fixtures establish software behavior. Scientific acceptance remains with the registered controls, independent replay, and the experiment's formal acceptance gates.
