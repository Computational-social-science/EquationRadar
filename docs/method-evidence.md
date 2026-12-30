# What counts as finding a law?

[Study plan](../PLAN.md#what-the-method-papers-change) · [Benchmark matrix](benchmark-matrix.md) · [Evaluation contract](evaluation-contract.md) · [Source checks](../outputs/.drafts/equationradar-dual-track-review-evidence.md#paper-and-code-versions)

**Finding the correct formula in a list, selecting it without seeing the answer and identifying a mechanism are different achievements.** The five studies below separate these questions. Their published scores cannot establish which system would win under a common blind protocol. The comparisons proposed here have no R2 outcomes yet.

| Study | What the method can use | What would distinguish its contribution |
| --- | --- | --- |
| PSE | An operator grammar, proposed subexpressions and parallel enumeration | More correct candidates, or more correct selections from the same budget? |
| ND² | Graph operators and a pretrained policy for extending formulas | Does the policy help when graph information and grammar stay fixed? |
| LLC | A decomposition of interactions, neural fits and a symbolic parser | Does the decomposition help with the parser held fixed? |
| Bayesian machine scientist | A prior on expressions and approximate posterior sampling | Does the prior improve choices on families outside its source corpus? |
| AI-Descartes | Measurements, explicit assumptions and automated reasoning | Does theory rule out a tempting error on an independent test? |

Use two independent labels. The **object** can be a `scalar_law`, `network_ode` or `network_map`. The **method** can use `parallel_enumeration`, `neural_guidance`, `signal_decomposition`, `bayesian_posterior` or `axiom_constrained` reasoning. A scalar law can have several method labels. Record evidence, declared priors, domain and release separately.

## Parallel enumeration and blind selection

**Ruan et al.** [Discovering physical laws with parallel symbolic enumeration](https://doi.org/10.1038/s43588-025-00904-8). *Nature Computational Science* **6**(1), 53–66 (2026). Published online 21 November 2025.

The PSRN module reuses subexpressions and removes repeated intermediate expressions before the final layer. PSE wraps this module in an iterative search. A generator supplies tokens, PSRN screens combinations and selected structures can undergo coefficient fitting. Results feed back to the generator. The authors compare random, tree-search and genetic generators. Changing the generator changes the method being tested (pp. 61, 64–65, Fig. 6 and [Supplementary Algorithm 2](https://pmc-oa-opendata.s3.amazonaws.com/PMC12855010.1/43588_2025_904_MOESM1_ESM.pdf#page=22)).

**The success criterion changes within the paper.** The benchmark comparison on p. 57 credits a reference that appears anywhere on the Pareto front. The noisy dynamics comparison on p. 58 allows a constant bias in the recovered structure. The pipe study takes a representative solution by reward. Supplementary Table 21 enables constant handling for some sets and disables it for others. A single recovery percentage cannot describe all three tasks.

### A discrepancy in the high-dimensional results

The authors report 20 problems with 12 active variables and 38 distractors. Each has 500 observations. [Supplementary Tables 22–23](https://pmc-oa-opendata.s3.amazonaws.com/PMC12855010.1/43588_2025_904_MOESM1_ESM.pdf#page=27) give a ten-minute limit and 20 runs per problem. The 70 PSRN input slots described on the following page are internal inputs. They do not change the number of observed variables.

| Evidence | Numerator over 400 | Rate |
| --- | ---: | ---: |
| Main text, pp. 58–59, and Table 23 summary, supplementary p. 27 | 160 | 40.00% |
| Implied by the 20 displayed PSE rows under the stated equal denominator | 221 | 55.25% |
| Difference | 61 | 15.25 percentage points |

The printed rates sum to 1,105 percentage points. Each five points represents one run, so the rows imply 1,105 ÷ 5 = 221 successes. Weighting equally by row or pooling equal denominators gives the same result. The two comparator columns show zeros throughout. The [source audit](../outputs/.drafts/equationradar-dual-track-review-evidence.md#recount-of-supplementary-table-23) could not verify the individual outcomes. **Withhold this comparison from ranking.** The discrepancy concerns this result. It does not adjudicate the other experiments.

**A blind comparison needs a different stopping rule.** The [50-variable script](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/50dim_experiment/run_manyinput_PSRN.py#L112-L175) passes the reference to `probe` and sets an MSE threshold. [Either event can stop search](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/regressor.py#L1307-L1324). The [saved success field](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/50dim_experiment/run_manyinput_PSRN.py#L208-L229) records a flag. It cannot establish which test passed. These code observations do not explain the discrepancy.

**Proposed controls.**

1. Keep answers outside the process. Disable reference probes and task-specific stopping. Replace the hidden evaluator answer while keeping inputs and random state fixed. The proposal sequence, workload, stopping event and submission must stay unchanged.
2. Count the [expressions screened on sampled rows](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/regressor.py#L980-L1021) before [top-k selection](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/regressor.py#L1438-L1469). Record full evaluations, candidate–row pairs, mask creation, reused subtrees, refitting and peak memory. A batch of 1,000 expressions on 100 rows processes 100,000 candidate–row pairs even when only ten survive. One GPU call does not define one evaluation.
3. Hold input tokens, slots, depth, operator direction, precision and mask fixed to isolate enumeration. Compare the full generator separately. Switching to the reduced operator set can remove operand orders. A memory failure stays visible under the original configuration.
4. Rescore the exact saved expression after [constant pruning](https://github.com/intell-sci-comput/PSE/blob/e1192ccdc11056cc8704be935edabad6f4df95cb/model/regressor.py#L1515-L1591). Preserve the earlier domain and coefficients. Log both the submitted equation and all eligible exports before revealing scores. Test near poles and at coefficients close to the pruning threshold.

**Finding versus choosing.** On the same attempts let $H$ mean that a verified correct candidate occurs in the frozen export and $S$ mean that the chosen member is verified correct by the same judge. Include the chosen final version in the export. Then $S$ implies $H$. With the same scheduled attempts in both denominators, $P(H)-P(S)$ is the fraction of attempts with a verified hit but no verified selection. When $P(H)>0$, the conditional rate $P(S\mid H)=P(S)/P(H)$ measures how often selection retains a hit. A timed-out check remains unresolved. If the hit rate grows but the submission rate stays flat, test selection before scaling up enumeration. Compare matched export limits and report unresolved checks. An unobserved internal search history cannot be reconstructed from one answer.

## When different network mechanisms predict the same data

**Yu, Ding and Li.** [Discovering network dynamics with neural symbolic regression](https://doi.org/10.1038/s43588-025-00893-8). *Nature Computational Science* **6**(2), 156–168 (2026). Published online 23 October 2025.

ND² moves between node and edge quantities. It can project a node value onto the source or destination of an edge, combine edge quantities, then aggregate them back to a node. A pretrained NDformer guides Monte Carlo tree search (Fig. 1 and pp. 158, 164–166). This allows a nonlinear function **after** aggregation. A pairwise sum of transformed neighbours can imply a different law from a transform of the sum.

**A sign convention can reverse the interaction.** In the [published Kuramoto example](../outputs/.drafts/equationradar-dual-track-review-evidence.md#which-neighbour-contributes-to-a-node), the incoming sum in the code gives the recorded derivative of −0.420900 at the first node and time. The scalar expansion in the README gives −2.095700 on that same input. This is a check of one observation. Before scoring a graph equation, specify edge direction, aggregation and the sign of the coupling. Test a single directed edge and a reciprocal pair with unequal phases. The first test exposes the recipient and the second exposes the sign.

The authors report recovery on ten synthetic systems. Their empirical examples answer different questions. Figure 5 shows seven regions at four spatial scales and describes a temporal holdout. The fitted regional equations differ. The reported common scaling of a derived correlation statistic does not establish that a fixed equation trained in one region predicts another (p. 162, Fig. 5b–e). Keep continuous derivatives and discrete next-step maps separate. A separate [caption discrepancy in Fig. 3](../outputs/.drafts/equationradar-dual-track-review-evidence.md#paper-and-code-versions) remains unresolved.

**An apparent simplicity can hide many fitted quantities.** Equations 16–17 allow a coefficient at each node and edge. The [reward solver](https://github.com/tsinghua-fib-lab/ND2/blob/9ad9a7be2a66495a2d95105687c47e8d91e49602/ND2/search/reward_solver.py#L62-L121) expands vector parameters. With $V$ nodes, $E$ edges and untied vectors, $s$ scalar, $v$ node and $e$ edge coefficients require $s+vV+eE$ scalar values. Report both tree size and fitted scalar count. State what supplies a parameter for a new node on a new graph. Refitting those values measures adaptation.

**Hu, Cui and Yang.** [Learning interpretable network dynamics via universal neural symbolic regression](https://doi.org/10.1038/s41467-025-61575-7). *Nature Communications* **16**, 6226 (2025). [Code Ocean v2](https://codeocean.com/capsule/9890200/tree/v2).

LLC starts with a physical assumption about how to decompose the signal. In the homogeneous pairwise case, one function describes self dynamics and another describes the contribution from each neighbour. Neural networks fit their combined derivative. A pretrained symbolic model then seeks expressions for the learned components (Fig. 1, Methods, equations 3–5). Good agreement with a learned component and agreement with the original dynamics are separate checks.

The study reports comparisons on six homogeneous systems and additional systems. Its [supplement](https://pmc-oa-opendata.s3.amazonaws.com/PMC12228748.1/41467_2025_61575_MOESM1_ESM.pdf) describes a random 80/20 timestamp split for neural validation (§II), time horizons for prediction (Table 3), a partial comparison that holds the search family fixed (Table 6) and transfer across topologies (§VIII.A). Sampling diverse states by clustering cannot create independent trajectories. Term recall can equal one even if the prediction adds a false term. Score support precision, coefficients and trajectories too.

### Two discriminating tests

The following are analytic controls proposed for EquationRadar. Neither is a reported experimental finding.

**1. Change the degree.** Suppose the graph is unweighted, every node has $d>0$ incoming neighbours, and a shared law has the form

$$
\dot x_i=W(x_i)+\sum_j A_{ij} Q(x_i,x_j).
$$

For any admissible function $c$, replace $W$ by $W+c$ and $Q$ by $Q-c(x_i)/d$. The derivative changes by $c(x_i)-d c(x_i)/d=0$. With more data on this graph, even noiseless trajectories leave the allocation between terms unidentified.

Freeze both candidates. At a node of degree $d'$ the new difference is $(1-d'/d)c(x_i)$. Training at degree two and testing at degree four gives $-c(x_i)$. Choose states with nonzero $c$. Keep weights, normalization and parameter sharing fixed. A mean aggregator or free per-node correction needs a different test. Where both explanations remain admissible, report recovery of their common prediction and leave the mechanism unresolved.

**2. Change two neighbours independently.** Hold the focal state and all other inputs fixed. Evaluate the instantaneous derivative $F$ at four choices of two neighbour states. The contrast

$$
F(1,1)-F(1,0)-F(0,1)+F(0,0)
$$

is zero for a sum of independent pair contributions. It equals $2$ for $F(u,v)=(u+v)^2$. Use valid interior levels when zero and one are outside the domain. This check concerns the local derivative. Later trajectory values may couple neighbours even under an additive law.

First verify that each permitted grammar can express the reference. Compare matched pairwise models, then separately allow nonlinear aggregation or a supplied three-node adjacency tensor. [LLC’s higher-order extension](https://pmc-oa-opendata.s3.amazonaws.com/PMC12228748.1/41467_2025_61575_MOESM1_ESM.pdf#page=16) uses such a tensor (§VII). Giving it to one method changes the information supplied.

### What to hold out

| Question | Training and control | Evidence after fitting |
| --- | --- | --- |
| Did neural guidance help? | ND² with and without NDformer, same grammar, search and budget | Selected-law recovery and cost at matched checkpoints |
| Did decomposition help? | LLC and a less restricted surrogate with the same symbolic parser | Error of the surrogate, of its symbolic approximation and of the complete system |
| Does a law transfer? | Same observed topology, derivative estimator, masks and initial-condition policy | New trajectory, later time block and new graph reported separately. Include a degree shift and a node relabelling control. |

Split before estimating derivatives, constructing time windows, scaling inputs or selecting representative states. Discard derivative pairs that straddle a boundary. The [ND² regional example](https://github.com/tsinghua-fib-lab/ND2/blob/9ad9a7be2a66495a2d95105687c47e8d91e49602/scripts/search_epidemic.py#L27-L84) requires one aggregation and scales inputs and targets by maxima over the supplied arrays. Fit all scales on training data only. A script that receives a complete series cannot by itself certify a temporal holdout. This observation does not establish how the authors produced their separate holdout analysis.

Use independent graph draws for topology transfer and independently initialized trajectories for within-graph replication. Cluster repeated windows, nodes and trajectories by their parent graph when estimating graph transfer. Report derivative error, fixed-horizon rollout error, instability and cost. An exact derivative from a simulator is a separate diagnostic. Neither arm may consult an outer trajectory to select a formula.

## Two ways to use prior knowledge

### Probability over expressions

**Guimerà et al.** [A Bayesian machine scientist to aid in the solution of challenging scientific problems](https://doi.org/10.1126/sciadv.aav6971). *Science Advances* **6**(5), eaav6971 (2020).

The Bayesian machine scientist integrates over parameters in its definition of expression probability. It approximates description length by $\mathrm{BIC}(f)/2-\log p(f)$ and samples expressions with Markov chain Monte Carlo. The prior matches moments of operator counts in 4,080 Wikipedia expressions (equations 1–3 and Fig. 2). The approximation relies on a concentrated likelihood and a locally smooth parameter prior. Check its sensitivity on small samples and weakly identified constants.

In Fig. 3 the authors draw 400 observations from one synthetic law. The same-domain test grid checks interpolation. In [Fig. 5c,d](https://pmc-oa-opendata.s3.amazonaws.com/PMC6994216.1/aav6971-F5.jpg), they predict held portions of the Nikuradse data. The posterior sample size measures computation. It supplies no extra independent pipe experiments. The approximate predictive mixture in equation 4 uses fitted point parameters for each expression.

| Quantity | Question it answers | What it leaves open |
| --- | --- | --- |
| Spread among retained formulas | How much do the candidates disagree here? | Missing alternatives and the probability of any formula |
| Posterior mass by equivalence class | Which structures does the model favour given its prior and likelihood? | Omitted hypotheses, approximation error and noise omitted from plug-in predictions |
| Calibrated response interval | How often does a frozen rule cover a new response group under the sampling assumptions? | Identity of the generating equation and coverage outside support |

**Proposed test.** Fix a finite pool based only on development rules. Compare equal weighting, BIC weighting and BIC plus the learned prior on the same per-task pool. Collapse only proved duplicates under the stated domain. Reserve a missing-class outcome, sum weights by class and use a prespecified proper score such as the multiclass Brier score. Record unresolved identities separately. Assess recovery and abstention at matched delivery rates. This isolates weighting. Test the effect of the prior on search in a second arm with independent chains, mixing diagnostics and a common total cost.

### A common dataset with different prediction tasks

The two pipe studies expose a problem that benchmark names cannot resolve. The [PSE paper](https://doi.org/10.1038/s43588-025-00904-8) (p. 58, Fig. 5h–j and [Supplementary Table 21](https://pmc-oa-opendata.s3.amazonaws.com/PMC12855010.1/43588_2025_904_MOESM1_ESM.pdf#page=26)) collapses 362 measurements into a one-input relation. Its horizontal coordinate contains $\sqrt{\lambda}$, where $\lambda$ is the measured friction factor. The [Bayesian study](https://doi.org/10.1126/sciadv.aav6971) (Fig. 5) predicts the friction factor from Reynolds number and inverse relative roughness.

A collapsed relation can be scientifically revealing. The transformed input therefore requires the very value the raw prediction task asks a method to estimate. Passing the observed friction factor into the test coordinate would answer a different question.

**Proposed test.** Give both systems the same raw covariates. For a transformed candidate, substitute the transformations back into the law and solve the resulting implicit equation on a prespecified physical interval. Freeze the branch rule, solver tolerance and cost limit. Report no root, multiple unresolved roots and solver failure separately. Never select the root closest to the hidden label. Hold out an entire roughness curve and a high-Reynolds-number band separately. Keep transformed residuals and errors in original units in distinct columns. This concerns comparison between papers. PSE’s own comparisons include methods working on the same transformed problem.

### What a proof establishes

**Cornelio et al.** [Combining data and theory for derivable scientific discovery with AI-Descartes](https://doi.org/10.1038/s41467-023-37236-y). *Nature Communications* **14**, 1777 (2023).

AI-Descartes separates empirical error from agreement with consequences of a background theory at observed points or across a specified domain. In the Kepler example a distance-only formula fits a restricted mass range. Changing masses exposes its missing dependence (equation 1, Table 1 and Fig. 4). A fitted expression, an expression with some admissible coefficients and an approximation permitted on a bounded domain are three distinct proof obligations.

**A useful conflict.** In the first adsorption dataset, Table 3 gives the lower relative data error to $f_1$ (0.0631) and a proof timeout. For $f_2$ the error is 0.1799 and the theory check succeeds. The [supplementary formulation](https://pmc-oa-opendata.s3.amazonaws.com/PMC10097814.1/41467_2023_37236_MOESM1_ESM.pdf#page=17) replaces the decimal coefficients in $p/(0.00927p+0.0759)$ with existentially quantified constants. That result supports the form for some coefficients. The submitted decimals require a separate check. The timeout for $f_1$ leaves its status open.

**Proposed test.** Hold proposals and total resources fixed. Compare data only, the correct background theory and a satisfiable but misleading theory. Verify consistency first, remove direct statements of the target and log information access. A proof under a misleading theory can be logically valid while its prediction fails. Challenge the chosen expression on independent inputs where the theories disagree. Distinguish proved, refuted by a witness, timed out and unsupported. Charge reasoning time to the method. Expose the theory only in a declared prior arm.

**A control we propose for the two-body case.** For positive masses $M,m$ and a fixed relative semimajor axis $a$, compare $P^2=4\pi^2 a^3/[G(M+m)]$ with a deliberately wrong version that replaces $M+m$ by $M+m/2$. Keep $G$ and both coefficients fixed. The period ratio approaches one as $m/M$ approaches zero. At equal masses the wrong period is too long by $\sqrt{4/3}-1$, about 15.47%. Reserve that mass regime in advance. This contrast can distinguish the two proposed formulas. Agreement with one still leaves other explanations open.

## Two boundaries worth keeping

- **Representation.** Odrzywołek’s [December 2026 preprint, v3](https://arxiv.org/abs/2603.21852v3) constructs calculator functions by repeated use of $\mathrm{EML}(z,w)=\exp(z)-\operatorname{Log}(w)$ and the constant one. For example, $\mathrm{EML}(x,1)=\exp(x)$. Different functions require different trees. Some constructions use complex intermediates and a branch convention ([pp. 3–4](https://arxiv.org/pdf/2603.21852v3#page=3)). No matching journal edition was verified. The testable question is whether a smaller operator vocabulary saves search under equal expanded cost, depth and domain requirements. Each EML node still performs several operations.
- **Choice of state.** Floryan and Graham, [Data-driven discovery of intrinsic dynamics](https://doi.org/10.1038/s42256-022-00575-4), *Nature Machine Intelligence* **4**, 1113–1120 (2022), learn local coordinates and dynamics. A [chart-based predictor](https://github.com/dfloryan/neural-manifold-dynamics/tree/22e0455eb611117f00d74b42713fdf9052940496) can serve as a forecast control. To compare laws in observed coordinates, specify the observation map, coordinate changes and domain before judging identity.

## Decision for the first study

Begin with the checks that could reverse an apparent win. Reconstruct each denominator, prevent answer-dependent stopping, distinguish search hits from blind selections and verify that every test feature exists at prediction time. Then test whether rival mechanisms can disagree on the chosen design. A design that cannot separate them can support a predictive finding while leaving the mechanism open. These controls preserve the [clean Tier C primary comparison](evaluation-contract.md#recovery-under-training-noise).
