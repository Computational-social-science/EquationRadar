# When the lowest validation error gives a different choice

**30 December 2026 · EquationRadar R1**

[Interactive comparison](../index.html#profiles) · [How to read the six axes](ability-profiles.md) · [Decision rule](router-protocol.md) · [Reproduce or route new data](routing.md)

Across nine procedures, three achieved similar validation errors on an ultrasonic calibration experiment. Only Operon also satisfied the specified attenuation checks in all three folds. On a separate control with a known generator, AI Feynman and PySR both recovered the same law. Their expression trees differed in stability.

## Ultrasonic calibration

The [NIST Chwirut1 observations](https://www.itl.nist.gov/div898/strd/nls/data/chwirut1.shtml) contain 214 responses at 22 distances. We grouped repeated measurements at each distance. Three validation folds used 180 observations at 17 distances from 0.5 to 4.25. We reserved the 34 observations at the five largest distances, 4.75 to 6, for extrapolation. The solvers received only numerical training data. The analyst could access the published reference model. This public-data demonstration has no independent claim of blinding.

**Which fits survived?** We specified a response that stays positive, never increases and varies with distance on probes in [0.5, 6]. We set the accuracy limit at the best mean normalized squared error (NMSE) plus its descriptive standard error, giving 0.035394. The fold training sets overlap. This tolerance has no confidence-level interpretation.

| Procedure | Validation NMSE ± s.e. | Folds passing all checks | Median tree nodes | Decision |
| --- | ---: | ---: | ---: | --- |
| PySR | 0.027404 ± 0.007990 | 2/3 | 7 | Increased with distance in one fold |
| AI Feynman 2.0 | 0.027974 ± 0.005923 | 1/3 | 17 | Negative predictions in two folds |
| Operon | 0.028723 ± 0.009975 | 3/3 | 19 | Selected |
| Exponential | 0.051101 ± 0.019232 | 3/3 | 6 | Above the error limit |

These are the three procedures inside the error limit and the most accurate remaining procedure passing all checks. The [complete decision](../data/routes/chwirut1/decision.json) includes all nine. In fold 1 the exported PySR expression rose from 9.402012 at distance 4.625 to 9.404481 at distance 6. The magnitude is small. The declared monotonicity check still rejects it. At 4.96875 the AI Feynman exports in folds 0 and 1 returned −7.923 and −2.777. The probes apply to the training-selected expression from each search. Other expressions on a solver's frontier may behave differently. [Fold records and counterexamples](../data/routes/chwirut1/trials.jsonl)

**Why keep the tolerance curve?** PySR gave a lower mean squared error than Operon. Operon had slightly more area under the validation success curve, 0.85915 versus 0.85697. The two metrics give different weight to large group errors. The [area integral](ability-profiles.md#how-to-read-a-curve) summarizes performance across tolerances. It has no vote in the choice.

![Observed ultrasonic response, fitted curve and the signed residuals of five held-out distance groups](../assets/chwirut1-response.svg)

**Figure 1 | Predictions at unseen distances.** **a**, Markers show response means and bars span observed minima to maxima. The dashed segment extends the frozen Operon equation beyond the development range. **b**, Each residual is the prediction minus the observed group mean. Group sizes at the five test distances were 5, 6, 5, 5 and 13. [Distance-level values](../data/routes/chwirut1/distance-summary.csv) · [Figure code](../scripts/response_figure.py)

The [24-node refit](../data/routes/chwirut1/model.json) achieved a [group-balanced holdout RMSE](../data/routes/chwirut1/result.json) of **1.751** response units, versus **26.327** for the development mean. The constant predictor is a weak comparator for an attenuating signal. Each distance receives equal weight in this RMSE. Averaging the squared errors of the five means alone would omit variation within distances.

Weighting each observation equally, **16 of 34** predictions fell within 10% and **none** within 1%. Row NMSE was **1.065**. Its denominator is the variance of the test responses. The mean of those responses computed in hindsight therefore has lower squared error. That mean is unavailable at prediction time. The refit underestimated the means at distances 5 and 6 by 1.685 and 1.104 response units. The result supports an extrapolation check against the designated comparator. It leaves the physical origin of the nested exponentials unresolved.

## Known interaction

We generated the [81 ordered pairs](../examples/interaction.csv) on the integer grid 1–9 with response *y* = 2*ab*. Development used 64 pairs and the remaining 17 formed the test set. Probes over [0, 10]² required exchange symmetry, dependence on both inputs and zero response on either zero boundary. The target equation entered only the post-selection equivalence check.

AI Feynman and PySR both reached zero validation error and produced formulas algebraically equal to 2*ab* in each of three folds. PySR alternated between *a*(*b* + *b*) and *b*(*a* + *a*), giving a structural instability of 0.20. AI Feynman returned the same tree each time, giving zero. Five methods were [eligible](../data/routes/interaction/decision.json). The procedure preferred AI Feynman's stable five-node expression, with zero error on [17 of 17 test pairs](../data/routes/interaction/result.json). A stable syntax can break a tie between equivalent laws. It cannot establish a unique mechanism.

The [trial ledger](../data/routes/interaction/trials.jsonl) also records the cost of strict constraints. Operon's validation NMSE was 2.23 × 10⁻¹⁴. Two folds returned approximately −4 × 10⁻⁶ at the zero boundary and failed. Thirteen test pairs have a swapped counterpart in development. This is a positive implementation control with limited evidence for transfer to new unordered pairs.

## Evidence and next test

The [frozen execution version](https://github.com/Computational-social-science/EquationRadar/commit/ae9dbc267f41dff27e8deb6c8234273f0164b7e4) contains the [measured split](../data/routes/chwirut1/split.json), [control split](../data/routes/interaction/split.json), all 54 validation attempts and two refits. Each procedure used the same three folds within each dataset, one seed schedule, a single numerical thread and a 180-second ceiling per call including startup. All 54 attempts returned finite validation predictions. Search grammars, initializations and work per call vary. Fixed time ceilings do not equalize computation. Results describe these two runs.

The [arithmetic replay](../scripts/verify_route.py) checked 153 and 576 validation group errors, respectively. It shares the expression evaluator and uses the recorded constraint and structure outcomes. The [profile builder](../bench_harness/route_profiles.py) separately checks the fold records. A second calculation from the NIST observations reproduced the principal losses, counterexamples and final scores. A [source extractor](../scripts/prepare_chwirut.py) verifies the original [NIST data file](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Chwirut1.dat). The publication copy uses relative input names in the split records.

Before claiming a mechanism, compare plausible attenuation equations on fresh data in a range where their predictions diverge. Before claiming stable method selection, repeat seeded searches over independent group splits and group swapped input pairs together in the control. Keep the present holdouts closed to further model selection.
