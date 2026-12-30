# Does the repeat deficit depend on the transcript boundary?

**Z1-H · Boundary sensitivity · 30 December 2026**

The [original protocol](zipf-protocol.md) defined a word as a retained, case-sensitive surface form. The first analysis showed fewer adjacent matches within main tiers and more across them than expected under M1. This follow-up asks whether the sign inside a unit depends on treating continuation lines as part of that unit. The original results were already known. Both recording sets have been used. This is a descriptive sensitivity check on the same observations.

## Fixed evidence

Use the same [word reader](sbc-transcription.md), source digest, ordered words, main tiers, speaker codes and two disjoint sets in the [original design](../data/phase1/speech_design.json). Keep 46 recordings from Parts 1–3 and 14 from Part 4 separate. Respect recording boundaries. The unit of omission is a recording. Match the [original aggregate](../data/phase1/speech.json) at lag one before interpreting any subdivision. All lookups refer to the [previous release](https://github.com/Computational-social-science/EquationRadar/commit/ee71cc404dd7077754fdfcb73f95384b63bd4c4d).

For each adjacent pair $j$ in a recording, let $y_j$ indicate identical retained words. Use the original conditional probability $p_j$ of such a match under uniform order with each named count and first position fixed within that recording. The reference never conditions on the boundary. No word, pair or speaker is resampled, reordered or excluded. No parameter is fitted.

## Two definitions

1. **Main tier.** A speaker line and its indented continuations form one unit, following the original analysis.
2. **Timed segment.** Within the same tier, each CHAT media mark closes the text since the previous mark or tier start. A continuation can contain its own mark. Use mark occurrences in transcript order, including when times tie, overlap or move backwards between marks. Marks with a zero duration are allowed. Empty segments contribute no words. The [CHAT manual, §9.13](https://talkbank.org/0info/manuals/CHAT.html) documents the scope of time marks. No silence threshold or alignment of individual words is inferred.

Every retained word must belong to one marked segment. Stop on an invalid mark, end before start within a mark, an unmarked retained word, or any disagreement with the original sequence of words, tiers or codes. Keep the incomplete comparison unavailable. Do not fill a missing time or change the rule after reading an outcome.

## What can move?

Assign each pair exactly once. The segment rule refines the original tier rule.

| Key | Position of the two words | Main tier rule | Timed segment rule |
| --- | --- | --- | --- |
| I | One marked segment | Within | Within |
| M | Two segments in the same tier | Within | Across, same code |
| S | Two tiers with the same speaker code | Across, same code | Across, same code |
| C | Two speaker codes | Across, code changes | Across, code changes |

For a subset $A$ use the additive residual $R(A)=\sum_{j\in A}(y_j-p_j)$. Its contribution to the recording set is $10^4 R(A)/N$, where $N$ counts **all** adjacent pairs in that set. Report each subset's pair count, observed matches and expected matches. A contribution uses a common denominator so that the components add to the total. A match rate inside the subset would use a different denominator.

The within contribution changes by $-10^4R(M)/N$. The across contribution changes by $+10^4R(M)/N$. A sign change requires comparing $R(M)$ with the original within residual. The unchanged total is an accounting identity. It cannot independently corroborate the prediction. The [Lean proof](../proofs/BoundaryRefinement.lean) treats exact weights after clearing denominators.

## Decision before measurement

- **Primary sensitivity question.** In each set separately, compare the original within residual $R(I)+R(M)$ with the refined $R(I)$. Two negative values preserve the deficit in that set. Opposite signs confine the finding to the named rule. A magnitude at or below $10^{-8}$ expected matches, no eligible pairs, no reclassified pairs or incomplete coverage leaves the comparison unresolved. A claim spanning both sets requires the same outcome in both.
- **Secondary descriptions.** Compare the original across residual $R(S)+R(C)$ with $R(M)+R(S)+R(C)$. Keep code changes visible. For both rules, omit each recording in turn and recompute the within and across contributions using all remaining pairs as denominator. Report the extrema, including reversals or an unavailable comparison. These ranges describe single-recording influence. They have no confidence level.
- **Stop.** No change to the original directional verdict, bootstrap or other lags is permitted. A persistent sign would apply to the two tested conventions in this edition. Neither rule establishes speaker intent, pause duration, conversational repair or a general mechanism. No claim about an independent corpus follows.

## Checks before access to the new partition

First check the [mathematical identities](../proofs/BoundaryRefinement.lean) with Lean 4.34.1. Run the measurement on [short constructed transcripts](../tests/fixtures/word_boundary_cases.json) with counts from exhaustive compatible orders. Include a boundary that moves matches, a no-split twin, overlapping and empty segments, missing times, and malformed durations. Compare integer counts exactly and expected matches to absolute error below $10^{-10}$. Deliberately moving a boundary back to its old category must be detected even when the total is unchanged.

The [primary calculation](../bench_harness/speech_boundaries.py) pairs the original forward match probabilities with segment identities. A [separately written calculation](../scripts/boundary_reference.py) constructs segment ends independently and checks expected counts backwards at 28 and 50 decimal digits. The two calculations share source bytes, the word definition and the frozen word view. They cannot establish that the transcription or lexical rules are correct.

Require exact agreement on eligible and observed counts for every atom in every recording. Require absolute differences below $10^{-18}$ expected matches between decimal precisions and below $10^{-8}$ between the primary and higher precision route. Require the latter tolerance when reassembling the original expected counts. Reject a changed digest, membership, denominator, nonfinite value or changed first-pass aggregate. Release anonymous set totals and diagnostics only.

Use the [sealed runner](../scripts/measure_boundaries.py) with the original CPython 3.11.11, Unicode 14.0.0 and NumPy 2.2.6. Check the controls and time a synthetic run before measuring. One process, one CPU thread, no accelerator. Stop each source pass at 900 s or 4 GiB resident memory. Preserve the first outcome and check later replays against it. No raw words, time marks or per-recording results enter the public record.

## Pre-measurement record

On 30 December 2026, the first constructed batch failed because examples labelled complete contained unmarked words. We corrected the examples and re-enumerated the compatible orders before any new corpus partition was calculated. The eligibility rule stayed fixed. Seven complete examples passed both paths, two invalid examples were rejected and five reassignments were detected. A [separate six-slot check](../tests/test_boundary_gate.py) compared both paths with direct enumeration for all 64 binary strings, including a swapped-category failure at equal total. All eight Lean dependencies inspected were limited to the standard proposition extensionality principle.

Three passes of a constructed 3,000-word recording took 0.1281 s in total on the measurement host. At the observed rate the 247,490 words would take about 3.5 s before differences in vocabulary, file reading and annotation density. This estimate sets the scale for a bounded local run. The 900 s limit remains fixed.
