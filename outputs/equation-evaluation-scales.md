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

## Where the total hides two opposing contributions

The near-zero difference in Part 4 conceals a deficit within transcript units and an excess across them. Under the original rule, a unit is a speaker line with its continuations. Within these main tiers, 279 of 48,268 pairs matched, against 387.32 expected. Across tiers, 178 of 9,921 pairs matched, against 72.02 expected. The deficit of 108.32 and excess of 105.98 left only −2.34 matches overall. Of the 178 across-tier matches, 115 occurred among 4,254 pairs with the same speaker code (30.15 expected) and 63 among 5,667 with a code change (41.88 expected). [1, 2, 9]

**Could the choice of boundary account for the signs?** We kept the words, their first positions, all adjacent pairs and each position’s reference probability fixed. We used the CHAT time marks to subdivide main tiers in transcript order. The strict comparison stopped when one of 53,400 marks in Parts 1–3 ended before it started. All 16,585 marks in Part 4 passed that check. The strict result for the full study remains unavailable. [14, 15]

We specified a separate sensitivity analysis after this quality check, before estimating the finer contributions. We allowed every possible subdivision of every main tier in the one affected recording, keeping all 60 recordings. Every other recording used its recorded marks. The limits below give the most negative and most positive contributions attainable under those choices. They do not quantify sampling uncertainty. [16, 17]

| Recording set | Boundary | Within | Across | Total | Within after one omission | Across after one omission |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Parts 1–3 | Main tier | −4.01 | +28.97 | +24.96 | −5.90 to −2.61 | +27.56 to +29.76 |
| Parts 1–3 | Timed segment, bounded | −18.55 to −17.13 | +42.09 to +43.51 | +24.96 | −20.30 to −16.09 | +40.31 to +44.99 |
| Part 4 | Main tier | −18.62 | +18.21 | −0.40 | −25.11 to −16.34 | +16.63 to +19.42 |
| Part 4 | Timed segment | −31.46 | +31.05 | −0.40 | −35.46 to −29.26 | +29.19 to +32.70 |

Each contribution is the difference between observed and expected repeats, divided by **all eligible adjacent pairs** in the set and multiplied by 10,000. Across includes both unchanged and changed speaker codes. The lower within limit goes with the upper across limit and conversely. We omit each recording in turn and recompute both contributions with the remaining pairs as denominator. The last two columns give extrema over omissions and allowed subdivisions. Fields are rounded separately. [Download the unrounded table](../data/phase1/boundary-summary.csv). [2, 16, 17]

**The size depends on the boundary.** In Part 4, 5,243 pairs crossed a time mark inside a main tier. Among these, 117 matched, compared with 42.27 expected. Reclassifying those pairs transferred +12.84 repeats per 10,000 from the within contribution to the across contribution. In Parts 1–3 the transfer was +13.12 to +14.54. The unchanged total follows from accounting. The observed result is that the transferred contribution was positive in both sets and the opposite signs survived both definitions and every single-recording omission. Neither set provides a fresh replication. [15–17]

## What changes when speakers keep their words?

**The boundary contrast survived.** M2 puts each speaker code back in its observed slots and fixes how often that code uses each word. As in M1, the first position of each word in the recording stays fixed. We do not fix that word’s first use by every code. These constraints narrow the set of possible orders while preserving both the rank–frequency plot and the full vocabulary growth curve. Both sets’ M1 results had been seen before we specified M2. [18, 19]

In the six-letter example, assign codes `112212` in both orders. The swap at positions 4 and 6 preserves the words assigned to each code. Three orders satisfy M1, with a mean of 7/3 repeats. Two satisfy M2, with a mean of 5/2. In the transcripts, admissible swaps could both increase and decrease the repeat total on each side of the main-tier boundary in all 60 recordings. The finer check had such witnesses in all 59 recordings with verified marks. The other recording remains in the estimates. These witnesses establish variation, without establishing how much power the test has. [18–20]

| Recording set | Expected matches under M2 | Observed minus M2 | Paired change from M1 | Change after one omission |
| --- | ---: | ---: | ---: | ---: |
| Parts 1–3 | 1,712.05 | +18.39 (+2.94 to +33.99) | −6.57 (−8.39 to −5.05) | −6.72 to −6.15 |
| Part 4 | 502.51 | −7.82 (−28.18 to +11.44) | −7.42 (−11.59 to −5.01) | −7.80 to −6.12 |

The second column is an expected count. The remaining columns use repeats per 10,000 adjacent pairs. Parentheses give nominal 97.5% intervals from 10,000 whole-recording bootstrap draws per set. The paired change subtracts M1’s residual from M2’s residual on the same recordings, with the same denominator on both sides of each draw. We make no simultaneous coverage claim for these exploratory comparisons. [18, 21]

| Recording set | Boundary under M2 | Within | Across | Within after one omission | Across after one omission |
| --- | --- | ---: | ---: | ---: | ---: |
| Parts 1–3 | Main tier | −10.46 | +28.84 | −12.40 to −9.11 | +27.42 to +29.62 |
| Parts 1–3 | Timed segment, bounded | −24.20 to −22.71 | +41.10 to +42.58 | −25.99 to −21.71 | +39.31 to +44.04 |
| Part 4 | Main tier | −25.89 | +18.07 | −32.77 to −22.31 | +16.50 to +19.25 |
| Part 4 | Timed segment | −38.11 | +30.29 | −42.49 to −34.56 | +28.41 to +31.98 |

The denominator, coupling of endpoints and omission rule match the preceding M1 table. The signs survived all allowed splits and all single omissions in both sets. This describes two sets of recordings within one corpus. Individual recordings need not show the group pattern. [18, 21]

**Where did the change occur?** Two descriptive calculations followed inspection of the aggregates. The within-tier contribution shifted by −6.45 and −7.27 per 10,000, accounting for 98.1% and 98.0% of the respective net shifts. Across tiers the changes were only −0.12 and −0.15. At crossings where the code stayed the same, the shifts were −0.60 and −0.50. Where it changed, they were +0.48 and +0.35. These opposing changes help explain the small net shift across tiers. The percentages refer to a change of reference, without assigning a causal share of repetition to speakers. [2, 21]

**Where did the excess occur?** Among main-tier crossings, the same code appeared on both sides of 13,252 of 30,245 pairs (43.8%) in Parts 1–3 and 4,254 of 9,921 (42.9%) in Part 4. For those pairs, 526 and 115 repeats were observed against 112.94 and 33.03 expected. Dividing each excess by the total M2 excess across tiers gives 75.7% and 78.0%. These are shares of the excess above an expected count. The omission checks above concern the two aggregate signs, leaving the stability of those shares open. [21]

Transcript codes can combine several speakers. Orthography, overlap, removed material and transcription practice can change which words are adjacent. The bounds cover only subdivisions in the affected recording. We measured no dialogue acts, response opportunities, acoustic order or elapsed times. These observations cannot distinguish conversational repair, repeated phrasing or transcription practice. [9, 16, 18]

## Does the position of a boundary matter?

The 75.7% and 78.0% shares leave two possibilities open. Breaks may fall at unusually repetitive positions within a stretch of speech. Or the stretches with more breaks may already have higher repeat rates. A constructed example shows why the percentages cannot distinguish these accounts. We built it after inspecting the shares. [21, 22]

Write the words as `ABAAAABBABABB` and the aligned codes as `3411114222212`. Under M2, code 1 has five choices for its single B and code 2 has ten choices for its two As. The other codes fix the first A and B and the remaining B at position 7. This gives 50 equally likely orders. Force a break at each of the six code changes. Add two breaks in the run `AAAA` and one in `BABA`. Every one of the nine placements gives the following counts. [22]

| Pair type | Pairs | Repeats | M2 expectation | Excess |
|---|---:|---:|---:|---:|
| Within a tier | 3 | 1 | 1.40 | −0.40 |
| Across tiers, same code | 3 | 2 | 1.60 | +0.40 |
| Across tiers, different codes | 6 | 2 | 1.88 | +0.12 |

The same-code share is $0.40/(0.40+0.12)=10/13$, or 76.9%. Every adjacent pair in the first run contributes +0.40 and every pair in the second contributes −0.40. Moving the breaks within runs therefore changes nothing. Swapping letters 6 and 12 preserves the M2 constraints but makes the first run `AAAB`. The same-code excess now ranges from −0.60 to +0.40. [Try the two orders](../index.html#z-placement) or [check the enumeration](../tests/test_boundary_alignment.py).

The example establishes a limit on interpretation. It leaves the degree of alignment in actual recordings unknown. A direct test would compare pairs across a break with other pairs **in the same uninterrupted run of a transcript code**, reporting how many runs allow that comparison. A code can cover more than one person.

### One profile, 1,024 possible patterns

**Identical curves can hide opposite associations.** We constructed 1,024 word orders with exactly the same inputs and outcomes in all ten position bins. Each order has the same rank–frequency curve, vocabulary growth, transcript codes and tier boundaries. Even the counts of every unannotated word sequence of lengths one to seven agree. Yet the sign of the local association with a tier break can be reversed independently in every bin. We use just two word types. This construction tests information loss in the measurements. It makes no assumption about the shape of the rank–frequency curve. [23–25]

Consider two four-word runs with the same code, separated by other codes. The vertical bars mark tier breaks. In each order the two runs together contain two adjacent repeats, one across a break. For a run with three internal pairs and $B$ breaks, subtract $B/3$ times its total excess from its excess at breaks. Any constant reference probability within that run cancels.

| Order | First run | Second run | Centred sum across the two runs |
|---|---|---|---:|
| U then V | A ∣ AA ∣ B | A ∣ BAB | $1-(2/3)2=-1/3$ |
| V then U | A ∣ BA ∣ B | A ∣ AAB | $1-(1/3)2=+1/3$ |

We placed one such choice in each bin. For block $i=0,\ldots,9$, define $C_i$ as AB followed by the four binary digits of $i$ from left to right, replacing 0 by A and 1 by B. Each block reads $C_i\,U\,C_i\,V\,C_i$ or the same string with U and V exchanged, where U is AAAB and V is ABAB. Both runs have code 1. The six context words have codes 222222 in even blocks and 222333 in odd blocks. Append one final A with code 2. Break at every code change and at the internal marks shown above. These rules give 261 words and 260 adjacent pairs. With the left-word rule, each block contributes 26 pairs including its last outgoing pair. [24, 25]

The two runs have the same endpoints and each has the same six-word context on both sides. Swapping the runs exchanges short word windows without altering their multiplicities. Neither word makes its first appearance in code 1. Its 50 As and 30 Bs give every internal pair in these runs the same M2 match probability, $(50\times49+30\times29)/(80\times79)=83/158$. The ten repeat counts are **14, 8, 8, 8, 8, 2, 8, 8, 14, 8**. The crossing counts alternate between 7 and 11. The complete solver table, the two conditional probability sequences and both sets of tier counts agree across all 1,024 orders. [23–25]

**Consequence for scoring.** Suppose one of these orders is chosen uniformly. The ten local signs then encode ten independent bits. Observing the common table, even with all ten targets, leaves all ten bits unresolved. Any rule that sees only that table and returns one sign vector has probability $1/1{,}024$ of getting the entire vector right. Randomization independent of the order leaves this probability unchanged. This is a bound for the constructed family under the stated sampling rule. We have no corresponding probability for real speech.

## Consequence for equation evaluation

Ferrer i Cancho and Solé produced Zipf-like frequencies by optimizing simulated signal–object associations under explicit assumptions. Linders and Louwerse fitted spoken-dialogue frequencies for several linguistic units, including word unigrams and bigrams. Here the outcome is the count of identical adjacent words. The counterexample establishes that counts and first positions can leave this outcome undetermined. [1, 6, 11, 12]

An evaluator should count equivalent representations of the same data once. It should leave competing mechanisms unresolved when they predict the same distribution for all available observations. Counts can discriminate between specified models with different count predictions. Adjacent repeats can distinguish some orders that are indistinguishable by counts and first positions. The finite counterexample proves a limit on determining a realized outcome. It cannot establish which stochastic account generated these recordings. [1, 3, 6]

Zhou et al. evaluated in-distribution, task-held-out and benchmark-held-out prediction. A corresponding evaluation of equation families would require frozen scoring, baselines and a prospective comparison on held-out families. Predictive transfer across equation families remains untested here. [13]

**Next decision.** Does the proportion of tier crossings add information about repeats beyond relative position and M2? We specified an [exploratory comparison](../docs/speech-pilot.md) of PySR, AI Feynman 2.0, Operon and linear controls using exactly the same pairs. Every recording contributes ten bins in transcript order. All attempts must be recorded before the 14 comparison recordings are scored. Whole-recording inventories include later words, so the exercise measures conditional reconstruction. The position axis has no units of elapsed time.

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
14. TalkBank. [CHAT transcription manual](https://talkbank.org/0info/manuals/CHAT.html), §9.13, Audio and Video Time Marks. Scope of a time mark within a main tier.
15. EquationRadar. [Strict boundary protocol](../docs/boundary-protocol.md) and [accounting identities](../proofs/BoundaryRefinement.lean). See Two definitions and What can move?
16. EquationRadar. [Post-audit sensitivity protocol](../docs/boundary-bounds.md) and [extremum proof](../proofs/BoundaryBounds.lean). See Bounds and decision.
17. EquationRadar. [Boundary aggregates and arithmetic checks](../data/phase1/boundary_bounds.json). See each set’s audit, limits, omission extrema and the four measured categories for Part 4.
18. EquationRadar. [Speaker-conditioned comparison](../docs/speaker-protocol.md), including admissible orders, variation, uncertainty and stopping rules.
19. EquationRadar. [Lean speaker witness and moment identities](../proofs/SpeakerOrder.lean) and [finite controls](../data/phase1/speaker_controls.json).
20. EquationRadar. [Variation witnesses](../data/phase1/speaker_support.json). The segment check excludes the affected recording from certification only.
21. EquationRadar. [Speaker results](../data/phase1/speaker.json) and [joint table](../data/phase1/boundary-summary.csv). See each set’s lag-one partitions, paired shift and omission ranges.
22. EquationRadar. [Exact enumeration of legal orders and placements in Lean](../proofs/BoundaryAlignment.lean) and [independent exhaustive check with a positive control](../tests/test_boundary_alignment.py).
23. EquationRadar. [Local proof for marked word pairs and opposite centred sums](../proofs/ProfileAlignment.lean). See `opposite_centred_sums`.
24. EquationRadar. [Independent enumeration of 1,024 orders](../tests/test_profile_alignment.py). See word windows, lags, marked pair histograms and contrasts.
25. EquationRadar. [End-to-end synthetic transcript check](../scripts/verify_profile_inputs.py) through the frozen parser, speaker comparisons and position bins.
