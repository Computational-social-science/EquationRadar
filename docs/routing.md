# Route a scientific dataset

[Protocol and decision rule](router-protocol.md) · [Read the six axes](ability-profiles.md) · [Interactive profiles](../index.html#profiles) · [Results and scope](route-results.md)

The operator fits the registered methods on your data, compares their out-of-fold predictions and checks scientific restrictions you specify. Its output is a fitted expression with an evidence record, or an explicit reason for withholding a choice. On a new dataset start a new run. The results in the paper leaderboard do not enter the decision.

## Run a complete example

Use Python 3.11 or later with NumPy. The offline replay and report builder use the standard library. These commands run from the repository root. Choose a fresh output directory whose parent exists.

~~~sh
python -m bench_harness.route fit examples/interaction.csv --target y --features a,b --rules examples/interaction.rules.json --out my-run
python -m bench_harness.route predict examples/new-inputs.csv --model my-run/model.json --out my-predictions.csv
python scripts/verify_route.py examples/interaction.csv my-run
~~~

Open `my-run/report.html` locally. A run with no eligible procedure has no prediction model. Its decision and evidence remain available. For an existing run without a report, use `python -m bench_harness.route_profiles my-run`. The writer refuses to overwrite a previous report.

To apply the operator to a new dataset, replace the input, feature and response columns, and restrictions. For example, the following design keeps runs on each specimen together.

~~~sh
python -m bench_harness.route fit study.csv --target response --features pressure,temperature --group specimen --rules constraints.json --out study-run
~~~

The response and predictors must be finite numbers with distinct CSV column names. Use the original column names for the command. The first named predictor is `x0`, the second is `x1`, and so on in formulas and rules. The declared order is saved. A grouping column is never a predictor. By default repeated predictor vectors stay together. A repeated vector assigned to conflicting explicit groups is rejected. Do not use a random group split for longitudinal forecasting. An ordered split can reserve the largest values of one predictor using `--holdout-high`. Each group must have one value on that coordinate.

### Declare a mechanism before fitting

For the two-input example the [rules](../examples/interaction.rules.json) require exchange symmetry, a zero boundary and nonconstant responses to both inputs. For the NIST experiment the [rules](../examples/chwirut1.rules.json) encode the attenuation hypothesis. Supported fields are as follows.

| Field | Example | Meaning |
| --- | --- | --- |
| `domain` | `{"x0":[0,10],"x1":[0,10]}` | Closed evaluation bounds for every alias |
| `positive` | `true` | Strictly positive output on the probes |
| `monotone` | `{"x0":"decreasing"}` | Non-increasing response when varying one coordinate. Use `increasing` for non-decreasing behaviour |
| `swap` | `[["x0","x1"]]` | Invariance under exchange of two inputs with the same bounds |
| `zero_when` | `["x0"]` | Output zero on the tested boundary at x0 = 0 |
| `required` | `["x0","x1"]` | Both inputs must affect the response at some probes |

Choose compatible restrictions with scientific justification. For example, strict positivity conflicts with a zero boundary at a tested point. With no restrictions the route is explicitly **provisional**. The grid can miss singularities or violations between probes. Arbitrary units, dimensional consistency, causal direction and parameter identifiability require separate evidence.

### Choose the methods and runtimes

The default list is fixed below. `--methods linear,sparse,pysr` restricts a run to an explicitly named subset. Keep the whole list for a full screen. Every selected candidate receives every fold, even after a failure. The first six use the current Python interpreter. Other solvers use separate trusted environments, each receiving just the training arrays, aliases and seed. A missing runtime produces an unavailable record. It cannot earn a lower error through omission.

| Method ID | Family and fit |
| --- | --- |
| `linear` | Affine least squares |
| `quadratic` | All linear terms, squares and pair products with intercept, for up to five predictors |
| `sparse` | Select one training-derived library term with scaling and optional offset |
| `power` | Multiplicative power law fitted in log coordinates, requiring positive predictors and responses |
| `exponential` | Log-response affine fit, requiring positive responses |
| `reciprocal` | Reciprocal-response affine fit, requiring nonzero responses |
| `pysr` | [PySR](https://github.com/astroautomata/PySR) 1.5.9 using SymbolicRegression.jl 1.11.3 |
| `operon` | [Operon](https://github.com/heal-research/operon) through pyoperon 0.6.2 |
| `aifeynman` | [AI Feynman 2.0](https://github.com/SJ001/AI-Feynman/tree/a05bc4a5be23d6eb3e1d0b2f7eb1ab5b78a920ad), distribution 2.0.7 |

To enable native searches, set `EQUATIONRADAR_RUNTIMES` to the **absolute path** of a trusted local JSON configuration. Start from [the example](../examples/runtimes.example.json). Supply absolute interpreter paths, and supply the installed Julia project and depot. Julia's depot separator is platform specific. The optional `wsl` field selects a registered local Linux distribution from Windows. Omit it for an interpreter native to the host. Do not use a configuration supplied by an untrusted dataset. The operator does not install packages or contact an inference provider.

The [worker settings](../bench_harness/native_fit.py) specify the checked engine and runtime versions. Each trial runs in a separate process with one numerical thread and a 180-second cap by default. Upstream search budgets and startup times differ. The same ceiling does not equalize search operations. A time-limited solver may produce different expressions on a new run. The current dispatcher handles up to 16 predictors and 100,000 training rows per call. A method can impose a tighter grammar or input limit. The [software registry](software.md) also tracks research systems without an executable adapter. They receive no local score.

## Reproduce the measured example

Download the original [Chwirut1 data file](https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Chwirut1.dat) into the ignored directory `local/` without changing its line endings. The extractor verifies the source bytes and the two-column output. It excludes the certified coefficient values and all other header material.

~~~sh
python scripts/prepare_chwirut.py local/Chwirut1.dat local/chwirut1.csv
python scripts/verify_route.py local/chwirut1.csv data/routes/chwirut1
python -m bench_harness.route fit local/chwirut1.csv --target y --features x --holdout-high x --rules examples/chwirut1.rules.json --out local/new-calibration
~~~

Use the middle command to audit the published records. The final command is a fresh experiment. It requires the three configured native runtimes for the full nine-method comparison.

## Inspect what happened

| File in a run | Evidence |
| --- | --- |
| `split.json` | Input SHA-256, feature aliases, exact group and row assignments, training seeds and timeout |
| `trials.jsonl` | One record per fold and each attempted refit. Includes failures, timings, formulas, training settings, validation group errors and any constraint counterexamples |
| `decision.json` | Cross-fitted baseline, predictive anchor, tolerance, structural diagnostics, eligibility and reasons recorded before the refit |
| `model.json` | Frozen usable expression and feature order when the refit passes |
| `result.json` | Final status, holdout coverage, group-balanced errors and comparison with the development mean |
| `report.html` | Offline comparison, tolerance curves, exact method values, SVG and CSV downloads |

Keep local run directories private when the data are sensitive. Splits include file paths and group values. Equations and validation summaries can also disclose information. Only the two documented examples are included in the repository's publication build.
