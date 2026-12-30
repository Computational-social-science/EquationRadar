# What does a word-frequency law leave unidentified?

**EquationRadar · Z1-H · Human speech only · 30 December 2026**

[Study plan](../PLAN.md) · [Evaluation contract](evaluation-contract.md) · [Method evidence](method-evidence.md)

## Decision

Can a measurement system recognise that several exact fits may contain the same information? Use one family of word laws as a falsification case for the evaluator. Keep a separate test for whether real texts have residual order beyond counts and first appearances. No law or solver is being selected.

The evidence from this case can exclude an inference rule. It cannot certify a general scale. A general scale must predict performance before a new solver run on untouched law families. An evaluator with access to labels may diagnose non-identifiability. It may not pass those labels or diagnostics derived from them to a solver.

## Observations and hypotheses

A document is one recording in the Santa Barbara Corpus of Spoken American English, represented by its case-sensitive transcript word forms in file order. For type $i$, record its multiplicity $c_i$ and first position $f_i$. Let $V(t)$ be the count of distinct types through position $t$. Preserve document boundaries and document order. Three views successively reveal more.

1. The sorted multiplicities determine the complete integer survival counts $S(k)$ and the multiplicity histogram $H(k)$. Treat ties as intervals. Never count the three views as independent successes.
2. Labelled multiplicities plus labelled first positions determine every prefix vocabulary size, including its steps. They also preserve which types have appeared. They can leave many distinct continuations.
3. Order-sensitive measurements may differ within a set of continuations consistent with the first two views. Count equal words at lag $h$ as pairs, without crossing document boundaries.

**Proposed falsifier.** Two sequences with identical labelled counts and first positions but different adjacent repeat counts refute unique determination of local repeats by those observations. This claim is deterministic. The existence of a possible change does not imply an observed change relative to a particular reference distribution.

**Directional prediction.** Within each of two prespecified recording sets, expect fewer identical adjacent words than under uniform ordering conditional on word counts and labelled first positions. A negative deviation in both with both upper interval endpoints below zero supports the directional prediction here. A positive lower endpoint contradicts it in that set. A boundary crossing is inconclusive. All comparisons concern this transcript edition and this conditioning scheme. A departure can reflect syntax, discourse, disfluency, punctuation loss or transcription. It cannot identify a unique generator. Evidence against an ordering assumption leaves a rank law logically intact.

## Finite reference distributions

**M0, counts only.** Uniformly permute all occurrences within each document. For $n>1$ the probability that any fixed two positions match is $\sum_i c_i(c_i-1)/[n(n-1)]$. The number of distinct sequences is $n!/\prod_i c_i!$.

**M1, counts and identity of every first appearance.** Put one copy of type $i$ at $f_i$ and release its remaining $r_i=c_i-1$ labelled copies immediately afterwards. At any free slot $t$, choose uniformly among all released, unused copies. Its pool size $B_t$ equals the total copies released before $t$ minus the number of earlier free slots. It is determined before making any choices. A realised document witnesses feasibility. No copy expires. Each path through the labelled copies has the same probability $\prod_{t\ \mathrm{free}}1/B_t$. Every unlabelled sequence corresponds to exactly $\prod_i r_i!$ such paths.

Consequently the number of compatible word orders is

$$
M_1=\frac{\prod_{t\ \mathrm{free}} B_t}{\prod_i(c_i-1)!}.
$$

Check by placing the copies of later-debuting types first and multiplying the binomial counts of remaining eligible slots. Report the sum of log-base-two counts divided by all words for M0 and M1 separately. These are combinatorial ambiguity under specified constraints. They do not estimate the information rate of natural language. The first-position map is stronger than a vocabulary curve alone.

**Exact moment calculation.** Maintain the expected number $S$ of ordered pairs of distinct remaining copies sharing a type. A new type adds $r_i(r_i-1)$. One uniform draw from a pool of size $B$ leaves the factor $(B-2)/B$ of its previous pair count in expectation. When $B=1$, the pair count is zero. These recurrences require no fitted parameters or estimated word probabilities.

For positions $t<u$, a debut at $u$ makes their match impossible. Otherwise multiply the following initial mass by the survival factors $(B_s-1)/B_s$ at free slots $t<s<u$, then divide by $B_u$. The initial mass immediately after $t$ is $r_i$ for a debut of type $i$ or $S/B_t$ for a free draw using the pre-draw moment. This gives an expectation over all admissible orders. The original text is never substituted for a random draw. Different possible histories affect individual pools, but their sizes are deterministic and the moment update is linear.

## Cases, controls and stopping rules

**Human speech only.** Use [Du Bois and colleagues, Santa Barbara Corpus of Spoken American English, Parts 1–4](https://www.linguistics.ucsb.edu/research/santa-barbara-corpus-spoken-american-english), 2000–05. The [CHAT archive](https://www.linguistics.ucsb.edu/sites/default/files/sitefiles/research/SBC/SBCSAE_chat.zip) has 1,358,376 bytes and SHA-256 `7a3c062fee41ad802cacf8dc3f87e4105530f474662fecd810b62178d484e30a`. Only the 60 main transcript files enter. No audio, participant metadata or generated language enters. The archive was inspected for file structure and coding before this study. Preserve only anonymous aggregates and source identity outside local working files. Do not redistribute transcripts.

Use Parts 1–3 (SBC001–046, 46 recordings) as the first set. Reserve all of Part 4 (SBC047–060, 14 recordings) as a separate within-corpus check. Freeze both before reading any outcome. Do not change tokenization, thresholds, test statistic or exclusions between them. Evaluate both even if the first result disagrees. The grouping follows the publisher's release boundary. It does not establish independent speakers, populations, chronological order or external replication.

Read the main speaker tiers and their continuations in transcript order. Preserve repeated lexical material. Exclude annotation codes, uncertain non-words, fragments and opaque material. Keep Unicode NFC words with original case, decimal digits, combining marks and internal apostrophes. Do not join recordings. Prespecify the exact parser and seal it before measuring. A transcription unit is neither a grammatical sentence nor necessarily a speaker turn. A lag measures retained word positions. It does not measure elapsed time. Overlap can make transcript order differ from acoustic order.

**Controls before measurement.** Check the Lean statements on finite counts, the two sequence witnesses, the shared prediction bound, pool size and the pair-moment calculation. They are limited to the stated mathematical operations. Independently enumerate **every** string of lengths 1 through 7 over three symbols. Group by counts and labelled first positions. Compare the number of admissible orders and the expected pair counts at **every** available lag with direct enumeration. Reserve all length-eight strings over the same alphabet for a second, fixed check. Require exact rational counts and absolute error below $10^{-10}$ for floating expectations per control. A variant ignoring first positions must disagree on at least one control. Include a single feasible order, identical words, all distinct words, a missing lag, a repeat after a later debut and an alphabet permutation. Stop on any unexplained mismatch. Reserve a new check after any tuning to the previous reserved set.

**How much ambiguity remains?** Prespecify a separate finite diagnostic at length eight. Give each of the $3^8$ strings equal weight. Use the count $Y$ of identical adjacent pairs as the target. Partition strings by (i) labelled final counts, (ii) those counts with every prefix vocabulary size, or (iii) those counts with each label's first position. Empty labels have a common missing position. For each partition publish the number of groups, the fraction of strings in groups with at least two different $Y$ values, and

$$
R=\frac{1}{3^8}\sum_g\left[\sum_{s\in g}Y_s^2-\frac{(\sum_{s\in g}Y_s)^2}{|g|}\right].
$$

For a common prediction $a_g$ in group $g$, the excess sum of squares over the group mean equals $|g|(a_g-\bar Y_g)^2$. Thus $R$ is the least possible mean squared error given that view under this finite weighting. The risk cannot increase when the partition is refined. The [integer proof](../proofs/ObservationRisk.lean) clears the denominators of rational predictions. Check each exact variance again by direct centring. Report each result even if there is no gain from a finer view. Neither the size of the artificial alphabet nor its probability model describes natural speech.

**Primary contrast.** For each set report

$$
D_h=10^4\frac{\sum_d (O_{d,h}-E_{d,h})}{\sum_d (n_d-h)_+}.
$$

$O$ counts identical pairs at lag $h$ in recording $d$. $E$ is the M1 expectation. Use every eligible pair within the recording as the denominator. A zero denominator is unavailable. Only $h=1$ enters the direction decision. Report M0, M1 and observed rates at lags 1, 2, 4, 8, 16 and 32, together with order ambiguity. Additional lags are descriptive. Prespecify the equal-recording mean difference, the range after leaving out one recording, and lag-one contributions for pairs in one transcription unit, across units of one speaker, and across speakers. Keep the original recording-level reference when partitioning positions. This diagnostic does not randomize the speaker assignment or identify a speaker effect. If all pairs cannot be classified, report unavailable coverage.

Resample whole recordings independently within each set 10,000 times using NumPy PCG64, seeds 301201 and 301202 respectively. Recompute the ratio from resampled sums. Use linearly interpolated percentile endpoints 0.0125 and 0.9875. These are approximate 97.5% intervals for each set with a Bonferroni target of 95% across both. They express sensitivity to recording composition under exchangeability. They are neither a randomization p-value nor evidence about all human languages. Repeated speakers or shared contexts may violate that assumption. Do not pool the sets to rescue a failed direction.

**Execution.** Single CPU process, no accelerator or hosted inference. Time a control first. Limit the source pass to 15 minutes and 4 GiB resident memory. Stop on a failed seal, broken denominator, invalid pool, control failure, unexpected exclusion or exhausted budget. Independent enumeration shares no moment code. The second order-count calculation places copies of later debuts first. Record exact source and code digests. Preserve missing results. No solver search, equal-size subsampling or refitting enters this analysis.

**Decision history.** The earlier two-class draft was withdrawn before measurement when the project narrowed to classical human language. Only this human-speech protocol governs Z1-H. Previously scored mixed-source releases remain outside the study.
