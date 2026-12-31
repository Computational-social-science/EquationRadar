# Do adjacent repetitions align with transcript breaks?

**AMI local alignment · 31 December 2026 · prospective project protocol.** The [Santa Barbara observation](../outputs/equation-evaluation-scales.md#does-the-position-of-a-boundary-matter) motivated this directional question. A high share of excess repeats at same-code crossings can arise if breaks merely fall in runs that contain many repeats. We test whether a break picks out a particular pair *within* a run. No AMI repeat measurements informed these rules. Metadata, time fields and pointers were inspected. This commit is a project timestamp, with no third-party registration.

## Sampling and transfer

Use the [AMI manual archive](https://groups.inf.ed.ac.uk/ami/AMICorpusAnnotations/ami_public_manual_1.6.2.zip) listed as 1.6.2 on the [download page](https://groups.inf.ed.ac.uk/ami/download/). The internal manual README uses a different release label. The [manifest](../data/phase1/alignment_design.json) pins the bytes. Credit the AMI Consortium under [CC BY 4.0](https://groups.inf.ed.ac.uk/ami/corpus/license.shtml). Release aggregate derivatives only. No audio, inferred speaker identities, generated language or dialogue-act labels enter.

[Meeting IDs](https://groups.inf.ed.ac.uk/ami/corpus/meetingids.shtml) define 26 natural meetings (N), 138 design meetings (S) and seven excluded special recordings (B). Link by shared participant tag or the same six-character series, taking connected components. Natural group sizes are 1, 1, 1, 2, 4, 4, 4 and 9. Eleven tags span panels. Exclude the seven overlapping task series in full (26 meetings), leaving 28 groups of four for transfer. No pooling. Disjoint tags cannot rule out undocumented overlap or shared recording conditions. This is a separate corpus with different conventions. No assertion of disjoint individuals across archives.

## Measurement

Use linked, timed, nonpunctuation, nontruncated word elements. Apply the [existing lexical splitter](../bench_harness/sbc_words.py) to NFC text, keeping case. Exclude nonwords and empty splits. Four unlinked nonpunctuation elements are unavailable. Fail on missing times in an otherwise eligible word or ambiguous pointers. Use [transcript word starts](https://groups.inf.ed.ac.uk/ami/corpus/transcription.shtml), then channel, XML ordinal and piece index. Keep overlaps in start order. Count same-channel breaks with tied endpoint times or endpoints tied with another channel, overlapping adjacent word intervals and re-entry into a previously encountered segment. End times do not determine order. A segment is an annotation unit ([manual, p. 7](https://groups.inf.ed.ac.uk/ami/corpus/Guidelines/speech-transcription-manual.v1.1.pdf#page=8)). Ordering is a convention for overlapping speech.

Compute M2 on the entire meeting, conditional on first positions, speaker slots and speaker-specific counts under uniform compatible word order. In each maximal uninterrupted run of the same channel, use only existing adjacent pairs. Let b mark a change in segment identifier and e be the immediate exact-match indicator minus the M2 probability. In a run with n pairs and B breaks,

    C = sum_j (b_j − B/n) e_j
    W = B(n − B)/n
    D_meeting = 10,000 × sum_runs C / sum_runs W

C subtracts the all-rotation average of the marked residual sum. For mixed runs it equals W times the difference of the marked and unmarked residual means ([Lean identities](../proofs/LocalAlignment.lean)). Rotations move only labels. No synthetic end-to-start pair is formed. This is a descriptive contrast, with no assumption that rotations are exchangeable. One-word runs have no pairs. Unmixed runs have zero weight. Keep all mixed runs, even those with residual range at most 1e−10. Report support, total W, maximum within-meeting run share of W and a distribution of meeting weights. D is in excess repeats per 10,000 pairs.

## Decision before measurement

Average D equally across meetings within each fixed component. Take the median of those means. Every meeting needs positive W and every group needs some nonflat mixed support. Otherwise withhold the positive decision and disclose missing support. Count means strictly above 1e−8, retaining all other signs in the denominator. The upper binomial tail under independent fair signs must be at most 0.05 and every leave-one-group median must exceed 1e−8. This requires at least 7/8 natural groups and 19/28 task groups. Show the corresponding one-sided lower order statistics (second and tenth smallest), with nominal coverage 1 minus the tail at each cutoff. Sign inference requires independent signs with null positive probability at most half. Interpreting a bound for a population median also requires comparable independent sampling with a common median. For this fixed heterogeneous inventory these are conditional benchmarks.

Evaluate natural meetings first. Only a pass opens a formal transfer decision. Always report both panels and all checks. A miss leaves positive alignment unresolved. A pass supports a local association for this annotation and comparator. It cannot identify intent, a causal process, a Zipf exponent or predictive performance.

## Diagnostics fixed in advance

- Move each break by −3 through +3 pair slots in its run, positive toward later positions. Short runs can alias. Zero is the sole primary offset. Also compare isolated breaks with the mean of their immediately adjacent, unmarked neighbours in the same run, without wrapping. Average differences within meetings and use the same group summary. Missing support stays visible.
- Decompose the pooled marked excess per 10,000 **breaks** into the run composition term (sum over runs of B/n times the residual sum) and sum C, both divided by total breaks. This separate denominator differs from D. Report raw and M2 contributions to D separately without assuming medians add.
- Repeat with case folding, reversed channel precedence at ties and whole segments ordered by transcriber start, channel, segment ordinal and lexical order. Recompute M2 each time. Also omit EN2005a and ES2011c (reversed segment ends), EN2006a (reversed word end), ES2008a and TS3003d (unlinked entries) while preserving component assignments. No retuning or substitute endpoints. A sign reversal limits interpretation.

## Verification and limits

Before opening outcomes run synthetic XML, compatible permutation, rotation, corrupted and missing-support checks. Compare two parsers and orderings exactly, all probabilities against a reverse Decimal reference (absolute tolerance 1e−10), integer counts exactly, all run totals aggregated per meeting to 1e−8 and Decimal 28 versus 50 digits to 1e−18 for probabilities. Check the sign calculation independently. Shared inputs and definitions make this a numerical audit. It supplies no further observations.

Use CPython 3.11.11, Unicode 14.0.0, one process, 4 GiB peak working set and 1,800 seconds per pass, checked after each meeting. Abort on discrepancies. No partial results or tuning. Run from the repository root with the source outside version control.

    python -B -m unittest discover -s tests -p "test_*alignment*.py"
    python -B -m unittest discover -s tests -p "test_ami*.py"
    research-lean lean proofs/LocalAlignment.lean
    python -B -m scripts.measure_alignment --check PATH_TO_AMI_ZIP

The original run used --freeze and then --write PATH_TO_AMI_ZIP. Both refuse replacement. Replay compares the aggregate JSON with the stored file. No stochastic search, host transfer or external model is used.
