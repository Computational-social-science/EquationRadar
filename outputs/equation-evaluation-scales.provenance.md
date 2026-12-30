# How to check the human speech result

[Study and references](equation-evaluation-scales.md) · [Frozen protocol](../docs/zipf-protocol.md) · [Recording and word rules](../docs/sbc-transcription.md) · [Machine-readable design](../data/phase1/speech_design.json)

## Release boundary

On 30 December 2026, [commit cb1b093b](https://github.com/Computational-social-science/EquationRadar/commit/cb1b093b1457e1358de928f6c2ada617e36be499) contained the design and 11 pinned files. The aggregate was absent. The recorded measurement began at 09:53:14 UTC after that commit. We had inspected the archive structure and transcription conventions. The commit documents the release sequence. It does not establish independent registration or prove that nobody had previously seen the data.

- The [UCSB CHAT archive](https://www.linguistics.ucsb.edu/sites/default/files/sitefiles/research/SBC/SBCSAE_chat.zip) has 1,358,376 bytes and SHA-256 `7a3c062fee41ad802cacf8dc3f87e4105530f474662fecd810b62178d484e30a`. Obtain it from the publisher under the applicable access terms. Keep it outside version control. The release contains no transcripts, audio or participant records.
- The design SHA-256 is `e4651a431800f655791d9e81006cd3659441ad1673eb885dd203e2af594ff5af`. It binds the parser, reference calculations, control results, proofs, word rules and statistical protocol.
- The [aggregate](../data/phase1/speech.json) SHA-256 is `a6ecdb1255720c52b0618204417520bd08a72f5b4626f49551012352435ce5d4`. Rates use all eligible pairs in each release group. Only adjacent pairs determine the verdict. The other five lags in the [table](../data/phase1/speech-lags.csv) are descriptive.

## Replay

Use a checkout with LF endings for the sealed files. Run at the repository root with Lean 4.34.1 and, for the corpus pass, CPython 3.11.11, Unicode 14.0.0 and NumPy 2.2.6. Save the original ZIP at the path below. On the project workstation, use `research-lean lean` in place of `lean` to invoke the pinned compiler. The first four checks work without the ZIP. The two corpus checks require it. The last check compares published files with the offline builder output.

```sh
lean proofs/ZipfCoordinates.lean
lean proofs/ConditionalOrder.lean
lean proofs/ObservationRisk.lean
python -B -m scripts.measure_speech --controls
python -B -m scripts.measure_speech --check local/validation/SBCSAE_chat.zip
python -B -m scripts.confirm_speech local/validation/SBCSAE_chat.zip
python -B scripts/build_digest.py --check
```

The [measurement](../scripts/measure_speech.py) used one CPU process. The source pass took 1.750 s with a peak working set of 61,349,888 bytes on the Windows host, within 900 s and 4 GiB. The replay reproduced the saved aggregate. The 10,000 whole-recording draws per set use PCG64 seeds 301201 and 301202. Set totals alone cannot reconstruct the intervals.

## What was checked

- **Mathematics.** The [two orders](../proofs/ZipfCoordinates.lean), [conditional moment identities](../proofs/ConditionalOrder.lean) and [squared-loss calculation](../proofs/ObservationRisk.lean) passed Lean. An intentionally incorrect repeat count failed. These lemmas do not certify the transcript parser or the empirical inference.
- **Finite controls.** [Direct enumeration](../scripts/verify_word_order.py) checked every available lag of 9,840 strings over three symbols of lengths one through eight. Length eight contributed 6,561 reserved cases. The control that ignored first positions disagreed as required. A second calculation recovered the three prediction errors from group means.
- **Numerical agreement.** A [post-measurement check](../scripts/confirm_speech.py) used a backward expectation, resampling multiplicities and separate percentile interpolation. For the two contrasts and four endpoints the maximum absolute discrepancy was $5.898\times 10^{-13}$ per 10,000 pairs. This check shared the word reader, random draws and source. It tests arithmetic only.
- **Claim review.** Local PaperOrchestra stages covered evidence selection, drafting, citation checks, independent critical review and revision. Separate Feynman tasks checked the claims and challenged their scope. We reviewed the relevant passages of sources 4, 5 and 10–13 in the [study](equation-evaluation-scales.md#sources). For source 4 the review used the published abstract. For source 5 the exact mean uses equations (3) and (5). The upstream generation pipeline did not run. A comprehensive correction and retraction index check remains unverified.

The [offline publisher](../scripts/word_finding.py) checks the study identity, group membership, denominators and interval signs against the wording of this edition. A mismatch stops the page build so the finding can be reviewed. This display check runs after measurement and cannot exclude a recording or change a scientific verdict. [Test cases](../tests/test_word_finding.py)

## Interpretation

The reserve contains 14 distinct recordings from the same corpus as the first 46. Speakers and contexts can recur. The negative direction required by the protocol failed in Parts 1–3 and was unresolved in Part 4. The recording bootstrap describes sensitivity to sample composition. Offsetting contributions across transcript boundaries are descriptive and remain sensitive to segmentation. This study supports no causal account of speaker behaviour, general verdict on Zipf's law or validated scale across equation families.
