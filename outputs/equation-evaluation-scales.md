# What a word-frequency curve can tell us about human speech

**EquationRadar · 30 December 2026**

[Study design](../docs/zipf-protocol.md) · [Aggregate results](../data/phase1/speech.json) · [Finite controls](../data/phase1/order_controls.json) · [All six lags](../data/phase1/speech-lags.csv) · [Replay and checks](equation-evaluation-scales.provenance.md)

## Claim under test

Can word frequencies determine how many adjacent words in a recording are identical? Even the count and first position of every named word can leave the number of repeats undetermined. We also tested a directional prediction in two prespecified sets of human speech recordings. Would identical adjacent pairs be less frequent than expected under uniform ordering conditional on the counts and first positions? [1–3]

We [fixed the decision rule before the recorded source pass](https://github.com/Computational-social-science/EquationRadar/commit/cb1b093b1457e1358de928f6c2ada617e36be499). Both upper interval endpoints had to fall below zero to support fewer repeats. A positive lower endpoint contradicted the prediction in that set. An interval spanning zero was inconclusive. Parts 1–3 contradicted the prediction. Reserved Part 4 was inconclusive. We measured adjacent retained words in this transcript edition. We did not fit a Zipf exponent or identify why speakers repeat words. [1, 2]

## What the counts determine

Let $c_r$ be the $r$th largest positive word count, $S(k)$ the number of types used at least $k$ times and $A_k$ the number used exactly $k$ times. Then $A_k=S(k)-S(k+1)$ and $c_r=\max\{k:S(k)\ge r\}$. The three representations recover the same multiset of counts, including ties. They omit word identities and sequence order. The equivalence concerns the exact empirical counts. A discrete power law fitted in one representation need not be a power law in another. [1, 4]

Let $N$ be the number of retained words and $V$ the number of distinct types. Uniform shuffling without replacement gives an expected vocabulary size after $m$ words of [5]

$$
G(m)=\sum_k A_k\left[1-\frac{\binom{N-k}{m}}{\binom{N}{m}}\right].
$$

The expression in brackets is the probability that a type with count $k$ appears in the prefix. A binomial coefficient is zero when the sample size exceeds the population size. [5]

**Inverse calculation.** Here we derive the converse for the complete, exact mean curve at integer sizes $m=0,\ldots,N$. Since $G(N)=V$, multiplying $V-G(N-j)$ by $\binom{N}{j}$ yields $\sum_{k\le j}A_k\binom{N-k}{N-j}$ for $1\le j\le N$. The coefficient of $A_j$ is one, so successive subtraction recovers every entry. A single realized trajectory can vary between orders of the same multiset. The inverse calculation says nothing about the stability of inversion from noisy or rounded means.

**Counterexample.** `AABABB` and `AABBBA` each contain three As and three Bs. In both, A first appears at position 1 and B at position 3, giving prefix vocabulary sizes 1, 1, 2, 2, 2, 2. The strings have two and three identical adjacent pairs, respectively. The same named counts and first positions therefore cannot determine the number of repeats for every order. [3, 6]

We gave equal weight to all 6,561 length-eight strings over three symbols. The table gives the minimum mean squared error in predicting the number of identical adjacent pairs. Within each group of strings with the same available information, the optimal prediction is the group mean. An ambiguous string belongs to a group with at least two different target values. These finite controls use artificial strings and equal string weights. [1, 3, 7, 8]

| Available information | Groups | Ambiguous strings out of 6,561 | Minimum mean squared error (pairs²) |
| --- | ---: | ---: | ---: |
| Count of each symbol | 45 | 6,558 | 1.1667 |
| Counts and every prefix vocabulary size | 492 | 6,384 | 0.8624 |
| Counts and each named first position | 1,347 | 6,054 | 0.6548 |

## Observation in speech

We used the frozen CABank CHAT edition of the Santa Barbara Corpus of Spoken American English, which covers varied speaking settings. The word rules preserve original case and retain lexical repeats and retracings. We counted pairs only within recordings. The counts-only reference uniformly shuffles all retained words within a recording. The stronger reference averages over all orders that additionally fix the first position of every named word, which also fixes the complete prefix vocabulary trajectory. The two prespecified sets contain distinct recordings from the same corpus. [1, 9, 10]

| Release | Recordings | Retained words | Identical adjacent pairs / eligible pairs | Observed | Counts only | Counts and first positions | Observed minus stronger reference (nominal 97.5% recording-bootstrap interval) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Parts 1–3 | 46 | 189,287 | 2,060 / 189,241 | 108.86 | 79.28 | 83.89 | +24.96 (+9.45 to +40.66) |
| Part 4, reserved | 14 | 58,203 | 457 / 58,189 | 78.54 | 74.66 | 78.94 | −0.40 (−17.63 to +17.17) |

Rates and differences are per 10,000 eligible pairs. Differences use unrounded rates. We resampled whole recordings 10,000 times within each set, recalculated the ratio of sums and used the 1.25th and 98.75th percentiles. The intervals describe sensitivity to which recordings enter the set. The Bonferroni target of 95% simultaneous coverage is approximate and assumes exchangeable recordings within each set. The small reserve, overlapping speakers and shared contexts limit that interpretation. We calculated no conditional shuffle tail probabilities and made no test of a difference between releases. [1, 2]

Giving each recording equal weight yielded +23.98 and −3.11 per 10,000 pairs, respectively. Omitting one recording at a time yielded ranges of +22.61 to +26.91 and −6.15 to +3.06. The first estimate stayed positive. For the reserve, even the sign depended on the recording mix. [2]

**Offsetting contributions in Part 4.** Within transcript units, 279 of 48,268 pairs matched, against 387.32 expected. Across units, 178 of 9,921 pairs matched, against 72.02 expected. The deficit of 108.32 and excess of 105.98 left a difference of −2.34 pairs. The across-unit total comprised 115 matches among 4,254 pairs with the same speaker code (30.15 expected) and 63 among 5,667 pairs with a code change (41.88 expected). Parts 1–3 showed the same three signs. These are descriptive contributions at fixed positions under the recording-wide reference. Expectations are rounded independently. [1, 2]

A transcript unit is a main tier with its continuations and can span several timestamped segments. Orthography, overlap, removed material and transcription boundaries can change which pairs are adjacent. The reference leaves speaker assignment unconstrained. No dialogue acts, response opportunities, acoustic order or elapsed time were measured. These counts cannot establish speaker alignment or conversational repair. [1, 9]

## Consequence for equation evaluation

Ferrer i Cancho and Solé produced Zipf-like frequencies by optimizing simulated signal–object associations under explicit assumptions. Linders and Louwerse fitted spoken-dialogue frequencies for several linguistic units, including word unigrams and bigrams. Here the outcome is the count of identical adjacent words. The counterexample establishes that counts and first positions can leave this outcome undetermined. [1, 6, 11, 12]

An evaluator should count equivalent representations of the same data once. It should leave competing mechanisms unresolved when they predict the same distribution for all available observations. Counts can discriminate between specified models with different count predictions. Adjacent repeats can distinguish some orders that are indistinguishable by counts and first positions. The finite counterexample proves a limit on determining a realized outcome. It cannot establish which stochastic account generated these recordings. [1, 3, 6]

Zhou et al. evaluated in-distribution, task-held-out and benchmark-held-out prediction. A corresponding evaluation of equation families would require frozen scoring, baselines and a prospective comparison on held-out families. Predictive transfer across equation families remains untested here. [13]

**Next decision.** Before reclassifying the same adjacent pairs, specify a second time-boundary rule, including how to handle continuations, missing timestamps and overlapping speech. Keep word order, denominators, first positions and the reference fixed. A change in the sign of the within-unit deviation would confine that finding to one transcription convention. A persistent sign would show robustness to just these two rules. [1, 9]

## Sources

1. EquationRadar. [Prespecified Z1-H study design](../docs/zipf-protocol.md). See Observations and hypotheses, Finite reference distributions, and Cases, controls and stopping rules.
2. EquationRadar. [Anonymous recording-set aggregates](../data/phase1/speech.json). See lag-one estimates, intervals and partitions for both sets.
3. EquationRadar. [Finite ordered-string controls](../data/phase1/order_controls.json). See the reserved length-eight results for the risk table.
4. Corral, Á., Serra, I. & Ferrer-i-Cancho, R. Distinct flavors of Zipf's law and its maximum likelihood fitting: rank-size and size-distribution representations. *Phys. Rev. E* **102**, 052113 (2020), abstract. [Published article](https://doi.org/10.1103/PhysRevE.102.052113)
5. Font-Clos, F. & Corral, Á. Log-log convexity of type-token growth in Zipf's systems. *Phys. Rev. Lett.* **114**, 238701 (2015), p. 238701-2, Eqs. (3) and (5). [Published article](https://doi.org/10.1103/PhysRevLett.114.238701)
6. EquationRadar. [Lean count and sequence witnesses](../proofs/ZipfCoordinates.lean). See `same_prefix_different_repeats`.
7. EquationRadar. [Lean squared-loss decomposition](../proofs/ObservationRisk.lean). See `excess_is_square` and `mean_attains_floor`.
8. EquationRadar. [Finite enumeration and prediction-error calculation](../scripts/verify_word_order.py). See `risk`, `check_length` and `check_controls`.
9. EquationRadar. [Santa Barbara Corpus word rules](../docs/sbc-transcription.md). See Segmentation.
10. University of California, Santa Barbara. [Santa Barbara Corpus of Spoken American English](https://www.linguistics.ucsb.edu/research/santa-barbara-corpus-spoken-american-english), Parts 1–4.
11. Ferrer i Cancho, R. & Solé, R. V. Least effort and the origins of scaling in human language. *Proc. Natl Acad. Sci. USA* **100**, 788–791 (2003), Eq. 9 and Figs. 2–3. [Published article](https://doi.org/10.1073/pnas.0335980100)
12. Linders, G. M. & Louwerse, M. M. Zipf’s law revisited: spoken dialog, linguistic units, parameters, and the principle of least effort. *Psychon. Bull. Rev.* **30**, 77–101 (2023). [Published article](https://link.springer.com/article/10.3758/s13423-022-02142-9)
13. Zhou, L. et al. General scales unlock AI evaluation with explanatory and predictive power. *Nature* **652**, 58–67 (2026), Extended Data Tables 2–4. [Published article](https://www.nature.com/articles/s41586-026-10303-2)
