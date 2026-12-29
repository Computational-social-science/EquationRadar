# EquationRadar metrics harness

The Python 3.11+ harness scores a supplied split and builds model-facing views of a caller-provided feature set. It takes no dependency on a symbolic regression engine. Use the frozen task assignments, split membership and run provenance required by the [evidence policy](methodology.md).

## Leakage-control views

Construct a view with `make_trial(tier, features, units=..., context=...)`. Supply only predictor columns from the authorized split, in their declared order. Column lengths must agree. `trial.as_payload()` is the model-facing serialization. It returns a fresh set of lists containing numeric data and the metadata allowed by the selected tier.

| Tier | Model-facing names | Additional metadata |
| --- | --- | --- |
| A | Original feature names | Supplied units for those features and, when supplied, the context |
| B | Ordered aliases `x0, x1, …` | Supplied unit strings keyed by aliases |
| C | The same ordered aliases | Numeric predictor columns |

Keep `trial.variable_map` and any task ID, response, file path or symbolic target in the evaluator. The mapping runs from original name to disclosed name. It allows a trusted caller to compare expressions in a shared coordinate system. Pass only `as_payload()` to a model or adapter. Tier C shields metadata and leaves numeric distributions and column order visible. Use the same values and split across tiers when testing the effect of metadata.

## Arithmetic and structure

`parse_expression(text, variables)` accepts a single ASCII right-hand side over declared identifiers. It allows real decimal literals, parentheses, unary signs, `+`, `-`, `*`, `/`, `**` or `^`, and the one-argument functions `abs`, `acos`, `asin`, `atan`, `cos`, `cosh`, `exp`, `log`, `log10`, `sin`, `sinh`, `sqrt`, `tan`, and `tanh`. The source is parsed into an allowlisted tree. The interpreter applies real-valued arithmetic directly. Source length, tree depth, node count, literal exponent and evaluated exponent are bounded.

`evaluate(expression, row)` returns a finite scalar or raises `EvaluationError`. `evaluate_rows(expression, rows)` represents each undefined row as `None` while retaining its position. Normalize inputs to the intended units and use the same declared variable namespace for both candidates and target. Provide an arithmetic expression accepted by the grammar.

`ast_complexity(expression)` counts one tree node per variable, constant, operation or call. Unary plus is removed and signed numeric literals form one leaf. `tree_edit_distance(candidate, target)` is unnormalized ordered tree edit distance with unit insertion, deletion and relabeling costs. It maps all numeric literals to one node label, preserves variable identities, and sorts child subtrees at addition and multiplication. It preserves subtraction, division and power order and preserves tree association. It is a structural score distinct from exact equality.

## Exact recovery

`symbolic_recovery(candidate, target)` operates on bounded rational functions with exact decimal-derived coefficients and bounded literal integer powers. It compares exact cross-products and records nonzero polynomial conditions introduced by divisions and negative powers. Those conditions are compared conservatively, modulo nonzero scalar factors.

| Status | Meaning |
| --- | --- |
| `confirmed` | Cross-products and recorded domain conditions agree. |
| `different` | Cross-products differ on the common rational domain. |
| `unknown` | The candidate is missing, a function or size lies outside the exact fragment, a denominator is identically zero, or equality on the common domain was established while domain equality remains unproven. |

For example, `2/(2*x)` and `1/x` are confirmed on the same domain. Cancellation in `x/x` versus `1` returns unknown because their explicit domain conditions differ. Distinct conditions can describe the same real domain and the harness intentionally leaves that proof open. The routine addresses rational expressions over real variables and uses the interpreter’s integer-exponent convention for exponent zero. It separately exposes unavailable or undecidable records for denominator accounting. It does not approximate equivalence by testing a finite sample of input points.

## Prediction measures and failures

`score_predictions(targets, predictions)` reports the split size, finite prediction count, NMSE and both versions of tolerance accuracy at 0.01 and 0.1 by default. Evaluate ID and OOD rows separately.

- NMSE divides the sum of squared errors by the sum of squared deviations of the finite targets from their mean. This equals MSE divided by the population target variance. A constant target, an empty or incomplete prediction split, or an unrepresentable floating ratio yields `None` with a reason.
- The same inclusive point predicate is used by both tolerance scores. Absolute prediction error must be at most the tolerance multiplied by the magnitude of the true target. At a zero target, only a zero prediction passes. There is no intermediate division by zero or tolerance inflation. Comparisons use binary floating-point inputs.
- Pointwise accuracy divides the number of passing predictions by all declared rows. The all-points score is one if every row passed, otherwise zero. Undefined predictions fail the accuracy predicate and remain in each nonempty denominator. Both accuracy measures are undefined on an empty split.

Keep these metric names distinct in exported results. A published per-equation all-points score and a pointwise fraction measure different outcomes even when their numerical thresholds match. Keep symbolic unknowns and numeric failures visible in the scheduled cohort.

## Run and budget summaries

Use `summarize_seeds(records, lower_is_better=..., k=...)` with the predeclared seed ordering. It reports the median among available test values together with scheduled and available counts. Best-of-`K` selection uses only validation values in the first `K` scheduled records. Validation ties follow input order and an unavailable selected test value remains unavailable. Do not order the seed list by test scores.

`paired_bootstrap_interval(left, right, ...)` requires the same planned pair IDs in both arms. It resamples complete pairs using a supplied seed and reports the mean left-minus-right difference and a percentile interval. Choose an independent resampling unit for the intended claim and report coverage. With fewer than two complete pairs, the interval is undefined. `anytime_incumbent(checkpoints, budgets, ...)` carries the best observed validation score forward at ordered budget checkpoints. Its cost axis is supplied by the caller and must have a common meaning across methods.

## Local checks

Run `python -B -m pytest -q -p no:cacheprovider tests/test_harness.py` from the repository root. The fixtures exercise exact and deliberately wrong equations, unsafe syntax and resource bounds, partial split predictions and zero conventions, leakage-control views, and validation-only selection. These fixtures check software behavior and do not constitute an empirical result.
