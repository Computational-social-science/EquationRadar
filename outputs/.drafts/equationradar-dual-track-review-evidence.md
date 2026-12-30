# Evidence for the two-board design review

[Scope and checks](../.plans/equationradar-dual-track-review-plan.md) · [Reviewed plan](../../PLAN.md) · [R2 contract](../../docs/evaluation-contract.md)

## Source checks

The source researcher, verifier and lead matched the original `literature/llm-srbench-2025/source.pdf` in the parent research project to SHA-256 `8032f7e8949dda71bfa584c9f9a6bf3fa033a6748a2e2d57d0060c7099fe62e3`. The [shared edition record](../../docs/agents.md#read-llmsrbench) is current and reviewed with limitations. The [ICML 2025 camera-ready copy](https://creddy.net/papers/ICML25.pdf) supplies the page numbers. Page previews are derivatives. The digest identifies the original. The [formal publication](https://proceedings.mlr.press/v267/shojaee25a.html) establishes the edition. The [authors' repository](https://github.com/deep-symbolic-mathematics/llm-srbench) identifies the two categories. The following checks cover selected claims.

| Evidence checked in Shojaee et al. | Observation | Implication for this proposal |
| --- | --- | --- |
| Fig. 3 and §§2.1–2.2, pp. 4–5. Appendix E, p. 22 | Changing the target can restrict the valid input domain or obscure the original physical interpretation. The synthetic tasks introduce generated terms. | Pair transformed versions with the parent law. Score a synthetic term against its generator only if the decomposition is identifiable. |
| Appendix A.2, pp. 13–14 | A later portion of a trajectory or the high end of temperature provides the synthetic extrapolation test. | A within-task shift alone cannot establish transfer to a new family or independent experiment. |
| §2.3, p. 5. Appendix B, pp. 14–16, Fig. 11 | The symbolic judge allows free choice of parameters. The example program also clips a denominator. The reported accuracy at tolerance checks every point. | Keep returned coefficients and domain conditions in the local exact judge. Inspect behaviour where a clipping operation binds. Keep pointwise and all-points scores distinct. |
| §3.1, p. 6 and Table 2, p. 17 | DataBlind withholds observations during generation. The implementation table also lists skeleton parameter fitting. | A stricter diagnostic would freeze the proposal before fitting any constants. It cannot identify a model's training history. |

## Benchmark checks for the proposed matrix

**SRBench 2025.** Imai Aldeia et al., [GECCO Companion, pp. 2529–2538](https://doi.org/10.1145/3712255.3734309). The [registered edition](../../docs/agents.md#read-srbench25) has SHA-256 `bf2cc81fa41b8d22900c0cf11cc2e8e03cf06f608c84be0950e3304315f0e46d`. The supplied PDF has SHA-256 `e837c5a0b87f037eda2a066dea2c690a6abb5cfddcb0548ed893b302d333f23e`. Both identify the same publication. Normalized extracted text agreed on all ten pages. The files differ in bytes and in the first page margin. The checks below apply to the stated passages.

| Source | Finding | Consequence for EquationRadar |
| --- | --- | --- |
| Table 1, p. 2531 and §5.4 | The first-principles track includes Kepler with 6 rows, Bode with 8 and Hubble with 32. Some generated targets have 1%, 10% or 20% noise. Bode and Absorption lack a known reference law. | Even assigning all six or eight rows to calibration cannot provide nine independent groups. Identify exact targets and enough groups before scheduling either test. |
| Table 2 and §§3–4, pp. 2532–2534 | The paper describes 30 runs, a six-hour tuning allowance and a one-hour fit. Tuning varies across methods. Fig. 2 uses the maximum test R² over repeats. | Document actual work. Keep this optimistic summary separate from the joint recovery fraction and seed distribution. |
| §§5.1 and 5.5, pp. 2535–2536 | Instrumentation limits energy reporting. The authors propose criteria for retiring methods. | Do not infer energy from runtime alone or treat a proposed retirement rule as an executed leaderboard filter. |

The [2025 branch](https://github.com/cavalab/srbench/tree/dc3f6daa93bf10955df8775256a6f8644f38fd93) lists the methods and [result locations](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/results/README.md#L5-L7). The [matrix](../../docs/benchmark-matrix.md#ten-methods-from-srbench) links the ten adapters inspected. These checks cannot establish successful fitting, the completeness of result files or the fidelity of exported formulas.

**LLM-SRBench.** The lead and a second reader checked the [loader](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/datamodules.py#L20-L87), task accessors and scoring code against the [pinned public metadata](https://huggingface.co/api/datasets/nnheui/llm-srbench/revision/4f22d48100d94125d3af1e7bd40897fcc7f9597d). The [intake table](../../docs/benchmark-matrix.md#llm-srbench-intake) compares the reported counts on pp. 3 and 5 with the metadata. A difference in counts cannot identify a missing or duplicate equation. No gated task files were read and neither loader was executed.

**Prediction intervals.** Tibshirani et al., [Conformal Prediction Under Covariate Shift](https://proceedings.neurips.cc/paper_files/paper/2019/file/8fb21ee7a2207526da55a679f0332de2-Paper.pdf), NeurIPS 2019, Lemma 1, Corollary 1 and §2.2. The exchangeability and support assumptions bound the claim. Applying the rank rule to a maximum residual per independent group is an EquationRadar proposal. Its assumptions need justification for each study. The source check does not establish calibration on any benchmark here.

## Paper and code versions

The [method review](../../docs/method-evidence.md) reports selected readings, static code checks, a table recount, an arithmetic check of one network observation and proposed tests. The papers describe their own results. No engine, checkpoint, proof system or Code Ocean capsule was run for this review. Versioned source references identify what was inspected. They do not establish that a later repository head produced the published results.

| Study and evidence examined | Version and limits |
| --- | --- |
| [Ruan et al.](https://doi.org/10.1038/s43588-025-00904-8), pp. 57–59, 61, 64–65, Extended Data and [supplement](https://pmc-oa-opendata.s3.amazonaws.com/PMC12855010.1/43588_2025_904_MOESM1_ESM.pdf), Algorithm 2, Tables 21–23 and §8 | The 51-page supplied PDF has SHA-256 `e9b7222bc431d24d4754ce31e33460726c474786b623ae5160c474b2a84153ff`. Main article pp. 1–14 of the file, Extended Data p. 15, supplement pp. 16–51. The [Zenodo archive 1.0.0](https://doi.org/10.5281/zenodo.17266354), [reviewed Git snapshot](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/README.md) and [separate package source](https://github.com/x66ccff/PSRN/tree/874f3e8f5cda3d077fc56a4e93953e760c950ce1) are distinct artifacts. |
| [Yu et al.](https://doi.org/10.1038/s43588-025-00893-8), Figs. 1–3 and 5, pp. 164–167, equations 16–18 | Supplied main article, 13 pages, SHA-256 `e3952c0d8edb7144a11f03c851c5d3c9f373395190c5776a41237e57706856dc`. [Author archive](https://doi.org/10.5281/zenodo.16995963) and [Git snapshot](https://github.com/tsinghua-fib-lab/ND2/blob/9ad9a7be2a66495a2d95105687c47e8d91e49602/README.md). The [v1.0 tag](https://github.com/tsinghua-fib-lab/ND2/tree/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f) and the inspected Git snapshot share identical Git blobs for `search.py`, `scripts/search_epidemic.py` and `ND2/search/reward_solver.py`. The comparison also found matching blobs for `train.py`, `simulate.py`, `ND2/GDExpr.py`, `config/synthetic.yaml` and `data/synthetic/KUR.json`. Only the cited passages and one example value were assessed. The main file does not include the supplementary analyses. The [basic search](https://github.com/tsinghua-fib-lab/ND2/blob/9ad9a7be2a66495a2d95105687c47e8d91e49602/search.py#L27-L75) accepts the target array in both the reward and neural paths. Separate the inputs before either sees them. |
| [Hu et al.](https://doi.org/10.1038/s41467-025-61575-7), Fig. 1, equations 3–5, performance measures and [supplement](https://pmc-oa-opendata.s3.amazonaws.com/PMC12228748.1/41467_2025_61575_MOESM1_ESM.pdf) §§I–III, VII–VIII | The [author README](https://github.com/csjtx1021/LLC-Learning-Law-of-Changes-/blob/d1fd3a4c22fec92de58340edb633f10e79a2fa38/README.md#L1-L5), formal Code Availability and [DataCite record](https://api.datacite.org/dois/10.24433/co.3947449.v2) identify the [same capsule, version 2](https://codeocean.com/capsule/9890200/tree/v2). Direct inspection returned HTTP 403. No file or result inside the capsule was verified. |
| [Guimerà et al.](https://doi.org/10.1126/sciadv.aav6971), equations 1–4, Figs. 2, 3 and 5, sampling methods | [Published full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6994216/) and [author repository](https://bitbucket.org/rguimera/machine-scientist/src/315b2d05af406e55cd2baac3e9264b3d715cd847/). The repository reference records the observed revision on `no_degeneracy`. It does not identify the 2020 execution environment. |
| [Cornelio et al.](https://doi.org/10.1038/s41467-023-37236-y), Tables 1 and 3, Fig. 4, [supplement](https://pmc-oa-opendata.s3.amazonaws.com/PMC10097814.1/41467_2023_37236_MOESM1_ESM.pdf#page=17) | The old IBM address resolves to [IBM-Labs/AI-Descartes](https://github.com/IBM-Labs/AI-Descartes/blob/88bda466c605aaff235c160b5bcb7fc61efd1cf0/README.md) under repository ID 484084924. [Symbolic search](https://github.com/IBM-Labs/AI-Descartes/blob/88bda466c605aaff235c160b5bcb7fc61efd1cf0/symbolic-regression/README.md#requirements) lists Java and BARON. [Reasoning](https://github.com/IBM-Labs/AI-Descartes/blob/88bda466c605aaff235c160b5bcb7fc61efd1cf0/reasoning/README.md#setup) reports KeYmaera X with Mathematica. Preserve the exact backend and proof obligation. |
| Representation and forecasting controls | The [EML author page](https://th.if.uj.edu.pl/~odrzywolek/publications/) and [v3 record](https://arxiv.org/abs/2603.21852v3) identify a manuscript. The [code tree](https://github.com/VA00/SymbolicRegressionPackage/tree/c3d890ee844146b48bf951261ac5a3fc8a51bfae) is a separate artifact. For [intrinsic dynamics](https://doi.org/10.1038/s42256-022-00575-4), the check concerns the forecast target and implementation description only. |

**ND² reporting check.** The abstract and main text give a 59.98% reduction in RMSE in the first empirical example. Figure 3f labels the same value, whereas the caption on p. 160 gives 59.68%. The difference is 0.30 percentage points. Preserve both readings until the source statistic can be checked. The caption's seven plotted units do not identify seven independent graph replicates.

### Recount of Supplementary Table 23

The [public PSE supplement](https://pmc-oa-opendata.s3.amazonaws.com/PMC12855010.1/43588_2025_904_MOESM1_ESM.pdf#page=28) has SHA-256 `2c887bc5c2e468c4a6ccb6abed9a431be910eebacf82d16964b97023f0466b72`. Its PDF page 28 (printed p. 27) matched the text of page 43 in the combined file after whitespace normalization. Two readers independently checked the displayed rates and the denominator. The physical page includes the table caption and summary.

The following subtotals are arithmetic implications of the displayed rates, with 20 trials per problem. Each row covers five problems. No trial log entered this calculation.

| Problem IDs | Sum of the five printed percentages in percentage points | Implied successes out of 100 |
| --- | ---: | ---: |
| 1–5 | 120 | 24 |
| 6–10 | 350 | 70 |
| 11–15 | 385 | 77 |
| 16–20 | 250 | 50 |
| All problems | 1,105 | 221 |

The summary gives 160/400. The gap of 61 cannot follow from unequal weighting if all groups have the caption's denominator. The [article record](https://pmc.ncbi.nlm.nih.gov/articles/PMC12855010/) lists source archives for Figs. 3–6 and Extended Data Fig. 1. No per-run ledger for this table was identified in their member lists or the checked Zenodo archive. No linked correction resolving this count was found in the publication records checked on 30 December 2026. Raw results keyed by problem, seed, submitted expression and verdict, or an authoritative correction, could resolve it.

**Code provenance.** The 7,491,724-byte `PSE-main.zip` from Zenodo matched the published file checksum. Its SHA-256 is `f37c453e47fc4bb216239c5b4ab139094d61d1f3705caa97e112ba9be56f035b`. After newline normalization the high-dimensional PSE script and `model/functions.py` matched the pinned repository. The newer regression module inserts missing multiplication signs at two parsing sites. Both versions include the two stop conditions. The [experiment option](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/50dim_experiment/run_manyinput_PSRN.py#L25-L31) defaults to 50 input slots. The [README example](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/README.md#L133-L142) uses 70 slots for 50 observed variables, consistent with supplementary p. 27. The option can be overridden. The actual invocation is needed to establish the setting used in each run.

**Do not infer the cause from the code.** The [high-dimensional script](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/50dim_experiment/run_manyinput_PSRN.py#L71-L117) initializes its success and time accumulators before iterating over problems. Its [summary calculation](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/50dim_experiment/run_manyinput_PSRN.py#L209-L266) divides those running totals by one problem’s run count. The script also saves separate problem logs. There is no evidence here that the running summary populated Table 23. Test a perfect first problem followed by a zero-hit problem. Require the second rate to stay zero in either order.

**Check the executed path.** Clipping appears in [operator helpers](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/operators.py#L44-L55). The [symbol layer](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/models.py#L103-L109) calls modules whose [exponential](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/functions.py#L248-L267) and [division](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/functions.py#L396-L429) forward methods use direct tensor operations. A helper declaration alone cannot establish clipping during screening. Keep native and exported predictions separate until a runtime check confirms their agreement.

### Which neighbour contributes to a node?

The [v1.0 Kuramoto example](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/README.md#L58-L66) gives both a graph expression and a scalar expansion. The [simulator](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/simulate.py#L56-L80) takes the edge list from the nonzero entries of the adjacency matrix. The [evaluator](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/ND2/GDExpr.py#L638-L668) reads the source from column zero, the target from column one and sums into the target. For node $i$ its interaction is therefore $\sum_j A_{ji}\sin(x_j-x_i)$. The displayed scalar expansion in the README is $\sum_j A_{ij}\sin(x_i-x_j)$. Symmetry of the adjacency matrix removes the transpose but preserves the sign difference.

**One published value checks the convention.** The [released KUR.json](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/data/synthetic/KUR.json) has SHA-256 `cefd479c738ddbd645efe86df41f9102e83566f1d84c368a8721609698b40e19`. The graph has 236 nodes, a symmetric binary adjacency matrix and 640 directed edge records. Use zero-based indices, the first time point and the first node. Its neighbours are 1, 7 and 9. The [search defaults](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/search.py#L101-L105) use `x` and `omega` to predict `dx`.

| Quantity | Value |
| --- | ---: |
| Natural frequency at node 0 | −1.2583001966577445 |
| Phase at node 0 | 0.3067042906681201 |
| Neighbour phases in index order | 1.3520746650524709, 2.46158236226362, −0.7323585363410419 |
| Sum of sines of neighbour phase minus focal phase | +0.837399731883 |
| Recorded derivative | −0.420900464775 |
| Natural frequency plus the incoming sum | −0.420900464775 |
| Natural frequency plus the README scalar sum | −2.095699928541 |

The incoming sum gives the recorded derivative to the precision shown. The scalar expansion differs by about 1.674799. This single arithmetic check distinguishes the two conventions on the released example. It cannot establish the performance of ND² or the provenance of other results. The [simulation configuration](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/config/synthetic.yaml#L122-L141) uses `omega0` and `omega` for frequency and derivative. Record the field mapping before comparing a regenerated file with the released one.

**Pretraining provenance.** [The training entry point](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/train.py#L30-L45) names nine pretraining CSV files and `data/synthetic/synthetic.csv` for testing. Those ten paths were absent from the complete Git trees at [v1.0](https://api.github.com/repos/tsinghua-fib-lab/ND2/git/trees/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f?recursive=1) and [the later snapshot](https://api.github.com/repos/tsinghua-fib-lab/ND2/git/trees/9ad9a7be2a66495a2d95105687c47e8d91e49602?recursive=1). A separate [checkpoint link](https://github.com/tsinghua-fib-lab/ND2/blob/d3b63fb2d18f78d7e0ad34622d15ca15596dbc0f/README.md#L37-L43) does not provide a list of training families. This check did not inspect the contents of every separate archive. Family overlap remains unknown. Reserve synthetic families with a documented relation to training, and label any unchecked overlap explicitly.

## Challenges to the design

These are analytic counterexamples and prospective controls. They are independent of any R2 outcome.

| Proposed claim | Case that breaks a weaker rule | Required response |
| --- | --- | --- |
| An accurate residual identifies a new mechanism | With *y* = *x*² and *b* = *x*, *h* = *x*² − *x* corrects the model exactly. Any shift of a common function between *b* and *h* preserves their sum. | Include a flexible baseline and a direct full search. Withhold term identity when the decomposition is ambiguous. |
| A novel tree is a new law | (*x* + 1)² and *x*² + 2*x* + 1 can have different trees. Conversely *x* + 2 and *x* + 3 share a constant-abstracted tree. | Separate domain-qualified identity, raw tree distance and predictive value. |
| A weak deletion warrants permanent exclusion | A small high-order term may be negligible near the centre. | Preserve the candidate, assess grouped deletions in shifted development folds and reserve a new block for any revised candidate. |
| A cancellation proves domain equality | (*x*² − 1) / (*x* − 1) and *x* + 1 agree on regular points. Only one is defined at *x* = 1. | Reject exact recovery on a reference interval containing 1 if the candidate leaves that point undefined. |
| A unit conflict disappears after enough restarts | A dimensionless sinusoid added directly to a length still has incompatible units. | Retain the B candidate and the witness. A corrected expression must repeat checks under a new linked ID. Unknown coefficient units stay unresolved. |
| An anonymous view is always blind | A cache can carry a named sibling into an anonymous attempt. | Reset each attempt from a recorded state. Check for dependence on arm order. |
| Seed recurrence confirms transfer | Several seeds can share one trajectory and one systematic fault. | Count independent families or blocks for inference. Preserve all scheduled attempts in the ledger. |
| A residual hot spot validates the explanation it suggested | Choosing terms after seeing the final domain exposes that domain. | Retire the exposed domain from confirmation. Require a fresh block for the revised claim. |

## Limits of the evidence

[Previous demonstrations](../../docs/route-results.md) used different decision rules. The [reference record](../../REFERENCES.md) records limits on published counts. This review did not enumerate raw tasks, audit every row of a benchmark, rerun an engine, reproduce published scores or open R2 tests. No results from the proposed study enter the review.
