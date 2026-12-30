# Do the two boundary contributions survive speaker conditioning?

**Question.** The [original prediction](zipf-protocol.md) failed. Relative to orders with fixed counts and first positions (M1), adjacent matches were less frequent within units and more frequent across units in both sets. Would that descriptive pattern survive if speakers retained their own word inventories? This post-audit sensitivity analysis, M2, cannot reverse the primary decision. Both sets' aggregate M1 results have been seen.

## One change to the reference

Use the [same transcript edition, extraction and case-sensitive word unigrams](sbc-transcription.md), 46 recordings from Parts 1–3 and 14 from Part 4. An opportunity is an adjacent pair within a recording, including transitions between speakers. M2 keeps all the following fixed.

* The first position of each word in the recording and thus the full vocabulary growth curve.
* The observed sequence of transcript speaker codes and the number of uses of each word by each code in that recording. Codes are local and may combine people.
* The grouping of positions into main tiers and the [two boundary descriptions](boundary-bounds.md). Neither the within-tier counts of individual words nor each code's first use of a word is fixed.

Every compatible distinct word order has equal weight. The six-position example `AABABB` and `AABBBA` with codes `112212` has identical inputs and two or three matches. M1 permits three orders with mean 7/3 matches. M2 permits two with mean 5/2. Pinning each code's local first use would leave only one of the two. See the [Lean calculations](../proofs/SpeakerOrder.lean) for this witness and the moment identities. The proof covers finite and algebraic claims. The implementation and conditional sampling argument are checked separately.

### Forward and reverse calculations

At the global debut of a word reserve that copy, then release its remaining counts $r_s$ into pools for codes $s$. At a free position draw uniformly without replacement from the designated pool. Its size $B_s$ is deterministic because the debut and speaker schedules are fixed. Each labelled draw path therefore has weight $1/\prod B_s$ over the free positions. Each distinct order has $\prod_{w,s}r_{ws}!$ labelled paths, giving uniform orders and a computable count. Report the sum of log₂ order counts divided by total words, separately for M1 and M2.

If the right position is a debut, the match probability is zero. If only the left is a debut, the probability is $r_t/B_t$ for the next code $t$. For two free slots use the following expectations over the current pools.

* Same code. Divide the expected ordered equal-copy count $S_s=E[\sum_w n_{ws}(n_{ws}-1)]$ by $B_s(B_s-1)$. A draw from that pool multiplies $S_s$ by $(B_s-2)/B_s$ for $B_s\geq 2$. A pool of size one has zero pairs.
* Different codes. Divide $C_{st}=E[\sum_w n_{ws}n_{wt}]$ by $B_sB_t$. Drawing from $s$ multiplies $C_{st}$ by $(B_s-1)/B_s$.
* A new type adds $r_s(r_s-1)$ to the first moment above and $r_sr_t$ to the second. No earlier copy of this type is in either pool.

Independently, [place later debuts first](../scripts/speaker_reference.py). Each word has a known number of available later free slots for each code, since slots used by later releases are eligible for earlier ones. The product of binomial placement counts gives the number of distinct orders. The probability of a match sums contributions from both slots taking the current type and both surviving to earlier types. Use sampling without replacement within a code and a product across codes. This route never uses the forward moments.

## Variation before effect sizes

First produce only a [support inventory](../scripts/speaker_pairs.py). For each code inspect successive pairs of its non-debut positions. A swap of distinct words is admissible when the later word has already made its global debut before the earlier slot. Count distinct adjacent locations whose equality flips and whole recordings with at least one swap that increases or decreases the **sum** of matches on each side of each boundary rule. Changes at two locations can cancel. This restricted family gives lower bounds, not the complete accessible set.

Require at least two recordings with an increase and two with a decrease for each side, rule and set. The same recording may witness both directions. This criterion guarantees a witness remains in either direction after any one recording is omitted. It does not guarantee power. Do not use the recording with a reversed mark to certify segment variability. Retain all of its pairs in estimation. If any required certificate is missing, report insufficient variation for the affected set and withhold the joint interpretation.

## Prespecified observations and decisions

Sum observed indicators minus their conditional probabilities. Divide both within and across contributions by **all eligible pairs in the same set**, then multiply by 10,000. Report opposite, coupled endpoints under all possible subdivisions of every tier of the one affected recording. No mark repair, invented duration, deletion or independent subtraction of uncertain intervals is allowed. Preserve the original stopped strict analysis. Keep the tier and segment descriptions separate.

For a set to preserve the pattern, the largest within residual must be below −10⁻⁸ matches and the smallest combined across residual above +10⁻⁸ matches, under **both** rules. An opposite sign throughout a component's range contradicts the pattern. Label full reversal only if both signs reverse under both definitions. An interval touching the tolerance is unresolved unless another component already contradicts the pattern. Require both sets for a joint statement. Report separately whether every single-recording omission preserves both signs, using the largest per-rate tolerance across omissions. This describes signs and has no significance threshold.

Report the total M2 residual and the paired change from M1, $10^4\sum_i(p_{1i}-p_{2i})/N$. Use 10,000 matched whole-recording bootstrap draws per set, PCG64 seeds 301201 and 301202, linear percentiles 0.0125 and 0.9875. Recompute the denominator on each draw. Keep the original 97.5% convention for comparison. The new exploratory intervals have no simultaneous coverage guarantee. Repeated speakers and shared contexts can limit exchangeability. Boundary envelopes describe missing information, not sampling error. A retained sign motivates independent testing in human speech. It cannot show intent, a causal speaker effect or a unique mechanism.

## Verification and stopping rules

Before measurement replay [finite enumeration](../scripts/verify_speaker.py) on binary words and codes through length seven, three words and three codes at five, and three words and two codes at six. Match every exact rational probability and integer count, including singletons. Require binary64 error below 10⁻¹⁰ per pair and 10⁻⁸ for log₂ counts, and reverse Decimal error below 10⁻²⁴ in the finite suites. Reject omitted speaker constraints, extra local debuts, swapped endpoints and samples where movable indicators cancel in a fixed total.

For the real input, independently reconstruct segment membership, counts and positions, replay the entire M1 boundary summary, compare every M2 probability to reverse placement at 28 and 50 digits, require precision drift below 10⁻¹⁸ and forward error below 10⁻¹⁰. Require agreement to 10⁻⁸ in cell totals, log₂ counts, extremal endpoints and omitted contributions. Recheck the M1 bootstrap and both new quantiles by multiplicities. Stop on any disagreement, changed input, quality inventory, runtime, denominator or budget. Each source pass has one CPU process, a 900 s limit and a 4 GiB peak working-set limit. Store only the two groups' aggregates and digests publicly. The [position comparison](speech-pilot.md) is secondary and cannot modify this decision.
