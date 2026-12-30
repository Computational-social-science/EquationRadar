# Reading the solver profiles

[Open the profiles](../index.html#profiles) · [Read the findings](route-results.md) · [Routing protocol](router-protocol.md) · [Run the comparison](routing.md)

## What the picture answers

For a **single dataset and split**, which method gives the most consistent predictions, respects the stated mechanism checks and returns a usable equation within budget? The profiles use out-of-fold predictions. Only the selected procedure sees a separate test evaluation, after its equation has been frozen. Switch between measured data and the planted control to see which conclusions depend on the task.

The layout adapts the [ADeLe ability-profile notebook, code cells 2–3](https://github.com/Kinds-of-Intelligence-CFI/ADeLe-AIEvaluation/blob/816321f327dfe66910b72b514156aaa296b15f00/ability_profiles/scc_and_ability_profiles.ipynb). That analysis separates systems by family, shows a curve across levels of demand and uses an integral of each fitted curve as a spoke. It uses weighted logistic fits with a synthetic anchor. EquationRadar retains the parallel panels, fixed axis order, shared scale, family colours, linked curves and numeric export. Each local record contains prediction errors for held-out validation groups. The curve therefore counts observed groups at each tolerance directly. No synthetic anchor, logistic fit or extrapolation beyond the displayed tolerance range is needed. Missing values leave gaps. The polygon area has no role in the decision.

## How to read a curve

Let *e*₍g₎ be the root mean squared prediction error of a validation group divided by the development response standard deviation. At tolerance *t*, the curve reports the fraction of groups for which *e*₍g₎ ≤ *t*. Every jump is an observed group. All groups stay in the denominator, including those beyond the displayed range. Select a method and change the tolerance to compare it with the chosen route.

A group with error 0.2 contributes a rectangle of height 1/*G* and width 0.8 to the area between tolerances 0 and 1. An error above 1 contributes zero. Summing the rectangles yields the mean of max(0, 1 − *e*₍g₎). This quantity is an integrated success fraction over the declared tolerances. It differs from the selection loss, which weights large errors quadratically. The [counting proof](../proofs/ProfileArea.lean) and [controls](../tests/test_route_profiles.py) check the arithmetic.

## Six fixed axes

Every axis runs from zero at the centre to one at the perimeter. The pages use the same coordinates for each family. Absolute timing comparisons are specific to this computer, software and runtime configuration.

| Axis | Quantity | What a value of one means |
| --- | --- | --- |
| Fit AUC | Area under the empirical tolerance curve from 0 to 1 | Zero validation error on all measured groups |
| Group wins | Fraction of groups with MSE strictly below that of the cross-fitted constant baseline | Every group improves on the baseline |
| Constraints | Fraction of validation fits passing every declared restriction | All fold expressions pass all finite probes |
| Stability | One minus mean pairwise, constant-abstracted tree edit distance, normalized per pair by the sum of tree sizes | The compared tree representations coincide |
| Simplicity | 1 − log₂(median node count) / 7 | One node. The parser admits at most 128 nodes |
| Time left | 1 − log(1 + median launch-to-return seconds) / log(1 + timeout seconds), clipped to [0, 1] | Negligible duration relative to this scale |

The validation table supplies NMSE, its descriptive standard error, observed coverage and raw measurements. A missing scientific restriction produces no constraint score. Failed or partial methods remain visible with their reasons and receive no complete profile. An unconnected spoke cannot stand for zero performance. The radial transformation of time makes differences in short runs visible. It cannot establish hardware or optimizer equivalence.

## How to audit a profile

The [README figure](../assets/chwirut1-profiles.svg) is an export of the default measured view. With Playwright and Chromium installed, run `node tests/check_profiles.cjs` to compare the export with the saved SVG, exercise both datasets and verify the score downloads. Use `--write-snapshot` after reviewing an intentional change. The offline site itself requires no browser automation.

Read the [implementation](../bench_harness/route_profiles.py) and compare it with the selected run's split, trial ledger, decision, model and holdout record. The profile builder checks identities, cohort membership, eligibility, group scores, measured constraints and agreement with the frozen equation. Use the raw-observation verifier for an independent arithmetic check. Never compare polygon sizes, sum the six axes, or use the test error to choose another procedure.
