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

The [fixed-cohort sensitivity check](docs/srbench-audit.md#holding-the-trial-population-fixed) preserved the reversal at all four noise levels. The symbolic contrast at 10% noise is small and its descriptive interval includes zero. A high-fit flag alone cannot substitute for the symbolic verdict.

## Routing a scientific dataset

Use a [prespecified local selection procedure](docs/router-protocol.md) to determine which of nine methods gives a sufficiently accurate, interpretable equation for the dataset in hand. Validate each method on the same groups, require any declared mechanism checks and record failures. Prefer stability and simplicity inside an accuracy band. A failed gate or refit stops the route. Keep a final test set separate and never change the selected equation in response to that set. Use within-run evidence for the [six-axis profiles](docs/ability-profiles.md). Keep their areas outside the selection rule.

**R1 evidence, 30 December 2026.** [Both demonstrations](docs/route-results.md) completed 27 validation calls and one refit each. Independent recalculation confirmed the recorded decisions and grouped losses. In Chwirut1 the accuracy leader violated the declared monotonicity condition once. Operon passed all checks and beat the development mean on five held-out distances. Only 16 of 34 rows were accurate within 10%. The fitted equation has no established physical interpretation. On the planted interaction, two solvers found the same law with different syntax. Treat this result as an implementation control.

**Decision.** Use R1 for auditable candidate screening. Defer claims of mechanism recovery or superiority across datasets. The next experiment should group exchange-equivalent inputs, compare search seeds and include a plausible domain baseline. Freeze those choices before using new holdouts. Retain a negative result if the stronger comparator removes the apparent advantage or selected structures vary.

A separate experiment to isolate the effect of structural priors remains open. It needs controlled operators, constant fitting and full evaluation costs. The routing benchmark compares end-to-end procedures under fixed time ceilings.

## Review of the test design

Before changing the router, apply the [retrospective audit](docs/routing-audit-protocol.md) to the frozen R1 records. Test the split geometry, stability under removal of one validation group, the effect of the error band and the limits of a finite constraint grid. Use no new holdout predictions. Separate the repository inventory, active solvers and their runtime dependencies. A failed replay of a claimed quantity blocks that part of the evaluation until repaired.

## Acceptance

A reader must be able to identify the evidence for every number, rebuild the view offline and see exclusions beside results. A clean replay must detect altered evidence and reject mixed metrics. A GitHub backup is current only after the remote default branch and the local commit agree. Each revision replaces the current view and retains version history in Git.
