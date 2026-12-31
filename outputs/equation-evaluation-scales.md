# What a word-frequency curve can tell us about human speech

**EquationRadar · 1 January 2027**

[Microphone transfer](#does-repetition-follow-the-designated-microphone) · [Separate and shared boundaries](#does-excess-repetition-persist-outside-shared-pairs) · [Sound and random orders](#do-repeated-words-coincide-with-the-return-of-sound) · [Equation comparison](#equations-for-isolated-sound-resumptions) · [Interactive figure](../index.html#sound)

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

**Consequence for scoring.** Suppose one of these orders is chosen uniformly. The ten local signs then encode ten independent bits. Observing the common table, even with all ten targets, leaves all ten bits unresolved. Any rule that sees only that table and returns one complete vector of ten positive or negative signs has probability $1/1{,}024$ of getting the entire vector right. Randomization independent of the order leaves this probability unchanged. This is a bound for the constructed family under the stated sampling rule. We have no corresponding probability for real speech.

## Consequence for equation evaluation

Ferrer i Cancho and Solé produced Zipf-like frequencies by optimizing simulated signal–object associations under explicit assumptions. Linders and Louwerse fitted spoken-dialogue frequencies for several linguistic units, including word unigrams and bigrams. Here the outcome is the count of identical adjacent words. The six-word example establishes that counts and first positions can leave this outcome undetermined. [1, 6, 11, 12]

An evaluator should count equivalent representations of the same data once. It should leave competing mechanisms unresolved when they predict the same distribution for all available observations. Counts can discriminate between specified models with different count predictions. Adjacent repeats can distinguish some orders that are indistinguishable by counts and first positions. The six-word example varies the repeat count. The 261-word family fixes even the repeat profile and varies its alignment with tier breaks within runs. Neither identifies the process that generated the recordings. [1, 3, 6, 23–25]

Zhou et al. evaluated in-distribution, task-held-out and benchmark-held-out prediction. A corresponding evaluation of equation families would require frozen scoring, baselines and a prospective comparison on held-out families. Predictive transfer across equation families remains untested here. [13]

## Can equations describe the same positions in other recordings?

**The ten averages conceal a change in the opposite direction.** On Part 4, fixing the speaker codes and each code’s word counts reduced the root mean squared error (RMSE) of those averages from 29.73 for M1 to 29.46 for M2. Yet the RMSE over the 140 individual rates rose from 75.39 to 79.35 repeats per 10,000 adjacent pairs. Predicting the constant training mean gave 34.73 and 75.58, respectively. These are descriptive comparisons of fixed references. [21, 26–29]

Averaging first removes the dispersion of the errors at each position. From M1 to M2, the mean squared error of the ten means fell by 15.98 squared rate units. The dispersion term increased by 628.35, giving a net increase of 612.36 before rounding. It accounted for 86.2% of M2’s squared error. A curve that tracks a group mean can conceal considerable uncertainty about a particular recording. [28, 29]

[Explore the curves, errors and equations](../index.html#positions) · [Download the figure](../assets/speech-position.svg) · [Inspect the per-run scores](../data/phase1/position-scores.csv)

![Observed and fitted rates for the two sets of inputs, with errors over all individual rates and over ten averages.](../assets/speech-position.svg)

**Figure | Adjacent word repeats in 14 comparison recordings.** **a,b**, Each point is an unweighted mean of 14 rates. The curves show the first scheduled seed (301211), first without and then with a measure of tier crossings. **c,d**, Each line connects RMSE across the ten means and RMSE across 140 recording-by-bin rates. Each column uses its own median over a complete schedule. A search failure leaves a gap. The horizontal axis in a and b follows transcript order. [26–28]

### What did the searches add?

**None of the three searches met the prespecified rule for independent follow-up.** Twenty-nine of 34 scheduled attempts produced a score. All scored predictions stayed within the physical bounds on both recording sets. The published ledger includes all five missing fits. [26–28]

| Inputs | Method | Scored | RMSE over 140 rates (IQR) | RMSE over ten means | MAE | Median seconds |
|---|---|---:|---:|---:|---:|---:|
| Base | OLS without position | 1/1 | 75.95 | 35.06 | 57.95 | 0.24 |
| Base | OLS | 1/1 | 76.06 | 33.79 | 57.77 | 0.25 |
| Base | PySR | 5/5 | 77.01 (76.15–77.24) | 33.55 | 57.95 | 12.74 |
| Base | AI Feynman 2.0 | 5/5 | 104.04 (104.04–104.04) | 79.49 | 77.74 | 229.70 |
| Base | Operon | 5/5 | 113.20 (112.25–152.47) | 44.65 | 64.22 | 2.61 |
| Crossings | OLS without position | 1/1 | 78.09 | 37.45 | 59.70 | 0.24 |
| Crossings | OLS | 1/1 | 78.38 | 36.30 | 59.76 | 0.30 |
| Crossings | PySR | 5/5 | 77.95 (77.53–78.17) | 37.11 | 59.47 | 13.05 |
| Crossings | AI Feynman 2.0 | 0/5 | — | — | — | 856.66 |
| Crossings | Operon | 5/5 | 82.29 (76.93–117.75) | 37.19 | 61.22 | 2.52 |

Base uses position and M2. Crossings adds the fraction of adjacent pairs that cross a main tier. The rows marked *without position* omit the position input. OLS denotes ordinary least squares. RMSE and mean absolute error (MAE) are in repeats per 10,000 pairs. The search rows give medians over all five seeds, with the 25th and 75th percentiles for the primary RMSE. Time includes startup and failed attempts. It describes this installation. The search budgets and clocks differ. [26–28, 30–33]

**Did the tier crossing fraction help?** A negative change in pooled RMSE favours including it. The paired comparison averages squared errors across the scheduled runs within each recording before taking a square root. It therefore answers a different question from subtracting the medians above. All four available intervals included zero. [28]

| Method | Change in pooled RMSE | 95% paired interval | Range after omitting one recording |
|---|---:|---:|---:|
| OLS | +2.32 | −1.78 to +6.35 | +1.34 to +3.35 |
| OLS without position | +2.14 | −1.99 to +5.98 | +1.33 to +3.26 |
| PySR | +0.66 | −6.55 to +6.33 | −0.23 to +3.81 |
| Operon | −31.53 | −69.87 to +6.04 | −35.48 to +3.25 |
| AI Feynman 2.0 | — | — | — |

With crossings, PySR had 0.61 lower pooled RMSE than OLS. The difference remained negative after every single omission, but the paired interval extended from −2.06 to +0.89. Against the constant training mean the estimate was +2.19 (−0.74 to +5.33). The linear controls also gave little evidence for a position effect. Adding position changed their RMSE by +0.11 (−1.89 to +2.51) without crossings and +0.29 (−2.01 to +3.03) with crossings. [28]

AI Feynman 2.0 returned the constant `asin(0)` in each two-input run. This genuine zero prediction increased RMSE by 27.99 relative to OLS (95% paired interval +13.00 to +40.40). Every three-input run ended in a `TypeError` without a scored expression. In a separate synthetic example the installed trainer raised that exception when given a floating-point epoch count and finished with the equivalent integer. We lack the original call stacks. The cause of the five failures remains unresolved. [27, 28, 31, 33]

### Where did the curves disagree?

In Part 4 the first tenth had a mean observed rate of 43.68 against M2’s 118.53. In the last tenth the corresponding rates were 96.26 and 73.84. The first point alone accounted for 64.5% of M2’s squared error on the ten means. In Parts 1–3 the same fraction was 13.5%. We noticed these differences after seeing the profiles. The contribution of one position varies substantially between the two groups. [21, 28]

### How much did one unusual bin in one recording matter?

**Operon’s apparent gain from the crossing fraction was concentrated in one of 140 cells.** After scoring we checked which input values fell outside the ranges seen in the 460 fitting rows. Relative position never did. M2 did so once, and the crossing fraction did so twice. These are separate one-dimensional checks. A value inside one range can still be unusual in combination with the other inputs. [28, 34]

We marked the one comparison cell with M2 outside its training range and used the same mark for every method and seed. It accounted for 66.8% of Operon’s squared error across the five two-input runs and 39.2% with the extra input. It accounted for 6.5% and 2.5% for PySR. These shares describe how the fitted equations behaved on a particular sample. We cannot attribute a change in a fitted equation to an effect of the boundary itself. [34]

| Change after adding crossings | One cell beyond the M2 range | Other 139 cells | Total change in pooled MSE |
|---|---:|---:|---:|
| OLS | +49.80 | +308.82 | +358.62 |
| OLS without position | +17.82 | +311.18 | +329.00 |
| PySR | −238.22 | +339.73 | +101.51 |
| Operon | −7550.90 | +309.42 | −7241.48 |

Both contributions use the full denominator of 140 cells times the number of runs. The unit is squared repeats per 10,000 pairs. The contributions add to the change in mean squared error (MSE), up to rounding. For the other 139 cells together, adding crossings increased the contribution to MSE in every complete comparison. This does not say that each of those cells worsened. AI Feynman has no paired estimate. The diagnostic is post hoc and retains every observation. It cannot change the original follow-up decision. [28, 34, 35]

### How the position comparison works

For each complete recording, the left word’s index places each adjacent pair in one of ten bins. All pairs count, including transitions into the next bin. Each bin covers about a tenth of the pairs in that recording. Unequal speaking rates, overlaps and missing timestamps rule out interpreting this axis as elapsed time. The target is the number of identical adjacent pairs per 10,000 pairs **in that bin**. The plotted points average these rates over recordings. Earlier boundary estimates pooled the pairs. [18, 21, 26]

The first 46 recordings supplied 460 fitting rows from 189,241 pairs, including 2,060 matches. The remaining 14 supplied 140 comparison rows from 58,189 pairs, including 457 matches. All three search methods and OLS saw the position and mean M2 rate. A second fit added the proportion crossing main tiers. We also fitted OLS without position in each case and evaluated three fixed references. Because M2 uses the full recording, including words yet to occur, the task tests reconstruction given the transcript. The Part 4 aggregates were known. This exploratory comparison cannot establish forecasting accuracy or independent replication. [26–28]

Define $d_{ik}$ as the observed minus fitted rate in recording $i$, bin $k$. Let $\bar d_k$ be its mean across the 14 recordings. For each fit,

$$
\underbrace{\frac{1}{140}\sum_{i,k}d_{ik}^2}_{\text{error over individual rates}}
=\underbrace{\frac{1}{10}\sum_k\bar d_k^2}_{\text{error on the curve}}
+\underbrace{\frac{1}{140}\sum_{i,k}(d_{ik}-\bar d_k)^2}_{\text{variation within bins}}.
$$

The figure shows the square roots of the first two quantities. The last term captures dispersion of errors across recordings at each position. It can include finite counting noise and systematic differences among recordings. It cannot isolate either contribution. The identity holds for a single fit. Medians over five searches need not obey the same identity. [29]

Each search method had five scheduled seeds per input set, with a 2,100 s outer limit per job. The comparison pools squared errors over runs within recordings before taking the square root. We resampled whole recordings together on both sides 10,000 times and repeated the contrast after each single omission. A method could advance to independent testing only if every fit scored, all training and comparison predictions were in range and the upper endpoints of both the paired interval and the single-omission range were below zero against the training mean, M2 and OLS. These exploratory comparisons condition on the fits and use no adjustment for multiple comparisons. The solvers differ in their operators, native budgets and runtime environments. [26–28, 30–32]

## Where repeated words occur in AMI

**The actual break had the highest median contrast in both panels.** We held the transcript fixed and moved segment labels by up to three neighbouring word pairs in either direction within a single speaker’s run. In natural meetings, seven of eight groups showed a positive contrast at the observed position. The prespecified transfer comparison also passed, with 23 of 28 task groups positive. The natural evidence is sensitive to the treatment of two recordings. [36–39]

![Median contrast at the actual break and six shifts](../assets/ami-alignment.svg)

**Figure | Adjacent word repetition within a speaker’s run.** Each point is the median of group means. Positive offsets move the break later. At each position we contrast marked with unmarked adjacent pairs after subtracting the match probability under M2. The lines guide the eye. Short runs can bring a shifted label back to its starting point. The signed primary test concerns the contrast at zero. We made no significance test comparing the seven heights. [37, 38]

| AMI panel | Natural | Design task |
|---|---:|---:|
| Meetings / connected groups | 26 / 8 | 112 / 28 |
| Retained word unigrams | 254,527 | 558,267 |
| Within-run adjacent pairs | 205,785 | 458,281 |
| Observed repeats / all within-run breaks | 44 / 1,422 | 155 / 7,501 |
| Runs with both types of pair | 1,033 | 4,253 |
| Breaks / other pairs in those runs | 1,354 / 31,541 | 7,337 / 169,759 |
| Median contrast per 10,000 pairs | +176.23 | +63.82 |
| Positive groups / required | 7 / 7 | 23 / 19 |
| One-sided fair-sign tail | 0.03516 | 0.000456 |
| One-sided lower bound (nominal coverage) | +0.69 (96.48%) | +17.75 (95.64%) |
| Median after omitting one group, min to max | +141.20 to +211.27 | +62.29 to +65.36 |

**Why run composition alone falls short.** A break can land in a stretch of speech with many repeats even if its exact position is irrelevant. Under that explanation the all-shift average retains the excess. In natural meetings the pooled excess over M2 was 208.72 per 10,000 breaks. The run average accounted for 78.62 and local placement for 130.10. In task meetings the corresponding decomposition was 92.89 = 32.97 + 59.92. These use *all within-run breaks* as the denominator. The primary contrast above uses mixed runs, normalizes within meetings and gives each group equal weight. [37–39]

**How stable was the result?** Each cell gives the median per 10,000 pairs and the number of positive groups. The original decision thresholds stay fixed. No secondary analysis replaces the primary result.

| Check | Natural | Design task |
|---|---:|---:|
| Omit recordings with known time or linkage issues | +176.23 (6/8) | +63.82 (23/28) |
| Reverse channel priority at tied starts | +178.04 (7/8) | +60.79 (23/28) |
| Ignore case | +298.82 (8/8) | +105.51 (23/28) |
| Sort entire transcript segments by start time | +549.63 (8/8) | +352.43 (28/28) |
| Isolated break versus its two neighbours | +193.08 (8/8) | +120.77 (23/28) |

Omitting two natural meetings left the central two group means unchanged but put the second-smallest value below zero (−28.43, one-sided sign tail 0.14453). Omitting three task meetings retained the positive decision. The immediate-neighbour check used 930 and 5,359 isolated breaks and required no wrapping. Ordering by segment changes which words become neighbours. Case folding can join words separated by capitalization and also changes M2. These checks support an association whose size depends on the measurement convention. [36–38]

### Methods and interpretation

The [protocol and analysis code were fixed before measuring AMI outcomes](https://github.com/Computational-social-science/EquationRadar/commit/f84590bd4d1aed5f1f0e1f9454c649ad846db7d5). We used AMI manual annotations v1.6.2 and the existing case-sensitive word rule. We included natural meetings first, then a separate panel of design tasks after removing every series with a participant tag shared with natural meetings. Connected groups share a series or participant tag directly or through another meeting. A second corpus supplies new observations under different transcription conventions. The previous Santa Barbara verdict stands. [12, 36, 37]

M2 fixes the speaker at each word position, each speaker’s counts and the meeting-wide first appearance of each word. Subtract the expected adjacent match probability from the observed indicator. In each run with both marked and unmarked pairs, take the difference in mean residuals across those strata. Weight each run by $B(n-B)/n$ for $n$ pairs and $B$ breaks. This is equivalent to centring the boundary indicator within each run. The meeting contrast is the weighted mean times 10,000. Average meetings within connected groups and take the median across groups. No meeting lacked positive weight. Of mixed runs, 202 and 544 had effectively constant residuals and remained in the denominator. The largest single run accounted for as much as 48.64% and 33.84% of a meeting’s weight, respectively. [37–39]

The sign calculation assumes independent group signs with probability of being positive at most one half under its null. **Zero expected residual under M2 does not imply fair signs.** These tails do not quantify the probability of the observed peak under random word orders. The bounds require comparable independent groups with a common median. The inventory is heterogeneous and groups share annotation conventions. The original segmentation involved automatic speech detection and transcription decisions. Speech repairs, pauses and annotation practices remain competing explanations. No causal mechanism or least-effort principle follows. [36, 37]

## Do repeated words coincide with the return of sound?

**The peak survives a different definition of a boundary.** In 26 natural AMI meetings, the median contrast at a return of sound was +267.67 excess matches per 10,000 adjacent pairs. All eight group contrasts were positive. Delaying every acoustic marker by one second reduced the median to +40.86. The peak at the measured position cleared the prespecified seven-position randomization test. The delayed control did not. The earlier transcript result and these waveform measurements use the same meetings. [36–43]

![Acoustic markers at their measured times and shifted one second](../assets/ami-sound.svg)

**Figure | Sound resumption and immediate word repetition.** The solid curve uses a rise in energy after at least 150 ms of low energy in a mixed headset recording. The dashed curve delays the same event times by one second before mapping them to words. At zero we compare marked and unmarked pairs in uninterrupted runs of one speaker code. Other positions rotate the labels in each run while leaving the word pairs fixed. Numbers are medians of group means after the M2 adjustment. The recording is a mixture of voices and room noise. It supplies no individual pause duration. [40–42]

### What the random word orders explain

We simulated 1,999 complete legal word orders per meeting, preserving speaker slots, every speaker’s counts of each word and each word’s first position. A legal order has a constant number of labelled realizations, and the sizes of the eligible pools depend only on the fixed constraints. The randomization reuses the real labels and grouping. Each exceedance requires a simulated maximum anywhere from −3 to +3 to reach the actual central contrast. The one-sided Monte Carlo p-value is (exceedances + 1) / 2,000. The protocol was fixed after the initial transcript analysis and before simulating orders or measuring acoustic effects. This conditional null does not model all temporal dependencies in natural speech. [40–43]

| Panel and marker | Centre | Exceedances / 1,999 | p | Centre after exclusions | p after exclusions |
|---|---:|---:|---:|---:|---:|
| Natural meetings, transcript | +176.23 | 0 | 0.0005 | +176.23 | 0.0010 |
| Design meetings, transcript | +63.82 | 1 | 0.0010 | +63.82 | 0.0010 |
| Natural meetings, 150 ms | +267.67 | 0 | 0.0005 | +252.27 | 0.0005 |
| Natural meetings, 100 ms | +252.06 | 0 | 0.0005 | +243.73 | 0.0005 |
| Natural meetings, 200 ms | +221.00 | 0 | 0.0005 | +187.69 | 0.0005 |
| Natural meetings, 1 s delay | +40.86 | 243 | 0.1220 | +41.12 | 0.1390 |

Zero exceedances give a one-sided 95% upper limit of 0.00150 on the simulation tail probability. One gives 0.00237. These bounds quantify Monte Carlo uncertainty only. The delayed marker would have appeared unusual in a centre-only comparison (p = 0.020). With all seven possible peak positions included, p rose to 0.122. This distinction matters for equation evaluation when the analyst can choose where to look. Separate p-values do not directly test a difference between markers.

**Magnitude and sign agreement answer different questions.** After the two flagged natural meetings were omitted, the transcript median remained +176.23, with one simulated exceedance. Only six of eight groups were positive, so the original sign criterion still failed under those exclusions. The M2 simulation itself gave a tail of 0.0795 for at least six positive groups in that subset. A large median can coexist with less consistent signs.

### How much do the markers overlap?

We used 26 full-length 16 kHz mono mixed headset recordings. Within a meeting we flagged the first frame of a sustained 30 ms rise after at least 150 ms in the lowest fifth of 10 ms frame energies. We assigned each event to the closest word start within 100 ms, collapsed duplicates and required same-speaker adjacency. The 14,073 detected events produced 6,688 eligible marked pairs, including 286 word matches. The delayed control marked 5,611 pairs and included 105 matches. The two markers therefore also differ in the opportunities they sample. Shorter and longer thresholds were sensitivity checks. [40–43]

Only 464 of 6,688 acoustic markers (6.94%) coincided with transcript breaks. Viewed from the other direction, these covered 464 of 1,422 transcript breaks (32.63%). The delayed control overlapped 63 breaks. We therefore separated shared and exclusive marks below. Event detection did not use words. Matching to the word timeline still depends on forced alignment. The continuous recordings support an association with a change in room energy. They do not identify speaker intention, respiratory pauses or causal direction.

## Does excess repetition persist outside shared pairs?

**Yes. Both exclusive sets retained excess repetition.** We classified 205,785 adjacent pairs with the same speaker code in 26 natural AMI meetings. Each pair entered once. The analysis uses the same observations as the two peak tests. It addresses overlap directly. The earlier peaks were already known. [47, 48]

![Observed and expected pooled word repeat rates for the four mutually exclusive sets](../assets/ami-joint.svg)

**Figure | Repetition at separate and shared boundaries.** Bars show observed repeat fractions and ticks show M2 expectations. The sound mark denotes a measured resumption after at least 150 ms of low energy in the meeting mix. The transcript mark denotes a change of segment. Pooled fractions weight each eligible pair equally. They differ from the meeting-level tests below.

| Marker | Repeats / eligible pairs | Observed | M2 expectation |
|---|---:|---:|---:|
| Neither | 3,298 / 198,139 | 1.66% | 1.04% |
| Sound only | 269 / 6,224 | 4.32% | 1.02% |
| Transcript only | 27 / 958 | 2.82% | 1.01% |
| Both | 17 / 464 | 3.66% | 1.01% |

Even unmarked pairs showed more observed repeats than predicted by M2. We therefore tested whether either exclusive set carried *additional* excess over that background. We subtracted M2 expectations within each cell, then took differences within each meeting, means within connected groups and the median of the eight group means. This comparison includes all runs. It cannot decompose the earlier peaks exactly because they used different within-run weights. M2 leaves many local dependencies unconstrained. Departures from M2 do not identify a generating mechanism. [47, 48]

| Difference per 10,000 | Full sample | Positive groups | Omit one group, range | p | After exclusions | p |
|---|---:|---:|---:|---:|---:|---:|
| Sound only − neither | +307.91 | 8/8 | +301.20 to +314.61 | 0.0005 | +268.37 | 0.0005 |
| Transcript only − neither | +165.66 | 6/8 | +115.59 to +215.74 | 0.0005 | +176.94 | 0.0005 |
| Sound only − transcript only | +156.62 | 6/8 | +85.46 to +227.77 | 0.0020 | +91.44 | 0.0670 |

All three tests had support in 26 meetings and in the 24 retained after omissions. Each used 1,999 jointly indexed M2 orders per meeting. The first two tails are one-sided and the third is two-sided. The plus-one tail and its one-sided 95% simulation upper limit had to fall below 0.05/3 in both samples. With no exceedances, the upper limit was 0.00150. The direct contrast had 3 then 133 exceedances, with upper limits 0.00387 and 0.07643. Omission ranges describe dependence on sample composition, not confidence intervals.

**A stronger association with sound remains unresolved.** A positive median after every single group omission did not imply a robust test after omitting the two flagged meetings. We calculated the direct contrast inside each meeting. Subtracting two panel medians would change the statistic. Only 25 meetings contributed to the descriptive shared-versus-neither difference (+241.18). When the sound markers moved one second later, the sound-only difference was +12.23 (p = 0.217) and the transcript-only difference was +200.21 (p = 0.0005). Moving markers changes membership. This is a timing control, not a test of the difference between delays.

### Is the association specific to the speaker’s microphone?

**The first meeting failed the specificity check.** For EN2001a we aligned all five microphone signals to the full timeline before selecting the track assigned to the right word’s speaker. The designated track marked 138 of 14,189 pairs. Only 69 of its 138 marks overlapped the mixed signal. The same fixed channel detector was run for each of four cyclic reassignments. [49, 50]

| Signal | Repeats / marked pairs | Adjusted marked − unmarked per 10,000 |
|---|---:|---:|
| Designated headset | 5 / 138 | +231.36 |
| Rotation 1 | 5 / 248 | +62.86 |
| Rotation 2 | 7 / 186 | +239.05 |
| Rotation 3 | 12 / 328 | +232.62 |
| Rotation 4 | 7 / 248 | +156.41 |
| Meeting mix | 17 / 516 | +196.48 |

Two mismatched assignments exceeded the designated one. Only five repeats occurred at designated marks. The checks share one room, one meeting and the same words. They offer no evidence that another speaker causes the effect. They also prevent us from treating sound resumption as a validated measure of an individual pause. Replication across new speaker groups and explicit measures of cross-talk would distinguish these explanations more directly.

## Does repetition follow the designated microphone?

**1 January 2027 · The microphone comparison did not pass.** We acquired 102 individual tracks for 26 natural AMI meetings. We set aside the four meetings connected to the initial pilot. The other 22 supplied 83 microphones, seven connected groups and 163,198 eligible same-speaker word pairs. Their individual microphone measurements were new. Their transcripts and mixed audio had been inspected. This is an internal comparison. [51–53]

![Designated versus mean rotated channel assignments, by group](../assets/ami-channels.svg)

**Figure | Assignment sensitivity.** For each meeting, we measured the M2-adjusted difference in repeat rates between pairs marked at sound resumption and unmarked pairs. We subtracted the mean contrast across all nonzero cyclic reassignments of the recorded channels. Each row is a mean over meetings in a group. Positive values favour the designated microphone. The screen removes high-similarity marks, leaving the pairs in the unmarked class. G6 has nine meetings before screening and eight supported comparisons afterwards. [51, 52]

| Condition | Supported / scheduled | Above mean rotation | Median advantage | One-sided p | Above best rotation | Median advantage over best |
|---|---:|---:|---:|---:|---:|---:|
| All marks | 22/22 | 6/7 | +194.77 | 0.0625 | 5/7 | +74.46 |
| All marks after exclusions | 20/20 | 6/7 | +186.93 | 0.0625 | 5/7 | +74.46 |
| Screened | 21/22 | 7/7 | +134.60 | Unavailable | 3/7 | −59.75 |
| Screened after exclusions | 19/20 | 7/7 | +150.68 | Unavailable | 3/7 | −59.75 |

Medians are over group means per 10,000 pairs. The directional sign test assumes independent group signs and a probability of a positive sign no greater than one half. Eight of the 128 possible sign patterns have at least six positives. The exclusions remove EN2005a and EN2006a. The best rotation is selected within each meeting and is a descriptive stress test.

**Why seven positive signs cannot rescue the result.** Of 33,243 detected onsets across held channels, 18,780 (56.49%) had absolute normalized waveform similarity of at least 0.60 to another microphone within ±2 ms. This measures shared sound, not the fraction of words with leakage. The designated microphones marked 2,201 pairs with 108 repeats before screening and 1,372 with 65 afterwards. In IN1009 the designated track retained six marked pairs. The three reassignments retained one, zero and zero. The last two differences are undefined. The frozen rule prohibits a sign test on the incomplete sample.

**Decision.** The separate boundary associations remain supported under M2. The stronger interpretation that they identify an individual pause remains open. Attribution depends on how the control is defined and how many events survive. We stopped before further symbolic regression. A future study should establish minimum support and independent speaker activity labels before selecting a new test. Do not tune the similarity cutoff against this result. [51–53]

## Equations for isolated sound resumptions

**A simple table performed best by the scheduled comparison.** For each pair the table used the training repeat fraction in one of six cells, crossing the centre indicator with three bands of the left word’s frequency before the window. This gave the lowest Brier loss among the simple controls in both held groups. The median over three fits for each of PySR and Operon exceeded this loss in each group. The differences were small. [44–46]

| Estimator | Valid attempts | Group A, 4,270 pairs | Group B, 721 pairs |
|---|---:|---:|---:|
| Pooled training rate | 1/1 | 0.022906 | 0.012352 |
| Centre alone | 1/1 | 0.022829 | 0.012331 |
| Prefix frequency alone | 1/1 | 0.022872 | 0.012212 |
| Centre × frequency | 1/1 | **0.022827** | **0.012170** |
| Mean of cell rates | 1/1 | 0.022893 | 0.012365 |
| Linear fit | 1/1 | 0.022856 | 0.012221 |
| PySR | 3/3 | 0.022859 | 0.012230 |
| Operon | 3/3 | 0.022872 | 0.012221 |
| AI Feynman 2.0 | 0/3 | unavailable | unavailable |

**What is in the six cells?** The fitted rates below use the 2,200 training windows only. The left word’s frequency is measured before the entire window. A never-seen word belongs to the lowest band.

| Prefix relative frequency | At the return of sound | At the six surrounding positions |
|---|---:|---:|
| Below 0.1% | 10/603 (1.66%) | 19/3,691 (0.51%) |
| 0.1% to below 1% | 32/948 (3.38%) | 46/5,498 (0.84%) |
| At least 1% | 60/649 (9.24%) | 102/4,011 (2.54%) |

All three training bands had higher rates at the centre. This descriptive pattern is conditioned on complete and isolated windows. The table pools durations and treats the six off-centre positions alike.

**Why retain all seeds?** One Operon run reached 0.012128 in B, below the table, but scored 0.022911 in A. No symbolic method met the rule in both groups. Each scheduled AI Feynman run reported a missing file. Those runs provide no loss. The comparison used a 240 s limit per fit, distinct native budgets and no post hoc clipping. The three methods received the same occupied training cells with equal weight per cell. The simple count-based estimates and Brier scores weight individual pairs. This evaluates complete procedures and cannot isolate search efficiency.

**What did the retries recover?** In a [separate engineering check](../data/phase1/acoustic_diagnostic.json), each of the three AI Feynman fits returned `sqrt(0)`. A constant zero prediction assigns a squared loss of one to each repeat and zero to every other pair. Its losses therefore equal the two repeat fractions, 100/4,270 (0.023419) and 9/721 (0.012483). The modified fitter completed the searches but captured no dependence on position, duration or frequency. These retries do not replace the original attempts.

**How the sample changed.** We required an isolated audio marker with three other pair positions on each side in a single speaker run. Windows share no words. Six connected groups (16 meetings) supplied 2,200 eight-word windows. The two held groups supplied 610 windows in nine meetings and 103 in one meeting. All 63 combinations of offset, duration band and prefix frequency band occurred in all splits. Prefix counts exclude the whole window. The raw repeat rate in these selected windows differs from the M2-centred contrast, which uses all mixed runs. The inputs are coarse bins and the timing of the marker is already known.

At the central pair we observed 102/2,200, 28/610 and 3/103 repeats in training, A and B. Elsewhere the counts were 167/13,200, 72/3,660 and 6/618. Group B contains nine matches in total. These comparisons are exploratory, with prior aggregate exposure and two unequal held groups. The result justifies retaining the table as a control. It supplies no evidence that duration is irrelevant, no validated formula and no solver ranking.

**Next test.** Separate audio-only, transcript-only, coincident and unmarked pairs on the same eligible runs. Predeclare how to handle sparse overlap and compare timing within the same speaker, prefix frequency and opportunity set. A speaker-specific audio channel can then test how much the result depends on other voices in the mix.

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
26. EquationRadar. [Frozen position protocol](../docs/speech-pilot.md) and [scheduled fits](../data/phase1/position_design.json). See Unit and information available and Endpoints and interpretation.
27. EquationRadar. [Fit commitments](../data/phase1/position_fit_seal.json) and [all attempted fits with outcomes](../data/phase1/position_trials.jsonl). The [scorer](../scripts/score_positions.py) uses a second [formula and loss calculation](../scripts/position_reference.py).
28. EquationRadar. [Paired comparison](../data/phase1/position_summary.json), [scores by attempt](../data/phase1/position-scores.csv) and [group profiles](../data/phase1/position-summary.csv). See the control rates, within-method contrasts and the differences when adding crossings.
29. EquationRadar. [Squared-error decomposition](../proofs/PositionLoss.lean). See `profile_decomposition` and `perfect_mean_with_nonzero_loss`.
30. Cranmer, M. et al. [PySR](https://github.com/astroautomata/PySR) 1.5.9 with [SymbolicRegression.jl](https://github.com/astroautomata/SymbolicRegression.jl) 1.11.3 on Julia 1.11.9. [Native settings](../bench_harness/native_fit.py).
31. Udrescu, S.-M. et al. [AI Feynman 2.0: Pareto-optimal symbolic regression exploiting graph modularity](https://proceedings.neurips.cc/paper/2020/hash/33a854e247155d590883b93bca53848a-Abstract.html). *Adv. Neural Inf. Process. Syst.* **33** (2020). [Implementation](https://github.com/SJ001/AI-Feynman/tree/a05bc4a5be23d6eb3e1d0b2f7eb1ab5b78a920ad) 2.0.7.
32. Burlacu, B., Kronberger, G. & Kommenda, M. [Operon C++: An Efficient Genetic Programming Framework for Symbolic Regression](https://doi.org/10.1145/3377929.3398099). *GECCO Companion* (2020). [Operon](https://github.com/heal-research/operon) via pyoperon 0.6.2.
33. EquationRadar. [Elapsed-clock comparison](../data/phase1/position_clock_check.json), [pinned source diagnostic](../data/phase1/position_epoch_check.json), [isolated trainer check](../data/phase1/position_trainer_probe.json) and [reproduction limits](equation-evaluation-scales.provenance.md#separate-recordings-for-fitting-and-comparison).
34. EquationRadar. [Post hoc error contributions](../data/phase1/position_support.json), [computation](../scripts/position_support.py) and [synthetic controls](../tests/test_position_support.py). Each feature’s limits come from the same 460 fitting rows.
35. EquationRadar. [Partition of a paired change in squared error](../proofs/PositionPartition.lean). See `pooled_mse_difference` and the three-row witness.
36. AMI Consortium. [Manual annotations v1.6.2](https://groups.inf.ed.ac.uk/ami/download/), [meeting types](https://groups.inf.ed.ac.uk/ami/corpus/meetingids.shtml), [transcription process](https://groups.inf.ed.ac.uk/ami/corpus/transcription.shtml) and [licence](https://groups.inf.ed.ac.uk/ami/corpus/license.shtml). Aggregate derivatives credit the AMI Consortium under CC BY 4.0.
37. EquationRadar. [AMI local alignment protocol](../docs/alignment-protocol.md) and [file manifest](../data/phase1/alignment_design.json).
38. EquationRadar. [Full aggregate estimates and audit counts](../data/phase1/alignment.json), [seven offsets](../data/phase1/alignment-offsets.csv) and [replay](equation-evaluation-scales.provenance.md#ami-local-alignment).
39. EquationRadar. [Lean identities for within-run alignment](../proofs/LocalAlignment.lean), [measurement](../bench_harness/local_alignment.py) and [independent arithmetic](../scripts/alignment_reference.py).
40. AMI Consortium. [Audio and video signals](https://groups.inf.ed.ac.uk/ami/corpus/signals.shtml), [CC BY 4.0 terms](https://groups.inf.ed.ac.uk/ami/corpus/license.shtml) and [versioned mirror of continuous Mix-Headset recordings](https://huggingface.co/datasets/ggfox00000/dia-AMICorpus-all/tree/a249db53de253a3a0a864c93a51d613159dfec7c). The manifest identifies each WAV used to derive the aggregate results.
41. EquationRadar. [Frozen random-order and acoustic comparisons](../docs/conditional.md), [input and code manifest](../data/phase1/conditional_design.json), [analysis](../scripts/conditional.py) and [frame energy](../bench_harness/ami_energy.py).
42. EquationRadar. [Monte Carlo results and marker support](../data/phase1/conditional.json) and [curves with pointwise simulation ranges](../data/phase1/conditional-curves.csv).
43. EquationRadar. [Uniform labelled choices](../proofs/ConditionalDraw.lean), [exhaustive controls](../tests/test_m2_sampler.py), [frame-energy comparisons](../proofs/FramePower.lean) and [test controls](../tests/test_conditional.py).
44. EquationRadar. [Isolated-window study](../docs/peak-study.md), [selection code](../scripts/peak_cells.py) and [pilot manifest](../data/phase1/peak_design.json).
45. EquationRadar. [Cell counts, formulas, outcomes and predictions](../data/phase1/peak_results.json) and [solver adapter](../scripts/acoustic_fit.py). Solver references appear in the earlier position study.
46. EquationRadar. [Brier decomposition](../proofs/CellLoss.lean), [decision code](../scripts/peak_score.py), [independent score replay](../scripts/verify_peak.py) and [execution notes](equation-evaluation-scales.provenance.md#calibration-and-sound).
47. EquationRadar. [Joint protocol](../docs/joint-boundary.md), [sealed rules](../data/phase1/joint_design.json) and [partition proof](../proofs/JointBoundary.lean).
48. EquationRadar. [Four-way results](../data/phase1/joint.json), [measurement](../scripts/joint_boundary.py) and [independent reconstruction](../scripts/joint_reference.py).
49. [OpenSLR 16, AMI headset recordings](https://openslr.org/16/). The AMI manual archive v1.6.2 supplies the channel mapping in corpusResources/meetings.xml. [AMI signal documentation](https://groups.inf.ed.ac.uk/ami/corpus/signals.shtml)
50. EquationRadar. [Channel design](../data/phase1/headset_design.json), [assignment results](../data/phase1/headset.json) and [computation](../scripts/headset_probe.py).
51. EquationRadar. [Channel transfer protocol](../docs/channel-transfer.md), [input manifest](../data/phase1/transfer_design.json) and [rotation identities](../proofs/ChannelTransfer.lean).
52. EquationRadar. [All assignments and support](../data/phase1/transfer.json), [waveform calculation](../bench_harness/channel_overlap.py) and [independent checks](equation-evaluation-scales.provenance.md#channel-transfer).
53. [AMI individual headset recordings](https://groups.inf.ed.ac.uk/ami/download/) and [signal documentation](https://groups.inf.ed.ac.uk/ami/corpus/signals.shtml). [OpenSLR 16](https://openslr.org/16/) supplied the Edinburgh archive mirror.
