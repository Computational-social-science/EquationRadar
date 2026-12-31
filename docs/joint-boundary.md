# Do both repetition peaks depend on the same word pairs?

**AMI-joint-1 · 31 December 2026.** The earlier marginal peaks and overlap of 464 pairs were known. This is a follow-up on the same 26 natural meetings and eight connected components. The 112 task meetings lack matching waveforms in this study. Reserve a new population for confirmation.

## Primary comparison

If the excess is confined to pairs marked by both methods, neither exclusive class should retain an excess over unmarked pairs. Use every eligible adjacent pair of case-sensitive word unigrams within a run of one speaker, including runs with constant marks. The right word can have a transcript segment change, an aligned 150 ms sound resumption, both or neither. Apply the [locked timing rules](conditional.md) to the whole meeting before filtering by speaker. Keep sparse cells.

For meeting m and cell c, R(m,c) = 10,000 × (repeat count − sum of M2 pair probabilities) / pair count. M2 fixes speaker slots, each speaker's word counts and each word's first position. Test sound only minus neither and transcript only minus neither (positive tails), and sound only minus transcript only (two-sided absolute statistic). Take each difference within meetings on common nonempty support. Average within each connected component and take the median over components. An unsupported meeting contributes no value to that comparison. A missing component precludes a test. The shared cell is descriptive. Report raw risks separately. The earlier timing study used mixed runs and different weights. Its peaks cannot be subtracted to recover this comparison.

Use the prior 1,999 M2 draws, seeds and plus-one tails at one fixed position. Require all eight components, a plus-one tail and one-sided 95% simulation upper bound below 0.05/3 (Bonferroni), and the same direction and criteria after excluding EN2005a and EN2006a. Report leave-one-component-out ranges as sensitivity, not confidence intervals. The one-second delay moves only the acoustic marker and cannot rescue a failed test. An unresolved contrast cannot establish equivalence. M2 tests random order under constraints, not equality under arbitrary structured speech. No causal conclusion follows.

## Channel specificity

Use EN2001a, first in the [OpenSLR 16 headset archive](https://openslr.org/16/), by archive order before inspecting outcomes. Verify all five channel mappings in the manual metadata and common frame lengths. Detect events independently on each full track, map to all word starts before selecting the right speaker's microphone, and cross its marks with transcript and mixed marks separately. Rotate channel assignments by each nonzero cyclic shift. Retain every rotation. Report each marked-minus-unmarked R difference and the mix value. Only if the designated channel exceeds every rotation will we pursue a channel-specific interpretation for this meeting. No significance claim, replacement meetings or pooling of rotations. Cross-talk remains possible. The participants are unchanged.

## Acceptance

Check [partition and cancellation](../proofs/JointBoundary.lean) and planted, corrupt and unsupported inputs first. Require the prior marker marginals, an alternative reconstruction of all observed cells and contrasts (exact counts, absolute tolerance 1e−7 for expectations and contrasts), and deterministic replay. The reference shares inputs, group definitions and the estimand. It separately reads XML, detects PCM events, maps times and computes reverse-placement M2 expectations. It does not certify the generator.

Use the [pinned inputs and environment](conditional.md), one compute thread, 4 GiB and 900 s per main pass. The previous 138-meeting pass took about 85 s. Cap the headset prefix at 160 consumed 4 MiB chunks plus eight in flight and 1,200 s. Keep audio local. Stop on input drift, control failure or budget exhaustion. Use freeze then write with fresh output paths for new runs. Keep the published joint design in place for the headset check.

    research-lean lean proofs/JointBoundary.lean
    python -B -m unittest discover -s tests -p "test_joint*.py"
    python -B -m scripts.joint_boundary check MANUAL_ZIP AUDIO data/phase1/joint_design.json data/phase1/joint.json
    python -B -m scripts.joint_reference MANUAL_ZIP AUDIO data/phase1/joint.json
    python -B -m scripts.headset_prefix
    python -B -m unittest discover -s tests -p test_headset_probe.py
    python -B -m scripts.headset_probe check MANUAL_ZIP AUDIO local/validation/headset-01 data/phase1/headset_design.json data/phase1/headset.json
