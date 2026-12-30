# EquationRadar research plan

## Decision and scope

The aim is to choose methods for a stated scientific task. The main failure mode is to treat a numerical fit as a recovered law or to compare two results that differ in data, compute or the judge. The original [blueprint](docs/EquationRadar.md) is the scope witness. Claims there are hypotheses to check.

1. **Reconstruct comparable evidence.** Start with within-study baselines, identify denominators, versions and the selection rule. Keep later corrections and conflicting summaries visible. Exclude imported scores from locally matched comparisons. Require source-level checks on a contrasting pair and an invalid pairing before accepting a ranking.
2. **Test the measurement.** Verify canonical equivalence, disjoint evaluation, anonymity and structural scoring with known and deliberately wrong cases. Preserve unsupported expressions as indeterminate. Keep a numerical success that fails symbolic recovery as a negative control.
3. **Test compute parity.** Use one frozen input, operator and constant-fitting contract. Record time, evaluations including optimizer work, resources and model usage. Omit the matched label whenever any required dimension is unknown or unequal. Vary the number of runs before relying on a best-of-many result.
4. **Test prior knowledge.** Compare rich context, units only and blind input on the same rows. Reserve transformed and independent synthetic tasks. A change under masking tests sensitivity to information. It cannot by itself prove memorization.
5. **Test structural guidance.** Compare a guided search with its unguided engine. A structural advantage requires lower constant-abstracted tree distance alongside acceptable extrapolation and complexity. Where reference trees or out-of-domain scores are missing, retain an open question.

## Decision on 30 December 2026

The [paired SRBench results](docs/srbench-audit.md) change order under a change of criterion on the same trials. The [controller audit](docs/xie-audit.md) also changes the estimated margin when every method uses the same available problems. Preserve each outcome and its own denominator. The [current comparisons](LEADERBOARD.md) do not establish a winner under equal compute.

Use the [frozen analysis protocol](docs/paired-protocol.md) to check whether the Feynman result survives restricting all four noise levels to the same equation–seed pairs and weighting equations equally. If it does, investigate the role of the judge on fixed data. If it fails, examine coverage before interpreting the noise response. The later search experiment will change only the structural prior and reserve an extrapolation interval. Freeze the operator set, constant fitting and the full evaluation budget before running it. Stop if resource use cannot be compared.

## Acceptance

A reader must be able to identify the evidence for every number, rebuild the view offline and see exclusions beside results. A clean replay must detect altered evidence and reject mixed metrics. A GitHub backup is current only after the remote default branch and the local commit agree. Each revision replaces the current view and retains version history in Git.
