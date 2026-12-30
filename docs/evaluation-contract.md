# Proposed evaluation contract for EquationRadar R2

[Research plan](../PLAN.md) · [R1 decision rule](router-protocol.md) · [R1 evidence](route-results.md) · [Existing metrics](metrics.md) · [Known failure modes](failure_modes.md)

A researcher should be able to follow one equation from the scheduled trial to its prediction and see exactly which observations, constraints and resources shaped the choice. This document specifies how to test that claim. It records proposed controls and defaults for review. A preregistration and independent experiments are still pending.

## Two independent boards

The first independent study tests **recovery of known scientific laws**. The parallel **blind discovery** board evaluates evidence for an added term. Keep the two boards separate through scheduling, selection, inference and reporting. Each board needs its own manifest, eligibility rule and family of statistical comparisons. There is no combined score.

## Separate three comparisons

| Question | What may change | What must stay fixed |
| --- | --- | --- |
| Does one search strategy recover more laws? | Proposal or search algorithm | Training rows, disclosed information, hardware allocation, both budgets, operators, constant optimization, stopping rule and judge |
| Does a prior or controller help? | One declared intervention such as a concept library or structural verifier | Base engine, prompt information, paired tasks, input transformations and total resources. Charge the intervention to its arm |
| Is routing worth its cost? | The policy for allocating a common total budget and selecting one equation | Independent tasks, available data, total resources, external scoring and delivery criteria |

Give a fixed competitor the whole policy budget. The router must pay for screening, repeated starts, optimization, any model inference, selection and refitting. An accuracy-only selector may use the same candidate pool to isolate the effect of the decision rule. That comparison alone cannot value the cost of generating the pool.

Select the fixed comparator using separate development evidence. Also include a simple domain model with fitted parameters and a training-only constant. For attenuation, the [NIST model family](https://www.itl.nist.gov/div898/strd/nls/data/chwirut1.shtml) suggests a useful comparator on new data. Never import coefficients certified on observations being tested. Keep incompatible engine configurations in a separately labelled end-to-end comparison.

## Protect the evidence boundary

| Partition | Permitted uses | Information that stays sealed |
| --- | --- | --- |
| Development tasks | Choose the contract, pilot cases, budgets, margins and judge. Estimate resource requirements | Confirmation families, outcomes and seed schedule reserved for assessment |
| Training rows within a new task | Search, learn transforms and fit constants | Inner validation labels, final labels, generator, equivalence map and any hidden context |
| Inner ID and OOD validation | Check admissibility, compare complete frontiers, choose a knee and record sensitivity | Final ID labels, each outer OOD side and any held domain |
| Frozen model and policy | Save formula, coefficient values, transformation, selected and neighbouring indices, diagnostic ablations, fallback rule and digests | Test labels until every competing arm is frozen |
| Outer ID and OOD tests | Score every frozen policy once, including failures. Evaluate predeclared diagnostic ablations | Results cannot feed back into selection, refitting, stopping or thresholds |

Start each scheduled attempt from the same hashed development state for its configuration, with its assigned seed. Reset prompt histories, fit caches, learned concept libraries and any retained search population. No cross-arm or cross-family feedback is allowed. Repeat a paired case in reverse order as a leakage control. Log initial state and access to sealed labels. Evaluate online transfer separately with a declared sequence and cumulative costs.

A task family stays together across development and confirmation. Algebraic rewrites are paired variants of the same underlying law. Within a task, split by independent specimen, run, location or unordered input pair as appropriate. Repeated readings share a group. Hold out full groups for interpolation. For high-side transfer, validate on larger coordinates than those used for fitting. Mirror the design for low-side transfer. Match fitting and evaluation weights to the stated independent unit, or disclose the discrepancy.

For a training interval [a, b] with width *w*, test interior points and disjoint exterior bands on both sides at distances from 0.2 × *w* to 0.5 × *w* beyond the boundary. Define closer, disjoint inner validation bands before sampling. For multiple inputs, specify which coordinates move and whether shifts are joint. Check physical support before scheduling. A forbidden side is out of scope and cannot silently count as passed. Keep known undefined target points in a separate singularity challenge. Count undefined predictions wherever the target is defined.

For synthetic equations, add zero-mean Gaussian noise to training responses only. Use σ ∈ {0, 0.001, 0.01, 0.1} times the clean training response standard deviation. Reuse paired noise draws across methods and information arms. Preserve clean evaluation targets. Report each noise and side separately. A constant target gives undefined NMSE with its reason.

For measured blocks, keep the original observations and their noise. Describe repeat measurements, physical support and uncertainty. Group repeats before splitting. With no reference law, leave symbolic recovery and reference TED unavailable. Use distances between repeated fits for stability. Record structural distance to a dated library separately as `TED_history`. It has no ground-truth interpretation.

## Control information and memory

| Arm | What the solver receives | Interpretation |
| --- | --- | --- |
| A | Original names, units and a vetted domain description free of the answer | Context-rich reference in the appendix |
| B | Aliases and correct units with no narrative | Units analysis with dimensional checks |
| C | Anonymous numeric columns, no units or context, a hidden permutation and invertible affine changes of coordinates | Blind main comparison |
| C₀, proposed control | The original numeric columns under aliases, without units or text | Separates metadata removal from the added coordinate change |

Freeze the random permutation and nonzero scale and offset for each feature using training information only. Before scheduling exact recovery, require a witness that the transformed law can be expressed with the common grammar, coefficient representation and size cap. Seal that witness with the evaluator. Keep unsupported cases in a separate coverage count. Use the same map for methods in the same paired cell. Apply the same map to every split. Keep its inverse, task identifiers and source paths out of the solver payload. Retain the exact coefficients. If the solver sees *z* = *T*(*x*) and returns *g*, judge *g*(*T*(*x*)) against the original *f*(*x*) on its original domain. Undo any target transformation as well. Report the AST size in search coordinates, the cost of converting coordinates and TED in original coordinates separately.

The [existing masking helper](../bench_harness/anonymize.py) preserves order and values in its legacy C view. That view corresponds to the proposed C₀ check. An alias-only run cannot be promoted to the stronger R2 Tier C. Record which metadata each adapter actually consumed. Supplying units to an interface that ignores them cannot test a unit prior. A numeric-only engine can serve as a control for a text-sensitive system. Keep the same ground-truth equation across corresponding runs. Use a separate identity for every independent law family.

Report the paired contrast ΔSA = SA(A) − SA(C), with uncertainty over families. It captures sensitivity to context **and** representation. A paired A versus C₀ comparison holds numeric coordinates fixed. A C₀ versus C comparison isolates the coordinate intervention. Use matched rewrites, novel synthetic families, and small changes in constants as additional controls. Neither a difference nor its absence identifies memorization on its own.

**Optional diagnostic for text-capable solvers.** The published [DataBlind procedure](https://proceedings.mlr.press/v267/shojaee25a.html) withholds data during hypothesis generation and lists separate parameter optimization (§3.1, p. 6 and Table 2, p. 17). In the proposed stricter control, give the solver A’s vetted metadata and inference ceiling with no rows or numerical feedback. Freeze its answer without fitting any parameters. Report a structure-only answer without numerical scores. A success shows that this solver could propose that answer without these rows. This diagnostic is outside the main boards.

## Account for compute and missing attempts

Schedule unique cells before starting. One JSONL record represents one attempt. The attempt key combines study, board, task family, equation, variant, split, tool and configuration, information arm, noise, seed and budget. Keep the original attempt and a linked reason for every retry.

| Record section | Minimum evidence |
| --- | --- |
| Identity and provenance | `run_id`, tool name, version and `commit_sha`, harness commit, platform, Python and Julia dependency hashes as applicable, model and prompt digests when used, input and split checksums |
| Dataset | Family, equation and variant IDs, `split`, `anon_tier`, `noise_sigma`, seed, scheduled `seeds`, transformation digest and manifest ID |
| Budget | Limits and actual `wall_clock_sec`, `n_evals`, `cpu_core_hours`, `gpu_vram_peak_gb`, GPU hours, input and output token counts and `llm_tokens_cost` with basis and units |
| Search | Allowed operators, optimizer, initialization, iteration limit, precision, hardware, workers, search and refit cost, final candidate and retained frontier digests |
| Outcome | Execution status, failure category, coverage, symbolic verdict, TED, AST count, split-specific NMSE and accuracies, divergence counts, dimensional status, selection and audit references |
| Discovery | Fold and baseline IDs, residual source groups, correction and full formula, checkpoint, candidate status and reason, parent ID, archive and nearest match, new groups requested and used, measured rows, predictive contrasts and evidence level |

Stop at the first binding time or evaluation cap. Define an evaluation in the registered runner contract. Count every full objective call used for candidate scoring or constant fitting, including unsuccessful calls. Log partial evaluations, gradients and cache hits separately. If an engine cannot report comparable work, withhold the parity label. An unused resource may be recorded as zero with evidence. An unobserved resource remains unknown. Do not convert tokens to money without a stated cost basis. Inference must use verified self-hosted weights.

For search-only comparisons restrict operators to `+, -, *, /, pow, exp, log, sin, cos`. Pin real-domain semantics, allowed exponents, optimization steps and stopping rules. Custom operators require an explicit prior arm. Equal time and evaluation ceilings do not establish equal realized work or energy use. CPU and GPU hours and peak memory are insufficient to measure energy. Compare prespecified matched checkpoints and expose actual utilization.

Every scheduled cell needs a record or a documented absence. Distinguish timeout, out of memory, rate limit, unavailable runtime, unsupported input, invalid syntax, undefined arithmetic, divergence, failed optimizer, withheld choice and incomplete evidence. Keep failure taxonomy separate from the numeric outcomes. Missing tier, seeds, budget, hashes, duplicate or mismatched keys, or a missing scheduled record make the affected comparison `unverified`. CI checks schema, key completeness, hashes and consistency. Heavy fitting belongs to offline or self-hosted runs.

## Blind discovery

### What is hidden

[LLM-SRBench](https://proceedings.mlr.press/v267/shojaee25a.html) (§§2.1–2.3 and Appendix A, [edition record](agents.md#read-llmsrbench)) changes the target variable in LSR-Transform and combines known and synthetic terms in LSR-Synth. A change of target can require a branch restriction. Record the valid branch, input support and parent equation. A singular inversion or a changed causal interpretation needs a separate flag. A Tier C change of input coordinates is a separate intervention. Keep all variants of a parent family in one partition.

In the [published protocol](https://proceedings.mlr.press/v267/shojaee25a.html) (Fig. 3 and §2.3, pp. 4–5), the symbolic judge compares structure after removing parameter and constant values. The published synthetic splits use later time points or higher temperatures (Appendix A.2, pp. 13–14). Such a split tests extrapolation within a problem and cannot by itself establish transfer to another family. Here, `SA_exact` retains coefficients and domain restrictions. Keep the published structural score in the literature record. A task without a legitimate second OOD side can still inform the public challenge, with that side marked unavailable.

Use published tasks as public challenges. An anonymous interface cannot establish that a public problem was unseen during model training. Reserve new generators or sealed measurements for independent tests. Lock their provenance and keep their identities, answers and any matching archive entries outside the search. Label changed splits or judges as EquationRadar adaptations. Do not import published scores into either local board.

| Evidence in the discovery board | Check after the formula is frozen | Strongest supported conclusion |
| --- | --- | --- |
| Hidden synthetic correction | Compare the whole function with the generator. Compare the added term with a hidden reference only if the baseline and decomposition are identifiable. | Recovery of a planted effect on this task |
| Unseen measured domain | Compare the frozen correction with the robust baseline, a flexible baseline and direct search on the same independent blocks. Retain uncertainty, failures and support limits. | Predictive gain on the tested domain when the admission checks pass |
| Independent discriminating observation | Before revealing a separate outcome, record where the correction and a credible alternative predict different values, the expected difference and the tolerance. | Mechanism evidence favouring the tested explanation over the named alternative within the stated conditions |

Keep these evidence types separate. A synthetic generator supplies a known answer. A measured domain without a reference law has no SA or reference TED. No method earns a claim of a new natural law from a single benchmark result.

### Fit the baseline and search the residual

1. **Divide by independent group.** Seal an entire outer domain before inspecting residuals. Split the remaining data into training groups, inner selection groups and, when required, an independent development check. For a shifted search, construct pseudo-OOD folds inside training. Preserve time order for forward transfer. If a domain has guided the search, move it to development and obtain a fresh test domain.
2. **Generate residuals out of fold.** Fix the robust baseline class, tuning rule and fold map before search. For observation $i$ in a group held out in training fold $k$, set $r_i = y_i - b_{-k}(x_i)$ with preprocessing, hyperparameters and coefficients learned without that fold. Generate residual targets only for training rows. Predefine how to detect systematic residuals across training folds and how to stop when none recur. Log any weighting of difficult regions.
3. **Search for a correction.** Fit a symbolic or bounded program *h* to the training residuals. Compare *b* + *h* on inner groups in the original response units. Keep the option *h* = 0. If the baseline uses domain knowledge, give the same information to all arms of a separate prior comparison. Open program search needs the same declared grammar and execution limits for each competitor or a separate systems comparison.
4. **Compare the entire procedure.** Give each of the robust baseline alone, direct full-equation search and baseline plus residual search the same total ceilings and data access. Include preprocessing, fold fits, rejected terms, refits and retries. Also compare with an equally funded, more flexible baseline. Refit using training rows alone. Check the actual deployed sum on inner groups withheld from fitting. The final baseline can differ from the smaller fold fits that supplied the residuals. Lock the refit recipe, final baseline, correction and summed prediction before revealing outer labels. A gain over the baseline tests added value. A gain over direct search tests the search strategy.
5. **Try to falsify the term.** Use a null with no added effect, residuals permuted within exchangeable training strata, an omitted baseline term, a planted weak correction that matters only outside the centre and an algebraic rewrite. Recoveries on the null measure false positives. Simulate the complete selection process for these controls. Freeze acceptable false-positive and detection rates before judging them. If exchangeability fails, replace permutation with a matched null generator.

For example, when *y* = *x*² and *b* = *x*, the correction *x*² − *x* predicts perfectly. A quadratic baseline would remove the residual entirely. In general, a baseline *b* and correction *h* give the same sum as *b* + *q* and *h* − *q*. A more flexible baseline can absorb an apparent discovery. Specify a reference baseline and identifiable term class or report only improvement of the full function. For a synthetic term claim, require recovery of the complete law as well as the specified identifiable correction.

### Preserve weak signals without relaxing final checks

| During exploration | Evidence retained | Proposed exit rule |
| --- | --- | --- |
| `quarantined` | A demonstrated constraint conflict, its witness and the original expression | A corrected expression receives a linked ID and repeats all required checks. Recurrence cannot clear a contradiction. |
| `needs_more_data` | Unknown coefficient units in B, weak or unstable leave-one-term-out (LOTO) evidence, or too few informative observations | Use reserved development groups, documented units or a prescheduled data increment. Never add a free unit solely to pass. Recheck on the locked rule. |
| Eligible for selection | Valid formula and all checks required at this stage, with an audit trail | Only eligible candidates can win the validation decision. The final independent assessment can still reject them. |

Log the fraction of scheduled seeds in which each canonical term reappears and the fraction in which it qualifies. Do not use those seeds as independent replications. A weak LOTO result leaves a mechanism claim open even when the full function can be scored for prediction. Group interchangeable terms and repeat deletion with training-only refits. If the interval still crosses the release margin, retain the group as unresolved. Undefined predictions, invalid syntax and exhausted budgets keep their failure codes. Tier C never infers a unit conflict from missing units. A hidden scientific check can change the final verdict only after the policies have been locked. A preregistered rule may score that frozen submission once. Changing the candidate or the rule after seeing a score requires a new independent block.

### Discovery cost and structural novelty

Freeze a dated historical library *H*, its source list, digest, inclusion rules and coverage by domain before starting. Keep it with the evaluator. Exclude leaked answer keys and copies produced by the challenge. Preserve independently documented prior matches, even when they match a test formula exactly. Such a match rules out a claim of structural novelty against that archive. Report public overlap and ancestry separately. An archive used as a search prior requires a separate treatment. Archive distance is descriptive and must never feed back into a blind search.

Choose every predictive comparator before outer scoring. A nearest historical match found retrospectively is descriptive only. At each locked checkpoint nominate one eligible candidate using inner evidence alone or log an abstention. Map it to the original variables. Canonicalize the order of commutative arguments and simplify with the domain conditions preserved. Record the canonicalizer, constant abstraction, operator encoding and tree edit costs. Report full functions and identifiable corrections against comparable libraries separately. Keep the candidate’s own baseline as an additional reference. A mere renaming, reordered sum, change of units or redundant zero term must earn no novelty.

**Proposed distance.** For each comparable history entry, compute constant-abstracted tree edit distance using unit insertion, deletion and replacement costs. Normalize each pair by the sum of its node counts before taking a separate minimum. Report both raw and normalized minima, both nearest sources, the tree sizes and any unresolved identities. Retain the original distances for audit. Give zero novelty credit to a proved equivalent rewrite on the same domain.

Keep the proof verdict separate. For example, *x* + 2 and *x* + 3 have zero structural distance after constant abstraction but differ as functions. Check equivalence against the whole eligible archive or use a documented filter that cannot discard an equivalent expression. Even a distant tree can encode the same function. Record the number screened, proved equivalent, ruled out, timed out and unexamined. If any potentially equivalent entry remains unchecked or unresolved, mark novelty unresolved even when both minima are positive. Missing comparable history yields `unavailable`. No distance proves priority or mechanism.

**Proposed figure.** Use separate panels for elapsed seconds and objective evaluations against normalized nearest-library distance, marking proven matches at zero credit. Retain raw distances in the accompanying table. Facet by cumulative extra independent groups acquired and show requested groups, measured rows and resource use. At each prescheduled checkpoint display coverage, predictive change against each control and uncertainty across families or blocks. Mark an empty checkpoint explicitly. Show the numerator and scheduled count of qualifying submissions. Charge cumulative expenditure from the start of the procedure, including exploration and acquisition decisions. Keep failures and quarantined candidates in the cost ledger. Never select the most unusual tree after inspecting test losses.

Compare methods on the same acquisition schedule for the primary cost comparison. Keep adaptive acquisition in its own analysis with a fixed data cap and stopping rule. Count every newly revealed group once. Distinguish repeat readings, data available to search and data acquired only to test a frozen prediction. Never spend the final holdout as training data. Report the first scheduled increment to clear the frozen evidence threshold, along with the last failed increment. If none qualifies, report the largest tested increment and the failure to qualify. Without an acquisition study the data requirement is unknown. An observed crossing cannot establish a universal minimum. Freeze all checkpoint submissions before a single outer evaluation. Treat the curve as descriptive unless a simultaneous inference rule was registered.

## Select without opening the test set

1. **Audit the whole candidate set.** Retain a ledger of exported expressions with their costs and rejection reasons. If only one export survives a solver's own selection, limit inferences to that export. Do not claim that the entire search failed a constraint.
2. **Check eligibility for selection after exploration.** Retain quarantined candidates in the search record. Require a valid domain on all designated probes, finite predictions, the specified shape and boundary restrictions, and acceptable error on each inner OOD side. Apply units only in B. In C, restrict selection to checks possible from the anonymous inputs and shared validation rules. Keep privileged scientific restrictions with the evaluator. Any feedback from such restrictions to proposal or selection belongs in a separate prior arm. A missing required check leaves the candidate ineligible. If none qualify, abstain. A final test failure is recorded without reselection.
3. **Choose on the admissible frontier.** Minimize AST nodes and inner ID validation NMSE. Keep original indices and deterministic tie rules. Record the chosen point and the adjacent surviving point on each side. The proposed consensus uses normalized complexity and log loss, the endpoint chord distance, weighted distance to the ideal point, discrete turn angle and the first relative gain below 5% per extra node. The supplied weights are 0.40, 0.30, 0.20 and 0.10. Preserve each criterion's choice and report disagreement. A singleton, a straight frontier or a two-point trade-off does not establish a bend.
4. **Lock the guard.** The supplied 1.25-fold inner OOD error limit is a proposed relative ceiling. A relative rule alone can allow an entirely bad pool. Also freeze an absolute per-side limit or an error margin against a credible development baseline and a numerical floor for near-zero losses. Never halve a score in lieu of a required exclusion. Treat `loss_ood` in a selection interface as inner validation only.
5. **Record the final equation.** Use training rows only for refitting. Repeat the development checks on rows excluded from fitting. They remain selection evidence. If a separate policy consumes those validation rows for refitting, it needs another reserved check. Freeze the chosen formula, its neighbours and all refitted deletions before scoring outer tests. Use identical training rows for each full and reduced comparison. Test-response perturbations must leave every pre-test choice unchanged.

## Assess mechanism separately

**Function-level evidence.** Report exact symbolic recovery (SA, recorded as `SA_exact`) on known generators, constant-abstracted tree edit distance (TED), AST nodes and the supported domain. Use a bounded parser and an exact rational or checked SymPy argument where available. Preserve original domain conditions before cancellation. Keep `confirmed`, `different` and `unknown` distinct. Numeric agreement cannot upgrade an indeterminate identity. For measured data without a known law, leave SA unavailable.

**Dimension-level evidence.** In B, addends must agree with each other and the target. Track coefficient units separately from free inputs. Require dimensionless arguments to transcendental functions and dimensionless exponents. Record assumptions for fitted constants. Unavailable dimensions remain unresolved. In C, record `dim_audit = skipped` with no bonus or penalty.

**Term-level evidence.** Combine like terms while preserving meaningful product and composite structure. Record coefficients, structural constants, nesting depth and any parameter shared across terms. Freeze the decomposition before ablation. Different algebraic expansions can change the apparent roles. For each additive term compare the full model with the deletion under frozen coefficients and under independent training-only refits of both models. Preserve exponent structure, parameter bounds, starts, convergence status and fit costs. A refit that optimized no parameters cannot establish replaceability.

Use ΔNMSE = reduced − full on the same ID and OOD rows. Report divergence changes too. Persistent harm on both splits suggests a core term. Selective OOD harm suggests a stabilizer. Harm that vanishes after refitting suggests a proxy. Improved OOD performance after deletion suggests overfitting. Treat ambiguous effects, unstable fits or missing dimensions as unresolved where relevant. Freeze effect margins before classification. These patterns describe predictive dependence. A mechanistic claim needs a distinguishing prediction tested with independent data or intervention.

**Finite probes have limits.** On [0, 1], *f(x)* = 2 − (32 × *x* − 1)²/1024 passes a positive non-increasing check at *x* = *j*/16 for *j* = 0,…,16. Yet *f*(0) = 2047/1024 and *f*(1/32) = 2. Sampled compatibility alone cannot certify a full interval. A full-domain claim requires a separate analytic or interval argument.

## Aggregate on the correct unit

Use at least five paired seeds per planned cell. Pair by task, variant, split, information arm, noise, seed and budget. For the information experiment vary only the named treatment. Reject mismatched keys and retain the scheduled denominator. A missing record, an executed failure, a numeric error of zero and an indeterminate identity are four different events.

Report medians and interquartile ranges over seeds within each task before aggregating across tasks. For binary SA, report confirmed recoveries over scheduled attempts and the number of unknown or missing verdicts. A majority of recovered seeds and the fraction recovered answer different questions. For example, three successes out of five produce a median of one but a recovery fraction of 0.60. For identity alone bound the rate by treating unresolved verdicts first as non-recoveries and then as recoveries. For joint recovery use the narrower bounds below. Do not convert timeouts into measured errors.

Keep related variants and repeated observations clustered by independent law family or experimental block. Report pointwise and all-points accuracy at relative errors 0.1 and 0.01 separately. At zero truth require an exact zero prediction. For each split NMSE divides squared error by squared deviations from that split's target mean. Report valid predictions and divergence denominators.

For complexity versus validation NMSE, compute the exact dominated union area under a common minimization reference. The proposed point is (40 AST nodes, 1 NMSE). Points outside contribute no area. Record exclusions. Use one error scale throughout. Log scaling for detecting the knee does not change the hypervolume scale. A radar polygon is unrelated to this quantity.

For each declared contrast, resample paired independent families or blocks together and report the estimate and a 95% percentile interval. Treat a seed-only interval as within-task variability. Use paired signed ranks on the same independent family or block summaries when their assumptions are justified. Report signed rank-biserial effect, pair count, zero differences, tie handling, direction and Holm adjustment for the full planned comparison family. With too few independent units or unjustified symmetry, leave that test unresolved. For complete pairs report scheduled coverage in parallel. Give sensitivity bounds for bounded outcomes and state explicitly when no finite bound exists.

## Confirmatory comparisons

**First study of known-law recovery.** For each scheduled Tier C attempt, require exact identity on the reference domain, the declared scientific restrictions, finite predictions and the locked ID, lower OOD and upper OOD error limits. Set a joint indicator to one only when all required checks pass on the same frozen submission. Report the number rejected at each step and the intersections. The units check applies only to the separate B analysis. No private restriction may guide a blind search.

A solver returning *a*(*b* + *b*) for 2*ab* has recovered the same function. The coefficient in 1.9997*ab* is close but different. Keep structural recovery and coefficient error separate from exact identity. Test any claimed structural gain by comparing structural recovery rates against the fixed method at matched noise and budget. Register parameter matching, numerical precision and allowed canonicalization before fitting. Never snap a coefficient to the hidden answer. The proposed primary comparison uses σ = 0. The alternative requires the prespecified advantage in joint recovery rate at each of the four noise levels. It does not require every single trial to succeed. Publish all four strata separately in either case.

**Proposed recovery estimate.** Pair the full router with the development-selected fixed method at the same total budget. Within each law family *f* and noise level, let *p* be the number of joint successes divided by the number of scheduled attempts for that policy. Balance the variant and seed schedules in advance. For *F* independent families report

$$
\Delta_{\mathrm{recovery}} = \frac{1}{F}\sum_{f=1}^{F}(p_{f,\mathrm{router}}-p_{f,\mathrm{fixed}}).
$$

Multiply this difference by 100 to report percentage points. A failure, an abstention or a candidate still in quarantine at the deadline contributes no confirmed success. Preserve the reason. An unresolved identity can enter the upper bound only if every other requirement passed. Bound a paired contrast by combining the router's lower rate with the comparator's upper rate and vice versa. An incomplete ledger blocks admission. Report continuous losses with their observed denominators.

**Blind discovery.** Keep a separate comparison for each generator family or independent measured domain. Report the paired improvement in held-domain loss, comparator minus corrected model, against each control. Use a common loss and weights, including per-side results where supported. Show valid-delivery fractions over all scheduled attempts alongside conditional loss differences on paired deliveries. For a bounded delivery indicator, show best and worst cases for unresolved outcomes. An unbounded loss such as NMSE has no finite worst case. With unpaired failures, report that loss conditionally and withhold any claim about unconditional mean NMSE. A separately registered bounded outcome can support its own comparison. Report false releases on null cases and correct releases on identifiable planted cases with their own denominators.

A reproducible improvement over the baseline alone supports a predictive correction. Claim a search advantage only if the improvement also clears the prespecified margin against direct search. If a flexible baseline accounts for the improvement, withhold the specific mechanism claim. A comparison of a locked prediction against a measured block cannot determine symbolic identity.

### Graded admission for measured data

A measured candidate can enter the blind discovery board on predictive evidence. Keep one record for the frozen formula and its scope. Record the evidence level separately from the information arm, run status and eligibility checks. Only Tier C is eligible for the default board. Synthetic recovery remains in its own panel.

| Stage | Minimum evidence | What the board may report |
| --- | --- | --- |
| Exploration | A recorded formula and search history, with unresolved or failed checks visible | Retain the candidate outside the main board and include its cost and outcome in the scheduled ledger. |
| Predictive gain | The frozen formula passes the registered prediction checks on sealed independent measurements. Existing observations qualify when their collection, grouping and access history establish independence. | Report paired gains, uncertainty, coverage, comparators and the tested domain. Leave the explanation open. |
| Mechanism evidence | The predictive result stands and a separate independent test favours the proposed term over a named competing explanation under a frozen discrimination rule. | Identify the alternative, the contrasting predictions, the observed difference and its uncertainty. Limit the claim to the conditions tested. |

**Proposed quantitative criteria.** Require the registered coverage and error limits, improvement over the robust baseline by a material margin and non-inferiority to the flexible baseline and direct search. Apply the paired uncertainty rule to each contrast. Superiority to direct search is required for a claim about the search strategy. Freeze the limits and margins before opening the corresponding assessment data.

**Separate the two tests.** Assign distinct evidence IDs and verify disjoint independent groups, sampling dependencies and outcome access. Splitting repeat readings from the same specimen across tests does not establish independence. Freeze the full equation, coefficients, comparison policies and scoring rule before opening the predictive block. Freeze the distinguishing predictions, named alternative, tolerances and rejection rule before opening the second block. It may consist of previously sealed observations or new measurements. Reusing the first outcome, changing the loss on those rows or adding solver seeds cannot supply the second test.

**Keep the result history.** Record the candidate version, evidence IDs, decision rule, assessed population and verdict for each test. Distinguish support, contradiction, inconclusive evidence, no test and invalid evidence. If a discriminating test contradicts the proposed term, retain the predictive result only within its original scope and show the failed explanation alongside it. If leakage invalidates that original result, withdraw the affected claim and any dependent promotion. Preserve the audit trail. A revised formula needs a new version and untouched evidence.

**Report the denominators.** For each prespecified method and task stratum, show predictive admissions and supported mechanisms separately over all scheduled attempts. Count each attempt at most once per endpoint. The rate of supported mechanisms over scheduled attempts measures the yield of the procedure. A mechanism result is a subset of predictive admissions.

For follow-up, count unique frozen versions eligible, selected, tested and supported. Give the number of independent blocks and disclose how follow-up was allocated. A test shared across several seeds contributes one evidence event. A selected subset cannot estimate the success rate of untested candidates. For each null control, show false releases, valid deliveries and unresolved outcomes over scheduled null attempts. A method that always abstains supplies no evidence that it can detect the planted effect.

## Before confirmation

For scale, a 24-equation design on one board with three tiers, four noise levels and five seeds schedules 1,440 attempts per method before folds or refits. Including the proposed C₀ arm gives 1,920. These counts exclude additional discovery arms, acquisition, control tasks and any extra confirmation families. Approve a total resource envelope only after measuring a complete pilot cell.

A **20–30-equation pilot** should span linear and nonlinear forms, interactions, equivalent rewrites, near singularities and invalid expressions. Include known correct and wrong controls, non-finite predictions, a correctly refused route, a forged budget and a one-count change in pointwise accuracy. Verify that the measurements detect the intended failures. Prove the material mathematical properties in Lean before empirical runs and use a separate reference calculation that could disagree. Keep pilot cases out of confirmation.

For recovery, lock the noise criterion, independent family manifest, fixed comparator and allocation, both numeric resource caps, ID and per-side margins, failure policy, minimum useful gain, precision or power rationale, multiplicity family and stopping boundary. A design requiring all four noise levels must define a joint decision across strata. Use pilot estimates only for design. Freeze these choices and their digests before opening fresh evidence. Never add seeds until a preferred result appears.

For discovery, also freeze the baseline alternatives, residual trigger, allowed programs, identifiability conditions, recurrence and release thresholds, outer domains, historical library, acquisition schedule and the evidence needed for each claim. Predeclare separate false-release limits for predictive and mechanism claims under their respective nulls. Freeze the applicable superiority or non-inferiority margin for each comparator. Register the required number of independent groups and the handling of missing outcomes. A new candidate chosen after outer scoring requires new independent evidence.

A recovery superiority claim requires the lower endpoint of the prespecified paired interval to exceed the minimum useful gain, with both OOD sides meeting their margins, adequate coverage and an independent replay. If the upper endpoint lies below the required gain, the data rule out that target at the stated precision. An interval crossing the target leaves the comparison open. Define how multiple primary contrasts are controlled before accessing final outcomes. A result can refute a claim, remain inconclusive or expose a measurement failure. Each outcome has a separate record. The engineering smoke suite, a formal proof of a limited property and a review of the design cannot establish general scientific validity.
