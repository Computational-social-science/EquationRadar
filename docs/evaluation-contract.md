# Proposed evaluation contract for EquationRadar R2

[Research plan](../PLAN.md) · [R1 decision rule](router-protocol.md) · [R1 evidence](route-results.md) · [Existing metrics](metrics.md) · [Known failure modes](failure_modes.md)

A researcher should be able to follow one equation from the scheduled trial to its prediction and see exactly which observations, constraints and resources shaped the choice. This document specifies how to test that claim. It records proposed controls and defaults for review. It is not a completed experiment or a preregistration.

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
| Inner ID and OOD validation | Check admissibility, compare complete frontiers, choose a knee and record sensitivity | Both final test splits |
| Frozen model and policy | Save formula, coefficient values, transformation, selected and neighbouring indices, diagnostic ablations, fallback rule and digests | Test labels until every competing arm is frozen |
| Outer ID and OOD tests | Score every frozen policy once, including failures. Evaluate predeclared diagnostic ablations | Results cannot feed back into selection, refitting, stopping or thresholds |

A task family stays together across development and confirmation. Algebraic rewrites are paired variants of the same underlying law. Within a task, split by independent specimen, run, location or unordered input pair as appropriate. Repeated readings share a group. Hold out full groups for interpolation. For high-side transfer, validate on larger coordinates than those used for fitting. Mirror the design for low-side transfer. Match fitting and evaluation weights to the stated independent unit, or disclose the discrepancy.

For a training interval [a, b] with width *w*, test interior points and disjoint exterior bands on both sides at distances from 0.2 × *w* to 0.5 × *w* beyond the boundary. Define closer, disjoint inner validation bands before sampling. For multiple inputs, specify which coordinates move and whether shifts are joint. Check physical support before scheduling. A forbidden side is out of scope and cannot silently count as passed. Keep known undefined target points in a separate singularity challenge. Count undefined predictions wherever the target is defined.

For synthetic equations, add zero-mean Gaussian noise to training responses only. Use σ ∈ {0, 0.001, 0.01, 0.1} times the clean training response standard deviation. Reuse paired noise draws across methods and information arms. Preserve clean evaluation targets. Report each noise and side separately. A constant target gives undefined NMSE with its reason.

For measured blocks, keep the original observations and their noise. Describe repeat measurements, physical support and uncertainty. Group repeats before splitting. With no reference law, leave symbolic recovery and reference TED unavailable. A distance between fitted expressions may describe stability only.

## Control information and memory

| Arm | What the solver receives | Interpretation |
| --- | --- | --- |
| A | Original names, units and a vetted domain description free of the answer | Context-rich reference in the appendix |
| B | Aliases and correct units with no narrative | Units analysis with dimensional checks |
| C | Anonymous numeric columns, no units or context, a hidden permutation and invertible affine changes of coordinates | Blind main comparison |
| C₀, proposed control | The original numeric columns under aliases, without units or text | Separates metadata removal from the added coordinate change |

Freeze the random permutation and nonzero scale and offset for each feature using training information only. Use the same map for methods in the same paired cell. Apply the same map to every split. Keep its inverse, task identifiers and source paths out of the solver payload. Retain the exact coefficients. If the solver sees *z* = *T*(*x*) and returns *g*, judge *g*(*T*(*x*)) against the original *f*(*x*) on its original domain. Undo any target transformation as well. Report the AST size in search coordinates, the cost of converting coordinates and TED in original coordinates separately.

The [existing masking helper](../bench_harness/anonymize.py) preserves order and values in its legacy C view. That view corresponds to the proposed C₀ check. An alias-only run cannot be promoted to the stronger R2 Tier C. Record which metadata each adapter actually consumed. Supplying units to an interface that ignores them cannot test a unit prior. A numeric-only engine can serve as a control for a text-sensitive system. Keep the same ground-truth equation across corresponding runs. Use a separate identity for every independent law family.

Report the paired contrast ΔSA = SA(A) − SA(C), with uncertainty over families. It captures sensitivity to context **and** representation. A paired A versus C₀ comparison holds numeric coordinates fixed. A C₀ versus C comparison isolates the coordinate intervention. Use matched rewrites, novel synthetic families, and small changes in constants as additional controls. Neither a difference nor its absence identifies memorization on its own.

## Account for compute and missing attempts

Schedule unique cells before starting. One JSONL record represents one attempt. The attempt key combines study, task family, equation, variant, split, tool and configuration, information arm, noise, seed and budget. Keep the original attempt and a linked reason for every retry.

| Record section | Minimum evidence |
| --- | --- |
| Identity and provenance | `run_id`, tool name, version and `commit_sha`, harness commit, platform, Python and Julia dependency hashes as applicable, model and prompt digests when used, input and split checksums |
| Dataset | Family, equation and variant IDs, `split`, `anon_tier`, `noise_sigma`, seed, scheduled `seeds`, transformation digest and manifest ID |
| Budget | Limits and actual `wall_clock_sec`, `n_evals`, `cpu_core_hours`, `gpu_vram_peak_gb`, GPU hours, input and output token counts and `llm_tokens_cost` with basis and units |
| Search | Allowed operators, optimizer, initialization, iteration limit, precision, hardware, workers, search and refit cost, final candidate and retained frontier digests |
| Outcome | Execution status, failure category, coverage, symbolic verdict, TED, AST count, split-specific NMSE and accuracies, divergence counts, dimensional status, selection and audit references |

Stop at the first binding time or evaluation cap. Define an evaluation in the registered runner contract. Count every full objective call used for candidate scoring or constant fitting, including unsuccessful calls. Log partial evaluations, gradients and cache hits separately. If an engine cannot report comparable work, withhold the parity label. An unused resource may be recorded as zero with evidence. An unobserved resource remains unknown. Do not convert tokens to money without a stated cost basis. Inference must use verified self-hosted weights.

For search-only comparisons restrict operators to `+, -, *, /, pow, exp, log, sin, cos`. Pin real-domain semantics, allowed exponents, optimization steps and stopping rules. Custom operators require an explicit prior arm. Equal time and evaluation ceilings do not establish equal realized work or energy use. CPU and GPU hours and peak memory are insufficient to measure energy. Compare prespecified matched checkpoints and expose actual utilization.

Every scheduled cell needs a record or a documented absence. Distinguish timeout, out of memory, rate limit, unavailable runtime, unsupported input, invalid syntax, undefined arithmetic, divergence, failed optimizer, withheld choice and incomplete evidence. Keep failure taxonomy separate from the numeric outcomes. Missing tier, seeds, budget, hashes, duplicate or mismatched keys, or a missing scheduled record make the affected comparison `unverified`. CI checks schema, key completeness, hashes and consistency. Heavy fitting belongs to offline or self-hosted runs.

## Select without opening the test set

1. **Audit the whole candidate set.** Retain a ledger of exported expressions with their costs and rejection reasons. If only one export survives a solver's own selection, limit inferences to that export. Do not claim that the entire search failed a constraint.
2. **Apply hard eligibility checks first.** Require a valid domain on all designated probes, finite predictions, the specified shape and boundary restrictions, and acceptable error on each inner OOD side. Apply units only in B. In C, restrict selection to checks possible from the anonymous inputs and shared validation rules. Keep privileged scientific restrictions with the evaluator. Any feedback from such restrictions to proposal or selection belongs in a separate prior arm. A missing required check leaves the candidate ineligible. If none qualify, abstain. A final test failure is recorded without reselection.
3. **Choose on the admissible frontier.** Minimize AST nodes and inner ID validation NMSE. Keep original indices and deterministic tie rules. Record the chosen point and the adjacent surviving point on each side. The proposed consensus uses normalized complexity and log loss, the endpoint chord distance, weighted distance to the ideal point, discrete turn angle and the first relative gain below 5% per extra node. The supplied weights are 0.40, 0.30, 0.20 and 0.10. Preserve each criterion's choice and report disagreement. A singleton, a straight frontier or a two-point trade-off does not establish a bend.
4. **Lock the guard.** The supplied 1.25-fold inner OOD error limit is a proposed relative ceiling. A relative rule alone can allow an entirely bad pool. Also freeze an absolute per-side limit or an error margin against a credible development baseline and a numerical floor for near-zero losses. Never halve a score in lieu of a required exclusion. Treat `loss_ood` in a selection interface as inner validation only.
5. **Record the final equation.** Use training rows only for refitting. Repeat the development checks on rows excluded from fitting. They remain selection evidence. If a separate policy consumes those validation rows for refitting, it needs another reserved check. Freeze the chosen formula, its neighbours and all refitted deletions before scoring outer tests. Use identical training rows for each full and reduced comparison. Test-response perturbations must leave every pre-test choice unchanged.

## Assess mechanism separately

**Function-level evidence.** Report exact symbolic recovery (SA) on known generators, constant-abstracted tree edit distance (TED), AST nodes and the supported domain. Use a bounded parser and an exact rational or checked SymPy argument where available. Preserve original domain conditions before cancellation. Keep `confirmed`, `different` and `unknown` distinct. Numeric agreement cannot upgrade an indeterminate identity. For measured data without a known law, leave SA unavailable.

**Dimension-level evidence.** In B, addends must agree with each other and the target. Track coefficient units separately from free inputs. Require dimensionless arguments to transcendental functions and dimensionless exponents. Record assumptions for fitted constants. Unavailable dimensions remain unresolved. In C, record `dim_audit = skipped` with no bonus or penalty.

**Term-level evidence.** Combine like terms while preserving meaningful product and composite structure. Record coefficients, structural constants, nesting depth and any parameter shared across terms. Freeze the decomposition before ablation. Different algebraic expansions can change the apparent roles. For each additive term compare the full model with the deletion under frozen coefficients and under independent training-only refits of both models. Preserve exponent structure, parameter bounds, starts, convergence status and fit costs. A refit that optimized no parameters cannot establish replaceability.

Use ΔNMSE = reduced − full on the same ID and OOD rows. Report divergence changes too. Persistent harm on both splits suggests a core term. Selective OOD harm suggests a stabilizer. Harm that vanishes after refitting suggests a proxy. Improved OOD performance after deletion suggests overfitting. Treat ambiguous effects, unstable fits or missing dimensions as unresolved where relevant. Freeze effect margins before classification. These patterns describe predictive dependence. A mechanistic claim needs a distinguishing prediction tested with independent data or intervention.

**Finite probes have limits.** On [0, 1], *f(x)* = 2 − (32 × *x* − 1)²/1024 passes a positive non-increasing check at *x* = *j*/16 for *j* = 0,…,16. Yet *f*(0) = 2047/1024 and *f*(1/32) = 2. Sampled compatibility alone cannot certify a full interval. A full-domain claim requires a separate analytic or interval argument.

## Aggregate on the correct unit

Use at least five paired seeds per planned cell. Pair by task, variant, split, information arm, noise, seed and budget. For the information experiment vary only the named treatment. Reject mismatched keys and retain the scheduled denominator. A missing record, an executed failure, a numeric error of zero and an indeterminate identity are four different events.

Report medians and interquartile ranges over seeds within each task before aggregating across tasks. For binary SA, report confirmed recoveries over scheduled attempts and the number of unknown or missing verdicts. A majority of recovered seeds and the fraction recovered answer different questions. For example, three successes out of five produce a median of one but a recovery fraction of 0.60. Bound the effect of unresolved identities by counting all of them first as non-recoveries and then as recoveries. Do not convert timeouts into measured errors.

Keep related variants and repeated observations clustered by independent law family or experimental block. Report pointwise and all-points accuracy at relative errors 0.1 and 0.01 separately. At zero truth require an exact zero prediction. For each split NMSE divides squared error by squared deviations from that split's target mean. Report valid predictions and divergence denominators.

For complexity versus validation NMSE, compute the exact dominated union area under a common minimization reference. The proposed point is (40 AST nodes, 1 NMSE). Points outside contribute no area. Record exclusions. Use one error scale throughout. Log scaling for detecting the knee does not change the hypervolume scale. A radar polygon is unrelated to this quantity.

For each declared contrast, resample paired independent families or blocks together and report the estimate and a 95% percentile interval. Treat a seed-only interval as within-task variability. Use paired signed ranks on independent task summaries when their assumptions are justified. Report signed rank-biserial effect, pair count, zero differences, tie handling, direction and Holm adjustment for the full planned comparison family. With too few independent units or unjustified symmetry, leave that test unresolved. Pairwise complete scores require a parallel report of scheduled coverage and a sensitivity bound for missing outcomes.

## Before confirmation

For scale, a 24-equation design with three tiers, four noise levels and five seeds schedules 1,440 attempts per method before folds or refits. Including the proposed C₀ arm gives 1,920. These are design counts. Approve a total resource envelope only after measuring a complete pilot cell.

A **20–30-equation pilot** should span linear and nonlinear forms, interactions, equivalent rewrites, near singularities and invalid expressions. Include known correct and wrong controls, non-finite predictions, a correctly refused route, a forged budget and a one-count change in pointwise accuracy. Verify that the measurements detect the intended failures. Prove the material mathematical properties in Lean before empirical runs and use a separate reference calculation that could disagree. Keep pilot cases out of confirmation.

The study still needs a locked primary claim, independent task or specimen manifest, fixed comparator and allocation, numeric resource caps, per-side accuracy margins, handling of abstentions, minimum detectable benefit, precision or power rationale, multiplicity family and stopping boundary. Use pilot estimates only for design. Freeze these choices and their digests before opening fresh evidence. Never add seeds until a preferred result appears.

**Proposed decision rule.** Within each independent family or experimental block, take the difference between the two policies' valid-delivery fractions, router minus fixed method. Give each family or block equal weight. For the known-law option a valid delivery requires confirmed identity as well as the specified prediction checks. For measured transfer, use the predeclared application checks alone. A failed execution or abstention contributes no valid delivery and keeps its own status. Missing provenance blocks admission. Report losses among delivered pairs with their coverage.

A superiority claim requires the lower endpoint of the prespecified paired interval to exceed the minimum useful gain, with both OOD sides meeting their margins, adequate coverage and an independent replay. If the upper endpoint lies below the required gain, the data rule out that target at the stated precision. An interval crossing the target leaves the comparison open. Define how multiple primary contrasts are controlled before accessing final outcomes. A result can refute a claim, remain inconclusive or expose a measurement failure. Each outcome has a separate record. The engineering smoke suite, a formal proof of a limited property and a review of the design cannot establish general scientific validity.
