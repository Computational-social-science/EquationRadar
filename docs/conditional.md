# Word order under M2 and low-energy intervals in AMI

**31 December 2026 · follow-up on known transcripts.** The [original analysis](alignment-protocol.md) found a peak at the observed transcript break. A fair-sign calculation does not derive its reference distribution from M2. This follow-up fixes the simulation and audio rules before inspecting their results. The transcripts, grouping, original peak and five flagged meetings are known. This is an internal calibration and a different measurement on the same meetings. Neither provides new participants.

## Primary comparisons

1. Under M2, can uniformly sampled word orders yield a peak at least as high **anywhere in the seven tested positions**? Analyse the 26 natural and 112 design meetings separately, retaining the original runs, labels, case, first positions and speaker-specific counts. Repeat after removing the two natural and three design meetings flagged in the original protocol. Use the original connected groups throughout.
2. In the 26 natural meetings, do breaks derived from a continuous waveform also show a positive local repetition peak? Extract low-energy intervals without using the words or segment labels, then map their ends to the retained word timeline. Keep the task meetings as a transcript transfer panel. No mixed audio was acquired for the design panel in this test.

Continue to exploratory equation search for a common peak only if **each** primary measurement passes on the full panel and on its specified exclusions. Each needs all meetings to have mixed support, a positive observed centre at least as high as its six neighbours, a one-sided plus-one tail at most 0.05 and an upper 95% Monte Carlo limit below 0.05. Failure to clear a gate leaves the corresponding positive claim open. The common claim requires all comparisons. No backup endpoint or noise threshold can substitute for one that fails.

## Full-order null

At a first occurrence emit the fixed word and release all remaining labelled copies into their speakers' pools. Else draw uniformly from the current speaker's eligible copies and remove the selected copy. Pool size depends only on the scheduled releases and past free slots. Every legal labelled path has the same product probability. Permuting labels within each free word-by-speaker class gives the same number of paths for every compatible word order. See the [conditional Lean argument](../proofs/ConditionalDraw.lean) and [small exact enumerations](../tests/test_m2_sampler.py). The pseudorandom generator is a numerical implementation of those uniform choices.

Generate 1,999 complete orders per meeting with NumPy PCG64, seeded by the integer sequence 2026123101 followed by the meeting key's ASCII byte values. Combine equal draw indices across meetings. Share draws across indicators and exclusions. Recompute each 7-position profile using the original weighted, M2-centred contrast, meeting means within component and median across components. M2 expectations are fixed under these constraints. The relevant statistic is the observed centre against the maximum over seven offsets of each draw. Include ties within 1e−8. For b exceedances report (1+b)/2,000 and the exact one-sided Clopper–Pearson 95% upper bound on the simulation probability. The latter measures Monte Carlo uncertainty only. Secondary diagnostics use the centre alone, the number of positive groups, and pointwise 2.5%, 50%, 97.5% null quantiles. No inference of equivalence from a large tail. This design does not correct for the prior choice of study question.

## Waveform marker

Use the [AMI Consortium](https://groups.inf.ed.ac.uk/ami/corpus/signals.shtml) continuous Mix-Headset WAVs from a [versioned mirror](https://huggingface.co/datasets/ggfox00000/dia-AMICorpus-all/tree/a249db53de253a3a0a864c93a51d613159dfec7c), with the 26 SHA-256 values in the [manifest](../data/phase1/conditional_design.json). Keep the original audio private to the local analysis. Credit AMI under [CC BY 4.0](https://groups.inf.ed.ac.uk/ami/corpus/license.shtml). The mirror file hashes verify received bytes against that release. The original server did not supply a second set of waveforms. The manual annotations and source version remain fixed by the first protocol.

For each 16 kHz mono 16-bit recording, sum squared PCM samples over consecutive 10 ms frames, dropping the final partial frame. Define low energy at or below the within-meeting 20th percentile (lower order statistic). After some prior above-threshold activity, detect at least 150 ms of uninterrupted low energy followed by at least 30 ms above threshold. Refer the event to the first frame of that rise. The [gain identity](../proofs/FramePower.lean) concerns exact uniform integer scaling without clipping. It offers no guarantee of speech detection.

Associate the event with the nearest retained word start within 100 ms, rounding word times to microseconds. Break ties by earliest position. Multiple assignments to one start give one flag. Discard events at the first word or at a change in speaker code. No label depends on whether the pair matches. Score the remaining flags exactly like transcript boundaries. Report marker counts, overlap with transcript breaks and alternative 100 ms and 200 ms quiet requirements. Delay every detected rise by one second as a timing control. Use the same matching tolerance and no wrapping of the waveform. These diagnostics cannot rescue the primary comparison.

A mixed microphone signal measures low energy across the room. Background noise or other speakers can hide a pause. Word starts still come from forced alignment, so independent extraction does not make the time mapping independent. The acoustic and transcript labels answer related but distinct questions. No inference of intention or causality follows.

## Execution and checks

Use one process with single-threaded BLAS, CPython 3.11.11, NumPy 2.2.6, SciPy 1.15.3, 4 GiB peak working set and 1,800 s per pass. A synthetic 999 by 10,000 sampler fixture took 0.288 s. Linear scaling to 812,794 words and 1,999 draws gives approximately 47 s for sampling alone. Reserve additional time for I/O, energy, matrix scores and independent scalar checks. Stop on a reference or budget failure. Do not add draws after inspection.

Before execution verify both Lean files, enumerate synthetic order paths, test known onsets and deliberate failures, and check the maximum statistic against a constructed off-centre peak. During measurement check the first and last draws against the speaker counts and first positions, compare matrix scores for the observation and first draw with scalar arithmetic at 1e−8, and reproduce all archived transcript offsets and component means within 1e−8. The sampler and scalar score share data and definitions. Deterministic replay is a separate check.

Place each verified WAV in AUDIO as its meeting key followed by .wav, for example EN2001a.wav. Obtain the original manual ZIP from the first protocol. Replay from the repository root.

    python -B -m unittest discover -s tests -p test_m2_sampler.py
    python -B -m unittest discover -s tests -p test_ami_energy.py
    python -B -m unittest discover -s tests -p test_conditional.py
    research-lean lean proofs/ConditionalDraw.lean
    research-lean lean proofs/FramePower.lean
    python -B -m scripts.conditional check MANUAL_ZIP AUDIO

The original actions freeze and write each create one file and refuse replacement.
