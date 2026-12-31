# EquationRadar research plan

## Phase one · approved 30 December 2026

**What does a Zipf-like word-frequency curve tell us about the order of human speech?** A word rank table fixes the multiplicity spectrum. It discards the sequence of uses. Can even the counts of named words and their first positions, which fix the entire vocabulary growth curve, account for local repeats? This is the current test of whether an equation evaluator mistakes several views of the same evidence for independent support.

**Decision.** Apply the [human speech protocol](docs/zipf-protocol.md) to 46 recordings and the reserved 14 from the same corpus. The primary contrast is observed minus expected adjacent word matches under constrained random order. A negative direction in both sets with both upper interval limits below zero supports the prediction. Report disagreement and inconclusive results in place. Do not replace the outcome with another lag, pool sets or fit a preferred law after inspection.

**Result · 30 December.** The [frozen prediction](https://github.com/Computational-social-science/EquationRadar/commit/cb1b093b1457e1358de928f6c2ada617e36be499) failed. The first set had 24.96 more immediate repeats per 10,000 eligible pairs than expected, with a nominal 97.5% recording-bootstrap interval of +9.45 to +40.66. The reserved set had 0.40 fewer, with an interval of −17.63 to +17.17. The [study record](outputs/equation-evaluation-scales.md) explains how opposite contributions across transcript boundaries can leave an almost unchanged total. [Inspect the figure](index.html#word-order) · [Replay and limitations](outputs/equation-evaluation-scales.provenance.md)

**Boundary decision.** The [strict comparison](docs/boundary-protocol.md) stopped at one reversed time mark in 69,985 and remains unavailable. In the [post-audit analysis](docs/boundary-bounds.md) we allowed every subdivision of the affected recording’s main tiers. Across both sets and both boundary definitions, the within contribution stayed negative and the across contribution stayed positive, even after omitting any one recording. On the finer definition, the within contribution per 10,000 pairs was −18.55 to −17.13 in Parts 1–3 and −31.46 in Part 4. Magnitude depends on the rule. This descriptive check leaves the original verdict intact. [Results and omission ranges](data/phase1/boundary-summary.csv)

**Speaker comparison · 30 December.** The [M2 prediction](docs/speaker-protocol.md) about opposite signs held for both sets, both definitions and every single-recording omission. M2 keeps the speaker-code sequence, code-specific word counts and recording-wide first positions. The [swap check](data/phase1/speaker_support.json) found both directions for every recording with verified boundaries. [Adding the speaker constraints](data/phase1/speaker.json) shifted the total by −6.57 and −7.42 repeats per 10,000 pairs in Parts 1–3 and Part 4. The respective combined across-tier contributions shifted by just −0.12 and −0.15. This exploratory sensitivity check preserves the original verdict. Adding the code sequence and code-specific word counts to M1 leaves a deficit within units and an excess across them.

## Local boundary alignment

**31 December 2026 · Local alignment measured.** See the [AMI protocol](docs/alignment-protocol.md) and [frozen manifest](data/phase1/alignment_design.json). The original Santa Barbara directional test failed. In the reserved recordings, opposing contributions within and across transcript tiers nearly cancelled. The same-code share can remain high when break placement is immaterial. The position pilot also showed that judging ten averages can reverse the comparison over 140 recording-by-bin rates. These findings change the unit of the next test. Keep the positions of real adjacent word pairs and their boundary labels. Leave the equation ranking unchanged. [Review the evidence](index.html#alignment)

**Independent corpus inventory.** We inspected meeting metadata, links and time fields from the [AMI manual annotations](https://groups.inf.ed.ac.uk/ami/download/) ([archive](https://groups.inf.ed.ac.uk/ami/AMICorpusAnnotations/ami_public_manual_1.6.2.zip), SHA-256 `b56e5babb2496b8795deeeda7e71178d7fbc9963f94276cf2a3f4b56ebbc9f9d`). The [meeting categories](https://groups.inf.ed.ac.uk/ami/corpus/meetingids.shtml) separate natural meetings from tasks. The 26 natural meetings form eight connected groups when meetings share a participant tag or series. Eleven tags also occur in the task panel. Setting aside the seven affected task series leaves 112 task meetings in 28 groups for a separate transfer check. Exclude the seven special meetings. Distinct metadata groups do not guarantee statistical independence. A [transcript segment](https://groups.inf.ed.ac.uk/ami/corpus/transcription.shtml) can reflect annotation practice, timing or overlap. It cannot establish intent.

**Result.** In [AMI](outputs/equation-evaluation-scales.md#where-repeated-words-occur-in-ami), both group medians peaked at the observed segment break relative to six shifts. The natural median was +176.23 excess repeats per 10,000 pairs (7/8 groups positive). The separate design-task median was +63.82 (23/28). Both met the frozen sign rule. Excluding two flagged natural meetings left the median unchanged but only six positive groups. The isolated-break check stayed positive in both panels. Whole-segment ordering increased both estimates. The association depends on how we represent speech. Neither a causal mechanism nor a solver ranking follows.

**Calibrated result.** The [frozen simulation and waveform test](docs/conditional.md) passed on both transcript panels and the 26 natural meeting mixes, including prespecified exclusions. The [seven-position tail](data/phase1/conditional.json) at the 150 ms waveform marker was 0.0005. Delaying the marker by one second gave 0.122. Only 464 of 6,688 acoustic flags landed at a transcript break. These measurements may identify different events. The recorded sign sensitivity remains.

**Equation decision.** The [grouped comparison](outputs/equation-evaluation-scales.md#equations-for-isolated-sound-resumptions) retained the centre × prefix-frequency table. It gave lower Brier loss than the PySR and Operon medians in both held groups. Three failed AI Feynman attempts contributed no scores. This is a within-corpus pilot on selected windows. Leave solver rankings unchanged.

**Joint result.** The [paired test](docs/joint-boundary.md) retained excess repetition at both exclusive marker types. Their [direct difference](data/phase1/joint.json) failed the exclusion requirement. In the first meeting, two [mismatched channel assignments](data/phase1/headset.json) exceeded the designated assignment. Withhold speaker attribution and a ranking of the markers. [Inspect the four cells](index.html#joint)

**1 January 2027 · Stop before equation search.** In the [held microphone comparison](index.html#transfer), 6/7 component means favoured designated over mean reassignment (p = 0.0625). Screening removed the denominator for two rotations in IN1009. The available median against the strongest rotation changed from +74.46 to −59.75 per 10,000 pairs. The [decision](data/phase1/transfer.json) leaves speaker attribution open. Keep the earlier word-order findings and solver comparison unchanged.

**Next decision.** Before collecting new outcomes, establish whether an independent speaker activity reference and sufficient marked pairs per control are available. Use those to test the timing detector separately from repeat prediction. Do not tune thresholds on these meetings.

**Why measure individual pairs?** [A finite counterexample](outputs/equation-evaluation-scales.md#does-the-position-of-a-boundary-matter) gives a 76.9% same-code share even when placement within each run is irrelevant. A [second construction](outputs/equation-evaluation-scales.md#one-profile-1024-possible-patterns) holds all ten pilot rows fixed while the signs of ten local contrasts vary independently. An accurate method cannot recover this information from the profile alone.

## Equation fits on the same recordings

**Common data for the solver comparison · 30 December.** [All 34 attempts](data/phase1/position_fit_seal.json) were sealed before scoring. We fitted ten bins in each of recordings 1–46 and compared the frozen equations on all ten bins in each of recordings 47–60. The [paired results](data/phase1/position_summary.json) leave no search method eligible for independent follow-up under the [original rule](docs/speech-pilot.md). All five AI Feynman 2.0 attempts with the third input failed. The two-input attempts all predicted zero. PySR and Operon both completed five seeds in each case. The [figure](index.html#positions) shows why our choice of endpoint matters. M2 reduced the RMSE of the ten averages from 29.73 to 29.46 relative to M1, yet increased the error over 140 rates from 75.39 to 79.35 repeats per 10,000 pairs. The original summaries were known and the equations use whole-recording statistics. This is exploratory reconstruction. We will keep the existing baselines and leave routing and leaderboard positions unchanged.

**Residual check after scoring.** The Operon curve and a preliminary inspection of its losses suggested sensitivity to an extreme M2 value. On the same frozen predictions, use the training minimum and maximum of M2 to mark comparison rows outside that interval, including neither endpoint. For every complete method decompose the mean squared error change when adding crossings. Divide both contributions by the full number of scheduled predictions. Require agreement with the original pooled scores, exact additivity, synthetic error checks and independent arithmetic. If the other rows show the opposite sign, a gain concentrated outside the observed range cannot justify adding the input on the basis of typical conditions. Keep all 140 rows and the original verdict either way. This descriptive check shares all inputs with the pilot. The [replay](data/phase1/position_support.json) assigned −7,550.90 squared rate units of Operon’s change to one exterior cell and +309.42 to the other 139 together. The corresponding contribution of those 139 cells was also positive in all three other complete comparisons. We therefore leave the added input unselected. This is a reason to measure local alignment directly in the next study.

**Scope.** Use case-sensitive human word unigrams. No generated text, model tokens or matched lengths enter. A repeat is a lexical measurement. Inferring a question–answer relation would require human dialogue-act labels and a defined response opportunity. Keep speaker changes and transcript units as sensitivity checks. Neither is an act label. Publish only aggregate evidence.

**Before extending the study**, identify the inference at risk, the additional observable and the decision it could change. A similar curve alone supplies none of these. [Project instructions](AGENTS.md) apply at intake and acceptance. The method registry and planned solver comparisons below are a separate research programme. Their results cannot confirm this word-order hypothesis.

## Primary comparison for a future independent study

**Does routing recover more scientific laws than a fixed method under the same total budget when the training data are noise-free?** The first independent study compares strict recovery rates on blind Tier C tasks from law families withheld from development and pilot testing. Give each family equal weight and retain all scheduled attempts in its denominator. The same submitted equation must match the reference on its stated domain and pass the required scientific, interpolation and two-sided extrapolation checks.

**Two main leaderboards answer different questions.** One measures recovery of known laws. The other tests whether a blind search can find useful new terms. They have separate denominators, evidence requirements and uncertainty. There is no overall rank. The order of studies sets the validation priority only.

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

## Benchmark scope

The [benchmark matrix](docs/benchmark-matrix.md) links each question to its data, methods and limits. The first wave draws **10 methods from the 25 in SRBench 2025**. The registry above describes a different set of repositories.

| Comparison | Entrants | Decision |
| --- | --- | --- |
| Core Parity | Operon, PySR, Brush, RILS-ROLS, GPGomea | Test the router against a fixed method at the same total cost limits. Include a frozen sparse dictionary and scientific baseline. |
| Neuro-Symbolic | uDSR, TPSR, E2E | Record accelerator use separately. Compare planning with the same underlying model where feasible. |
| Structural subset | ITEA, TIR | Test interactions and rational structure on a prespecified subset. |
| Physics control | AI Feynman 2.0 | Test dimensional reduction against the same method without it on eligible physics problems in Tier B. |
| Frontier Bridge | LLM-SR, LLM-PySR, L2G-SR | Compare the same system across information tiers. Check the incremental value of guidance under a fixed total budget. |

Use SRBench for method and cost comparisons. Use public LLM-SRBench tasks to probe changes of target and discovery under a specified shift. Its [published and catalogued counts differ](docs/benchmark-matrix.md#llm-srbench-intake) by one physics entry. Resolve the affected denominator by task ID before any aggregate. Keep it out of the independent confirmation set.

Reserve unseen law families for a private generator. Commit its design before drawing evaluation cases. Keep confirmation data, test labels and the answer key apart from solver development. A new seed alone cannot create an independent law family.

### What the method papers change

The [paper review](docs/method-evidence.md) distinguishes what a search generated, what it selected and what the data can identify. Keep the method attached to its scientific task. Use separate labels for the object of discovery and the evidence or prior used to find it.

- **Parallel enumeration.** Place PSE in a GPU comparison with its own cost audit. Measure whether faster enumeration produces a better single blind submission. Report the gap between finding and selecting a law.
- **Network dynamics.** Compare ND² and LLC on shared graph tasks. Verify edge direction and coupling sign against [a released observation](outputs/.drafts/equationradar-dual-track-review-evidence.md#which-neighbour-contributes-to-a-node). Hold out entire graphs and trajectories. Test a change in degree that separates otherwise indistinguishable mechanisms.
- **Uncertainty and theory.** Use a Bayesian structure prior and AI-Descartes as separate controls. Evaluate predictive uncertainty, recovery and derivability independently.

These are extensions to the [first wave](docs/benchmark-matrix.md#ten-methods-from-srbench). They do not add entrants to the first routing comparison.

## Two main leaderboards

| Board | What the researcher can learn | Evidence shown for each method |
| --- | --- | --- |
| Known-law recovery | Can the method reconstruct a law when its familiar presentation changes? Include LSR-Transform tasks, paired rewrites and untouched law families. | Joint recovery rate, symbolic verdicts, in-domain (ID) errors, lower and upper out-of-domain (OOD) errors, complexity, failures and paired uncertainty by law family |
| Blind discovery | Can a new term explain systematic errors that a strong baseline leaves behind? Include LSR-Synth and separate held-domain tests on measured data. | Baseline and direct-search contrasts, hidden-term recovery where identifiable, recurrence, additional observations and a cost–novelty curve |

The [published benchmark](https://proceedings.mlr.press/v267/shojaee25a.html) supplies transformed and synthetic problems. These are useful public challenges. Reserve independent families for confirmation. Within discovery, show synthetic and measured evidence separately. A hidden generator can adjudicate a proposed term. Measurements alone cannot establish symbolic identity.

### Recovery under training noise

The primary comparison uses **no added noise**. The three positive noise levels measure robustness separately. A gain on clean data can coexist with a loss under noise. Each conclusion stays with the conditions tested.

| Training noise as a fraction of the clean training response standard deviation | Role in the study | What to report |
| --- | --- | --- |
| σ = 0 | Sole primary comparison | Difference in strict joint recovery rates between the router and fixed method, in percentage points, with a paired interval across law families |
| σ = 0.001, 0.01 and 0.1 | Three separate secondary comparisons | The same difference at each level and its change from the clean condition, with uncertainty and coverage |

At every level, show exact identity, joint recovery, structural recovery, identifiable coefficient errors, interpolation and both extrapolation directions. For a reference $2ab$, the estimate $1.9997ab$ preserves the product structure but misses the coefficient by 0.015%. It fails exact recovery wherever the domain allows a non-zero product.

Do not average the four levels into a score or count them as independent families. Keep the original noise in measured data. The [scoring rules](docs/evaluation-contract.md#recovery-under-training-noise) distinguish recovery from robustness.

### Blind discovery and evidence levels

**Measured discoveries enter the board in stages.** A frozen formula can earn a **predictive gain** entry on previously collected measurements if they were kept independent and sealed through selection. **Mechanism evidence** requires an additional independent test in which the proposed term and a credible alternative make different predictions. This distinction lets researchers see a useful correction while its explanation remains open.

These [evidence levels](docs/evaluation-contract.md#graded-admission-for-measured-data) describe the claim. Tiers A, B and C describe the information supplied to the solver. Keep one entry per candidate version and link its tests. A stronger result updates that entry without counting the candidate twice.

**Search for the missing term.** Fit a robust baseline inside each training fold. Search for a correction in residuals computed on training groups excluded from that fit. Include deliberately shifted training groups to expose local failures. Compare the combined predictor with the baseline alone, a more flexible baseline and a direct search for the full equation under matched total budgets. Final test residuals stay sealed through selection.

**Keep uncertain candidates visible.** A dimension conflict in the units arm or an inconclusive term deletion can trigger `quarantined` or `needs_more_data` during exploration. Keep the formula, evidence and cost. Check recurrence across seeds and resolve required constraints before promotion. Repetition cannot erase a contradiction.

**Report discovery cost and structural novelty.** At locked budget checkpoints, pair the distance to the nearest historical expression with the cost to reach it and the number of new independent observations requested and used. Show predictive gain and coverage beside the curve. An unusual tree alone cannot establish scientific novelty. The [discovery protocol](docs/evaluation-contract.md#blind-discovery) defines controls and the evidence needed to release a candidate.

## Scope of the next evaluation

The [proposed evaluation contract](docs/evaluation-contract.md) distinguishes the requested safeguards from numerical choices that still need to be frozen. It defines the information boundary and checks for each of these questions.

1. **Comparable search.** Enforce common time and evaluation limits, grammar and constant optimization. Keep domain priors and full systems in separate comparisons. Record all attempts, failures, environment hashes and resource use.
2. **Leakage and generalization.** Compare named inputs, anonymous inputs with units and blind transformed inputs. Pair algebraic rewrites and fresh synthetic families. For synthetic tasks, report interpolation and both extrapolation directions at four noise levels. Preserve observed noise on measured tasks.
3. **Accurate, inspectable equations.** Freeze one answer before testing and retain its Pareto neighbours. Report recovery, error, complexity, failure and stability separately. The [six-axis profiles](docs/ability-profiles.md) show trade-offs. Polygon area has no decision role.
4. **Mechanism evidence.** Check dimensions in the units arm. Compare frozen and training-only refitted term deletions on unseen inputs. Keep term dependence separate from a causal explanation. Test structural guidance against its unguided engine with the same resources.
5. **Routing value.** Compare the complete router with an independently chosen fixed method, a prediction-only selector and a credible domain baseline. Charge all searches to the router. Preserve negative results and abstentions.
6. **Uncertainty.** Measure [disagreement among competing formulas](docs/evaluation-contract.md#candidate-disagreement-and-prediction-intervals) on each side of the training range. Calibrate prediction intervals on separate ID groups. Report coverage and width under extrapolation as observations. Keep the outer labels sealed until scoring.

## Decision gates

| Gate | Evidence required to advance | If the check fails |
| --- | --- | --- |
| Record integrity | Every planned run has one primary record. The audit detects a missing pair, swapped seeds, hidden answers, incompatible denominators and altered scores. | Quarantine the affected comparison as unverified. |
| Measurement | Correct laws, false rewrites, hidden domain violations, null residuals, planted corrections and incomplete runs trigger their specified outcomes. | Repair the measurement and repeat controls before evaluating real claims. |
| End-to-end pilot | A 20–30-equation smoke suite exercises the complete contract, including missing runtimes, partial coverage and both OOD sides. | Revise the design. Do not reuse pilot cases as independent confirmation. |
| Recovery confirmation | Compare routing with the fixed method on untouched Tier C law families at σ = 0, with paired uncertainty, frozen thresholds and independent replay. | Preserve the negative or inconclusive result. A favourable noisy stratum cannot replace it. |
| Robustness assessment | Report all three positive noise levels separately against the same fixed method. Show changes relative to the clean condition. | Preserve reversals, inconclusive comparisons and missing coverage. Limit the claim to the conditions supported. |
| Discovery · predictive gain | Evaluate the frozen correction once on independently held measurements. Require the registered coverage, error and comparator checks. | Retain the outcome and cost in the exploration record. Report failures and inconclusive results separately. |
| Discovery · mechanism evidence | Test a distinguishing prediction on independent evidence separate from the predictive assessment. | Retain the earlier predictive result within its tested scope. Show whether the proposed explanation failed, remained unresolved or was never tested. |

Both boards default to verified Tier C comparisons at matched budgets. Report continuous outcomes as per-task seed medians with interquartile ranges. Report binary outcomes as counts over scheduled attempts. Show coverage and uncertainty with both. Put Tier A in an appendix and Tier B in the units analysis. Either board may be empty.

## Pilot scope and limits

Use a **20–30-equation development pilot** with **10 runs per scheduled cell**. Test the scorer on known answers, deliberate errors, withheld choices and missing records. Changes confined to a noisy outcome must leave the primary estimate intact. Price a full cell before fixing the total budget.

Plan **30 fresh runs per formal cell** on independent families. Size the study by the number of families needed to detect the minimum useful gain. Thirty starts on one equation still test one family. The [cost example](docs/benchmark-matrix.md#cost-and-sequencing) counts method attempts separately from routing, controls and replay.

The [contract](docs/evaluation-contract.md#before-confirmation) lists the resource limits, comparator, margins and sample size to fix before confirmation. The [design review](outputs/equationradar-dual-track-review.md) lists failure modes. A successful pilot establishes that the evaluation works on those controls. Neither board has passed independent R2 confirmation.

## Keeping the evidence current

Preserve original sources, unsuccessful runs and edition changes. Prefer a verified formal edition when available. Rebuild the [offline view](index.html) from one record per result and check it against the downloadable evidence. A backup is current only when the intended local and remote revisions agree.
