# Benchmark matrix for EquationRadar R2

[Study plan](../PLAN.md) · [Evaluation contract](evaluation-contract.md) · [Design review](../outputs/equationradar-dual-track-review.md)

**Can a router recover more laws than a fixed method with the same resources?** Five CPU methods form the proposed pool for this test. Three neural methods and two structural methods test narrower questions. This is a selection of 10 of the [25 SRBench methods](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/README.md#L27-L45). It records planned comparisons and observed interfaces. No entry has earned an R2 rank.

## Which evidence can answer which question?

| Source | Use in this study | Limit on inference |
| --- | --- | --- |
| [SRBench 2025](https://doi.org/10.1145/3712255.3734309), Tables 1–2 | Compare cost, numerical fit, exported complexity and failures. Separate 12 black-box datasets from 12 first-principles datasets. | Some targets are noisy or lack a known law. Check each task before scoring identity. A published best run cannot represent a new method's recovery rate. |
| [LSR-Transform](https://proceedings.mlr.press/v267/shojaee25a.html), §2.1 | Test a changed target, branch restrictions and sensitivity to context. Group each inverse with its original law. | Public tasks can be familiar. A change of target differs from an algebraic rewrite or an anonymous change of coordinates. |
| [LSR-Synth](https://proceedings.mlr.press/v267/shojaee25a.html), §2.2 and Appendix A.2 | Test a planted correction and the available shift within a task. Keep biology, chemistry, materials and physics separate. | Later time or higher temperature cannot establish two-sided extrapolation or transfer to a new family. |
| Sealed synthetic families | Confirm strict recovery on fresh families with known domains and clean reference values. Include null and planted residual controls. | Changing a seed or coefficient within a known family tests another instance of that family. |
| Held measurements | Test predictive gain in an unseen block. Reserve a second, independent contrast for a mechanism claim. | An unidentified law has no exact symbolic score. |

## Ten methods from SRBench

The [method review](method-evidence.md) describes external controls for parallel enumeration, graph dynamics, structural uncertainty and axiom checks. Keep these extensions separate from the ten methods below.

The links identify the [pinned srbench_2025 branch](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/docs/user_guide.md#L66-L87) and its wrappers. **Core Parity** is the intended comparison. Every method must first demonstrate both budget caps, the same operator semantics, constant fitting and export fidelity. Report incompatible systems separately. If fewer than two methods qualify, pause the routing contrast and revise its scope before confirmation. A lone eligible solver can establish feasibility only. Keep the resource class and the comparison question visible on both boards.

| Group | Method and source | Comparison or check required |
| --- | --- | --- |
| Core Parity | [Operon](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/operon/regressor.py#L145-L207) | The wrapper uses `OperonOptuna` with 100 trials. Charge tuning. Check the printed coefficients against native predictions. It can export up to 100 trees. |
| Core Parity | [PySR](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/pysr/regressor.py#L25-L43) | The wrapper selects one expression with `sympy()`. Version any adapter that exports a full frontier. Count the Julia backend once. |
| Core Parity | [Brush](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/brush/regressor.py#L208-L225) | Its archive export stops at 100 in complexity order. Record truncation before comparing the frontiers. |
| Core Parity | [RILS-ROLS](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/rils-rols/regressor.py#L26-L43) | The population hook returns one estimator. Compare its submitted formula with other selected formulas. |
| Core Parity | [GPGomea](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/gpgomea/regressor.py#L22-L113) | Identify the four-tree `MGPGRegressor` configuration with multiobjective mode off. Recompute nondominance on exported models. |
| Neuro-Symbolic | [uDSR](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/udsr/regressor.py#L215-L236) | Check agreement between the executed program and the exported expression. Record accelerator use. |
| Neuro-Symbolic | [TPSR](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/tpsr/regressor.py#L222-L250) | Test the planning step against E2E. Match the checkpoint, features, preprocessing, refit and total budget. |
| Neuro-Symbolic | [E2E](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/e2et/regressor.py#L7-L44) | Use `e2et`. Require an approved local checkpoint before startup. Disable automatic fetching. |
| Structural subset | [ITEA](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/itea/regressor.py#L68-L83) | Preselect interaction tasks. Verify the domain and meaning of protected square root on export. |
| Structural subset | [TIR](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/methods/tir/regressor.py#L51-L58) | Test rational interactions on the same subset, including denominator boundaries. The export can contain up to 100 models. |

The [tuning script](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/optimize_model.py#L416-L431) saves a selected symbolic model. A [separate evaluation path](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/evaluate_model.py#L343-L378) can request populations. A population hook does not show which candidates survived in a historical result. Restrict archive comparisons to matched exports under the [candidate rules](evaluation-contract.md#candidate-disagreement-and-prediction-intervals).

### Additional controls and the Frontier Bridge

- **Fixed references.** Compare a simple scientific model and a sparse fit over a frozen dictionary. Freeze basis functions, term limits and inner tuning. Count dictionary construction, coefficient fitting and selection. Use gplearn and AFP variants as historical checks. A loss against one of them calls for diagnosis.
- **AI Feynman 2.0.** Include the [external method](https://github.com/SJ001/AI-Feynman) on eligible physics tasks. In Tier B record whether dimensional reduction ran, failed or was skipped. Verify reconstruction in the original units and domain. This control sits outside the 25-method roster.
- **Frontier Bridge.** Compare [LLM-SR](https://github.com/deep-symbolic-mathematics/LLM-SR), [LLM-PySR](https://github.com/XieZikai/LLM-PySR) and [L2G-SR](agents.md#read-l2gsr) within a separate resource group. Pair A, B and C by family. Report each A−C change and the intermediate contrasts. Match LLM-PySR to its standalone engine. Test a learned verifier against the same generator without it and check training-family overlap. Unknown overlap limits claims. Require verified local weights and full cost records.
- **Reserves.** Keep QLattice subject to licence and access review. GP-ELITE and Pantara remain suggested candidates pending source, build and smoke checks. Neither inclusion nor a score is implied.

## LLM-SRBench intake

Freeze [code 6fdbe409](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/datamodules.py#L15-L42) and [dataset 4f22d481](https://huggingface.co/api/datasets/nnheui/llm-srbench/revision/4f22d48100d94125d3af1e7bd40897fcc7f9597d) separately. The upstream loader requests the dataset without fixing its revision. The [data card](https://huggingface.co/datasets/nnheui/llm-srbench) requires access terms. Only public metadata and source code were inspected. No raw task has been certified in this review.

| Source | Transform | Biology | Chemistry | Materials | Physics | Synth total | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ICML pp. 3, 5 and data card text | 111 | 24 | 36 | 25 | 43 | 128 | 239 |
| Dataset metadata, `num_examples` | 111 | 24 | 36 | 25 | 44 | 129 | 240 |

The [ICML report](https://proceedings.mlr.press/v267/shojaee25a.html) gives 239. The physics counts differ by one. The cause is unknown. Neither total establishes the number of distinct, eligible laws.

1. **Reconcile identities.** With authorized access, verify the five Parquet digests and the HDF5 digest against the [file manifest](https://huggingface.co/api/datasets/nnheui/llm-srbench/revision/4f22d48100d94125d3af1e7bd40897fcc7f9597d?blobs=true). Join on domain and problem name. Report duplicates, absent keys, variants, exclusions and family counts. Keep every unmatched record. Withhold the affected aggregate until reconciled.
2. **Check actual splits.** Both [Transform](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/datamodules.py#L25-L42) and [Synth](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/datamodules.py#L49-L87) construct the base [`Problem`](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/dataclasses.py#L39-L56), which reads `train`, `test` and optional `ood_test`. The defined `SynProblem` reads `train_data`, `id_test_data` and `ood_test_data`, but this loader never instantiates it. The card describes OOD for Synth only. Compare raw keys and arrays with the instantiated accessor outputs before relying on either convention. Verify shapes, targets, group overlap, ordering and support for each task. Never count a test as its own extrapolation control or infer two sides from one OOD key. Record unavailable sides.
3. **Isolate the solver.** The [task object](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/dataclasses.py#L23-L45) carries names, descriptions and properties. The [runner](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/pipelines.py#L85-L115) prints and stores reference expressions. Build a separate anonymous training view for Tier C. Keep evaluator files, logs, process state and test inputs inaccessible to the solver.
4. **Reconcile scores.** The [public evaluator](https://github.com/deep-symbolic-mathematics/llm-srbench/blob/6fdbe409b75ea749c0a93c69b6861637d804dec4/bench/pipelines.py#L12-L70) drops NaN predictions before computing NMSE and can score several answers. Preserve that source definition when describing it. For R2 freeze one answer first and report failures on the full support. The remaining finite rows cannot certify success.

## Cost and sequencing

Use **10 scheduled runs per pilot cell** and **30 fresh runs per formal cell**. A cell fixes task, variant, split, configuration, arm, noise and budget. These are EquationRadar design choices. The [2025 instructions](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/docs/user_guide.md#L69-L87) specify 30 trials. Their [split code](https://github.com/cavalab/srbench/blob/dc3f6daa93bf10955df8775256a6f8644f38fd93/experiment/optimize_model.py#L196-L207) also uses the run seed, so variation can include changing rows.

For 24 eligible equations in Tier C, the five Core methods at four noise levels need **4,800 attempts** at 10 runs each. A separate formal study of the same size needs **14,400**. These are illustrations. Twenty-four is neither a power calculation nor a declaration that all 24 SRBench datasets qualify.

Price the router, reference fits, controls, other groups, extra arms, refits, audits and replay separately. The router receives one method's total allowance per attempt. It cannot use the five complete comparator runs as free proposals. Predeclare the hardware, eligible pool and total ceiling before launch. Any reduction changes the registered scope before confirmation. Do not select entrants by their best pilot scores.
