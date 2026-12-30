# What can still be learned with one inconsistent time mark?

**Z1-H · 30 December 2026 · Sensitivity analysis after source inspection**

## Why the strict comparison stopped

The [original boundary rule](boundary-protocol.md) required ordered endpoints within every mark. The [frozen analysis](https://github.com/Computational-social-science/EquationRadar/commit/e3512f6acee001fbc7c0d610f52f39a1000cf37b) stopped at that check before writing a group result. A count of the source marks found the following. This audit uses mark syntax, with no calculation of repeat outcomes.

| Set | Recordings | Media marks | End before start | Recordings affected | Zero duration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parts 1–3 | 46 | 53,400 | 1 | 1 | 24 |
| Part 4 | 14 | 16,585 | 0 | 0 | 0 |

The strict comparison of both sets is **unavailable**. A zero-duration mark is valid under the frozen rule. No text or time was corrected. The [whole-recording comparison](../data/phase1/speech.json) remains intact.

## Narrower question

Can uncertainty in the affected recording alone reverse the deficit within a unit? We specify this calculation after observing the quality failure and the earlier main-tier results, before obtaining aggregate repeat outcomes for the finer units. Both sets have been seen. Neither supplies a new confirmatory test.

Preserve the two original sets, every word and adjacent pair, and each position's conditional M1 match probability in the [word-order study](zipf-protocol.md). For recordings with ordered endpoints use the [original segmentation](boundary-protocol.md#two-definitions). For a recording with any reversed mark, **treat every finer boundary within every main tier of that recording as unknown**. Do not use the location or size of the defect to choose the edges. The original main tiers and speaker codes remain fixed. For each adjacent pair within one of those tiers either retain it within one segment or cut between the words. All pairs already across tiers stay across tiers. No recording may be removed to create a point estimate.

This deliberately wide set includes all subdivisions of the existing tier sequences. Some subdivisions may be physically implausible. We make no assumption that a marked time is the actual start or end of a word. Errors in other recordings or in the lexical view are outside this calculation.

## Bounds and decision

For adjacent pair $j$ write $w_j=y_j-p_j$, where $y_j$ is the indicator of equal words and $p_j$ is its M1 probability. Let $F$ be the sum of within-segment weights in recordings with valid marks. Let $U$ be all within-tier edges of affected recordings. For any subset $K$ retained within segments, the residual is $F+\sum_{j\in K} w_j$. Its limits are

$$
L=F+\sum_{j\in U}\min(0,w_j), \qquad H=F+\sum_{j\in U}\max(0,w_j).
$$

One can cut any subset of edges of an ordered path. Keeping all negative contributions attains $L$ and keeping all positive contributions attains $H$. Negative terms can only come from nonmatches. Positive terms can only come from matches. The [formal check](../proofs/BoundaryBounds.lean) covers this sum after clearing positive denominators. Endpoints describe extrema. A finite sequence need not realize every value in between.

If the total residual is $T$ and its speaker-code-change component is $C$, the across range is $[T-H,T-L]$. The across range for unchanged codes is $[T-C-H,T-C-L]$. Endpoints move together in opposite directions. No sum of independently chosen extremes describes a valid subdivision. Scale by $10^4/N$ with **all** eligible adjacent pairs in that recording set as $N$. With no affected recording, both limits equal the directly measured value.

- In each set the original within residual must be below $-10^{-8}$ matches. The deficit is robust to these unknown boundaries only if $H<-10^{-8}$. A lower endpoint $L>10^{-8}$ means every allowed subdivision reverses the sign. Otherwise report the sign as unresolved, including at either threshold. An unresolved range cannot establish that all its possibilities correspond to feasible physical times. A claim across sets requires the same outcome in both.
- Check that some eligible within-segment pairs and some reclassified pairs are established by valid recordings. Stop on broken alignment or coverage. With no such evidence report an unresolved comparison.
- Recompute the envelope after omitting each recording in turn. Divide by the remaining set's full pair count. Report the minimum lower and maximum upper limit for within and across contributions under each rule. Withhold these ranges if any omission lacks known within-segment or reclassified pairs, or has zero total pairs. This checks influence. It does not alter eligibility, choose exclusions, supply confidence intervals or replace the original test.
- Never display a midpoint as a measurement. Publish no exact timed partition in an affected set. Report exact categories where the common protocol fully applies. Interpret signs descriptively. The analysis cannot establish how speakers plan their words or assign causes to repetitions.

## Validation before using finer repeat outcomes

Replay the strict checks and require the specific reversed-endpoint error. Check the raw mark counts above, the previous input digests and all original tier-level denominators, match counts and expectations. Stop on any new input discrepancy. Use the [frozen forward and reverse calculations](boundary-protocol.md#checks-before-access-to-the-new-partition) for each unaffected recording. In an affected recording use the forward M1 probabilities, grouping within-tier edges by observed equality. Independently compute the same contributions with [backward substitution](../scripts/uncertain_reference.py). The same decimal precision checks and tolerances apply. Recheck group endpoints and all omission extrema with [50-digit subtraction of recording totals](../scripts/verify_boundary_extrema.py). Require absolute differences below $10^{-8}$ matches for group endpoints and $10^{-8}$ per 10,000 for the omission extrema. Neither path infers an absent time.

On constructed data, compare both endpoints with all possible cut masks. Reject the false assumption that an unknown weight is zero, and test preservation, reversal, ambiguity and equality at the decision boundary. A failure blocks measurement. Use the earlier single-process limits of 900 s and 4 GiB, original runtime, separate manifest and a non-overwriting [runner](../scripts/measure_bounds.py). Store group-level summaries only. The amended question remains separate from the failed strict comparison.
