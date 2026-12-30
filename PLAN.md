# EquationRadar research plan

**Can a method chosen for a new dataset recover a compact equation that survives extrapolation under the same total budget as a fixed method?** The intended user is a researcher who needs a defensible shortlist, the evidence for each exclusion and a reason to abstain when no candidate qualifies.

The [original blueprint](docs/EquationRadar.md) records the initial questions. This plan governs the proposed R2 evaluation. The [R1 protocol](docs/router-protocol.md), [two demonstrations](docs/route-results.md) and [published comparisons](LEADERBOARD.md) retain their own designs. None qualifies automatically for a new matched comparison.

## What the existing evidence supports

| Observation | Decision it changes |
| --- | --- |
| On the [same 828 archived trial keys](docs/srbench-audit.md#holding-the-trial-population-fixed), switching from symbolic recovery to numerical fit reversed the observed order at all four noise settings. At 10% noise the symbolic contrast was +0.64 percentage points and its interval included zero. The [controller recount](docs/xie-audit.md) also changed the margin when coverage was aligned. | Report each outcome with its judge, denominator and uncertainty. Keep ranks specific to the study. |
| In [Chwirut1](docs/route-results.md#ultrasonic-calibration), Operon alone passed every screen within the error band. Five distances gave a group-balanced RMSE of 1.751 versus 26.327 for the development mean. Only 16 of 34 observations were within 10%. | R1 supports candidate screening. A comparison with a constant predictor cannot establish the benefit of routing or the physical mechanism. |
| In the [recorded split](data/routes/chwirut1/split.json), only 1 of 17 validation distances exceeded the respective training maximum. All 5 final distances did. In the [interaction control](data/routes/interaction/split.json), 13 of 17 test pairs had a swapped counterpart in development. | Match the inner validation direction to the final transfer question. Keep all equivalent forms of a law and exchanged pairs in their proper groups. |
| In the [retrospective sensitivity check](docs/routing-audit-protocol.md), dropping one validation group's score left Operon selected in 17 of 17 cases, with fits fixed. The lowest-loss method changed in three cases. Removing shape restrictions selected AI Feynman provisionally. A band of 0.1 standard errors yielded abstention. | The choice depends on scientific restrictions and the tolerance. A score deletion cannot establish stability under retraining. Keep the R1 test groups closed to further selection. |

## What counts as coverage

The [registry](data/tools_registry.csv) has 14 repositories with metadata. The [measured](data/routes/chwirut1/trials.jsonl) and [control](data/routes/interaction/trials.jsonl) ledgers have nine procedures each. These denominators answer different questions.

| Role | Entries | R1 evidence |
| --- | --- | --- |
| Direct external searches | PySR 1.5.9, Operon through pyoperon 0.6.2, AI Feynman 2.0 through distribution 2.0.7 | Three validation fits per dataset for each method |
| Backend | SymbolicRegression.jl 1.11.3 | Used by PySR, counted once with its caller |
| Other discovery systems | LLM-PySR, LLM-SR, LaSR, DrSR, Syxplain, LangLaw | Tracked, no R1 local trials |
| Benchmark resources | SRBench, LLM-SRBench | Sources of tasks and reported evidence |
| Adjacent work | PySINDy, Zipf analysis example | Different task or research example |

Six built-in baselines complete the R1 portfolio. Their fits do not demonstrate execution of any other repository. A repository release tag, installation replay and observed runtime version are separate facts.

## Scope of the next evaluation

The [proposed evaluation contract](docs/evaluation-contract.md) distinguishes the requested safeguards from numerical choices that still need to be frozen. It defines the information boundary and checks for each of these questions.

1. **Comparable search.** Enforce common time and evaluation limits, grammar and constant optimization. Keep domain priors and full systems in separate comparisons. Record all attempts, failures, environment hashes and resource use.
2. **Leakage and generalization.** Compare named inputs, anonymous inputs with units and blind transformed inputs. Pair algebraic rewrites and fresh synthetic families. For synthetic tasks, report interpolation and both extrapolation directions at four noise levels. Preserve observed noise on measured tasks.
3. **Accurate, inspectable equations.** Apply domain and validation gates before choosing a Pareto knee. Retain its neighbours and the four criteria. Measure symbolic identity, structural distance, prediction, complexity and seed stability separately. The [six-axis profiles](docs/ability-profiles.md) show trade-offs. Polygon area has no decision role.
4. **Mechanism evidence.** Check dimensions in the units arm. Compare frozen and training-only refitted term deletions on unseen inputs. Keep term dependence separate from a causal explanation. Test structural guidance against its unguided engine with the same resources.
5. **Routing value.** Compare the complete router with an independently chosen fixed method, a prediction-only selector and a credible domain baseline. Charge all searches to the router. Preserve negative results and abstentions.

## Decision gates

| Gate | Evidence required to advance | If the check fails |
| --- | --- | --- |
| Record integrity | A scheduled attempt has a traceable record. Swapped labels, missing budgets and altered scores are detected. | Quarantine the affected comparison as unverified. |
| Measurement | Known laws, wrong formulas, hidden domain violations and incomplete runs trigger their specified outcomes. | Repair the measurement and repeat controls before evaluating real claims. |
| End-to-end pilot | A 20–30-equation smoke suite exercises the complete contract, including missing runtimes, partial coverage and both OOD sides. | Revise the design. Do not reuse pilot cases as independent confirmation. |
| Scientific confirmation | A locked design survives independent replay on untouched families or experimental blocks, with paired uncertainty and prespecified decision thresholds. | Report a negative or inconclusive result. Retain the earlier protocol and evidence. |

Only eligible Tier C comparisons appear by default on the proposed local board. Show per-task seed medians at matched budgets, coverage and uncertainty. Put Tier A in an appendix and Tier B in the units analysis. An empty main board is valid when no comparison qualifies.

## Open decision

**Which claim should determine success in the first independent study?** Both options require matched budgets, a frozen rule and independent outer tests.

| Proposed primary study | Unit and comparison | Limit of a positive result |
| --- | --- | --- |
| Known laws, recommended for equation discovery | Pair the router with the fixed method by new law family. Compare the fraction of scheduled attempts that both recover the law and meet the frozen ID and two-sided OOD requirements. | Supports recovery on the sampled families. A high numerical score cannot rescue a wrong expression. |
| Measured transfer | Pair the same policies by independent experiment or specimen block. Compare the fraction delivering an admissible prediction within the application error margins. Report paired losses and coverage. | Supports prediction on the tested blocks. Observations alone cannot supply a ground-truth symbolic identity. |

The [contract](docs/evaluation-contract.md#before-confirmation) lists the quantities to freeze after this choice. The design review found that these claims require different denominators. R2 remains a proposal. Neither claim has passed independent confirmation.

## Keeping the evidence current

Preserve original sources, unsuccessful runs and edition changes. Prefer a verified formal edition when available. Rebuild the [offline view](index.html) from one record per result and check it against the downloadable evidence. A backup is current only when the intended local and remote revisions agree.
