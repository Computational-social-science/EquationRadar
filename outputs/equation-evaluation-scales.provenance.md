# How to check the human speech result

[Study and references](equation-evaluation-scales.md) · [Frozen protocol](../docs/zipf-protocol.md) · [Recording and word rules](../docs/sbc-transcription.md) · [Machine-readable design](../data/phase1/speech_design.json)

## Release boundary

On 30 December 2026, [commit cb1b093b](https://github.com/Computational-social-science/EquationRadar/commit/cb1b093b1457e1358de928f6c2ada617e36be499) contained the design and 11 pinned files. The aggregate was absent. The recorded measurement began at 09:53:14 UTC after that commit. We had inspected the archive structure and transcription conventions. The commit documents the release sequence. It does not establish independent registration or prove that nobody had previously seen the data.

- The [UCSB CHAT archive](https://www.linguistics.ucsb.edu/sites/default/files/sitefiles/research/SBC/SBCSAE_chat.zip) has 1,358,376 bytes and SHA-256 `7a3c062fee41ad802cacf8dc3f87e4105530f474662fecd810b62178d484e30a`. Obtain it from the publisher under the applicable access terms. Keep it outside version control. The release contains no transcripts, audio or participant records.
- The design SHA-256 is `e4651a431800f655791d9e81006cd3659441ad1673eb885dd203e2af594ff5af`. It binds the parser, reference calculations, control results, proofs, word rules and statistical protocol.
- The [aggregate](../data/phase1/speech.json) SHA-256 is `a6ecdb1255720c52b0618204417520bd08a72f5b4626f49551012352435ce5d4`. Rates use all eligible pairs in each release group. Only adjacent pairs determine the verdict. The other five lags in the [table](../data/phase1/speech-lags.csv) are descriptive.

## Two stages of the boundary check

The [strict design](../data/phase1/boundary_design.json) was [committed first](https://github.com/Computational-social-science/EquationRadar/commit/e3512f6acee001fbc7c0d610f52f39a1000cf37b) with SHA-256 `289d9a2c9165aa8399d5b3be019549ff13a0796a12ca3a811cfc92e077f6d623`. The source pass began at 10:56:48 UTC on 30 December 2026. It stopped at a reversed time mark. The [failure rule](../docs/boundary-protocol.md) was retained. There is no strict two-set aggregate. The subsequent inventory reported one affected recording among 46 in Parts 1–3 and none among 14 in Part 4.

After that inventory we [froze a different question](https://github.com/Computational-social-science/EquationRadar/commit/3e923ddff3f9418ad64e5e6cda75623beb4d08ac) before computing any recording-set bounds. The [new design](../data/phase1/boundary_bounds_design.json) has SHA-256 `3a98e31705af724d094de35e7521f3f037fd5a03f8ace715a143f5347a62e9ea`. The calculation started at 11:13:42 UTC. It retained all 247,430 adjacent pairs in their original sets, allowing any subdivision inside each main tier of the affected recording. It never filled in a timestamp or reported an exact timed estimate for Parts 1–3. Both sets had already contributed to the original analysis.

The [bounds and diagnostics](../data/phase1/boundary_bounds.json) have SHA-256 `cb31e1374ba846c2164b39ef77b2c89eafb79e38c43a78702164bf388efaa6fb`. The one-process pass took 9.437 s and peaked at 40,861,696 bytes. Replay took 8.406 s and produced identical bytes. The [summary CSV](../data/phase1/boundary-summary.csv) reports unrounded contributions on each set’s full denominator. Within and across endpoints pair in reverse order. Omission extrema use the remaining denominator each time and may come from different omissions.

## Do speaker-specific inventories change the result?

We [locked the speaker analysis](https://github.com/Computational-social-science/EquationRadar/commit/6ed3ff594be2ae4c5271eb99b3aa2e0d55aeb798) before counting the available swaps. Its [design](../data/phase1/speaker_design.json) has SHA-256 `ca07e7498ca549af91dc1c15684ae8b78c507133c78f3be2a90abb6c140f39f8`. The support-only pass began on 30 December at 13:11:11 UTC. It took 4.985 s and peaked at 40,026,112 bytes. The [witness report](../data/phase1/speaker_support.json) has SHA-256 `87182b77592082a6f5f50eb48d960f2f75d9bc9c3cfd0e1d3e49c2245dc82050`. Under the main-tier rule, the restricted swaps changed the equality indicator at 9,139 distinct positions among 247,430. This count is a lower bound. A swap can change several indicators in opposite directions. We therefore checked the change in each side’s total directly.

We [recorded the support check and solver design](https://github.com/Computational-social-science/EquationRadar/commit/6fe6513e27ad1dd83930175d6409d073759f610a) before evaluating M2 on these recordings. The source pass began at 13:19:28 UTC. The [aggregate](../data/phase1/speaker.json) has SHA-256 `fb3ce5230410406d260a5b8a5b2d381800cbcee348cae2faca4c14d257a93eb8`. The first pass used 9.796 s and 57,462,784 bytes at peak. The second used 9.391 s and 57,081,856 bytes, with byte-identical output. Both passes used the same transcript bytes as the original study. The group totals for M1 had already been examined. The new directions and estimates are exploratory.

The [position pilot](../docs/speech-pilot.md) uses that same source pass. Its [design](../data/phase1/position_design.json) has SHA-256 `10fb94e09d4d64f83fe1569d29914cfd2536f30170b0f3c8dc4a7f0514635966`. It specifies the training and comparison split, ten bins per recording, 34 scheduled fits, the time limit and the code for the separate scoring step. Each private table is identified by a digest in the speaker aggregate. No transcript or row-level table is distributed.

### Native solver checks

We checked AI Feynman 2.0 through `aifeynman` 2.0.7. The original isolated environment lacked the Fortran runtime needed to load all seven compiled search modules. A separate project launcher supplied the verified Ubuntu 24.04 library to that process and its children. The [short synthetic checks](../data/phase1/position_controls.json) record the exact package, library and module hashes. This diagnosis leaves the native module loading of earlier, separate routing demonstrations unverified. It does not change their recorded outputs.

The two-input synthetic check with 16 zero targets returned a formula. The early three-input runs hit the short-run limit or were killed. The old harness conflated WSL exits 124 and 137. Before speech fitting we separated the two codes and assigned every job a 2,100 s ceiling. A [new synthetic three-input attempt](../data/phase1/position_long_control.json) ended with exit 124 and no expression. The host reported 1,951.328 s. The timeout runs inside WSL, whereas host Python measures elapsed time. The source of the difference is unresolved. We retain the recorded values and make no claim of equal work. These controls test execution and failure reporting. They do not measure accuracy on speech.

## Replay

Use a checkout with LF endings for the sealed files. Run at the repository root with Lean 4.34.1 and, for the corpus pass, CPython 3.11.11, Unicode 14.0.0 and NumPy 2.2.6. Save the original ZIP at the path below. On the project workstation, use `research-lean lean` in place of `lean` to invoke the pinned compiler. The proof and control checks work without the ZIP. All source checks require it. The last check compares the nine generated files with the offline builder output.

```sh
lean proofs/ZipfCoordinates.lean
lean proofs/ConditionalOrder.lean
lean proofs/ObservationRisk.lean
lean proofs/BoundaryRefinement.lean
lean proofs/BoundaryBounds.lean
lean proofs/SpeakerOrder.lean
lean proofs/PositionLoss.lean
lean proofs/BoundaryAlignment.lean
lean proofs/ProfileAlignment.lean
python -B -m unittest discover -s tests -p test_profile_alignment.py
python -B -m scripts.verify_profile_inputs
python -B -m unittest discover -s tests -p test_boundary_alignment.py
python -B -m scripts.verify_speaker --check
python -B -m scripts.fit_positions --check-design
python -B -m scripts.measure_speech --controls
python -B -m scripts.measure_boundaries --controls
python -B -m scripts.measure_bounds --controls
python -B -m scripts.measure_speech --check local/validation/SBCSAE_chat.zip
python -B -m scripts.confirm_speech local/validation/SBCSAE_chat.zip
python -B -m scripts.measure_bounds --check local/validation/SBCSAE_chat.zip
python -B -m scripts.measure_speaker --check local/validation/SBCSAE_chat.zip
python -B scripts/build_digest.py --check
```

The bounds replay requires the strict reader to raise `CHAT media mark ends before it starts` for the affected input. It also checks the frozen quality counts. Invoking `python -B -m scripts.measure_boundaries --check local/validation/SBCSAE_chat.zip` separately is expected to stop at that error. A successful strict comparison would invalidate this release.

The [measurement](../scripts/measure_speech.py) used one CPU process. The source pass took 1.750 s with a peak working set of 61,349,888 bytes on the Windows host, within 900 s and 4 GiB. The replay reproduced the saved aggregate. The 10,000 whole-recording draws per set use PCG64 seeds 301201 and 301202. Set totals alone cannot reconstruct the intervals.

## What was checked

- **Same input, opposite signs.** The [Lean proof](../proofs/ProfileAlignment.lean) covers the two local orders, including the signed identity for any constant reference within each run. An [independent test](../tests/test_profile_alignment.py) enumerated all 1,024 ten-block choices. Counts of contiguous word sequences up to length seven, match totals at lags one to six and per-bin counts of ordered word pairs labelled by code pair and crossing status agreed. Moving one mark within a run changed a labelled count without changing the bin totals. A [second implementation](../scripts/verify_profile_inputs.py) encoded each choice as 91 synthetic main tiers with valid placeholder times. The original readers returned identical position tables, boundary totals and per-pair M1 and M2 expectations. Replacing one ABAB by AABB increased the first bin by two repeats while keeping both probability sequences fixed. The ten-bit limit follows by uniform counting. No distribution over real transcripts was assumed.
- **Boundary placement.** After the speaker analysis, a [13-letter construction](../proofs/BoundaryAlignment.lean) established that the same share of excess can persist for all nine allowed placements. An [independent enumeration](../tests/test_boundary_alignment.py) searched all 8,192 binary strings and retained the 50 orders consistent with M2. Each adjacent pair’s match count agreed with Lean. All nine layouts gave +0.40 for same-code crossings. Exchanging two letters changed the range to −0.60 to +0.40. This checks a logical implication without using recordings.
- **Mathematics.** The [two orders](../proofs/ZipfCoordinates.lean), [conditional moment identities](../proofs/ConditionalOrder.lean) and [squared-loss calculation](../proofs/ObservationRisk.lean) passed Lean. An intentionally incorrect repeat count failed. These lemmas do not certify the transcript parser or the empirical inference.
- **Finite controls.** [Direct enumeration](../scripts/verify_word_order.py) checked every available lag of 9,840 strings over three symbols of lengths one through eight. Length eight contributed 6,561 reserved cases. The control that ignored first positions disagreed as required. A second calculation recovered the three prediction errors from group means.
- **Numerical agreement.** A [post-measurement check](../scripts/confirm_speech.py) used a backward expectation, resampling multiplicities and separate percentile interpolation. For the two contrasts and four endpoints the maximum absolute discrepancy was $5.898\times 10^{-13}$ per 10,000 pairs. This check shared the word reader, random draws and source. It tests arithmetic only.
- **Boundaries.** The [reclassification identities](../proofs/BoundaryRefinement.lean) and [attainable extrema](../proofs/BoundaryBounds.lean) passed Lean. Seven valid constructed transcripts passed both readers. Two malformed ones stopped and five wrong assignments were detected. [Exhaustive segmentation](../tests/test_boundary_bounds.py) covered all 32 cut masks for each of 64 six-letter binary strings. The timing audit and the repeat calculation shared the original transcript bytes and lexical rules.
- **Arithmetic of the sensitivity check.** The [forward calculation](../scripts/measure_bounds.py) and a [backward calculation](../scripts/boundary_reference.py) checked 240 cells across 60 recordings, including [separate matched and unmatched cells](../scripts/uncertain_reference.py) in the affected recording. Pair counts and observed repeats agreed exactly. The maximum difference in expected counts was $1.58\times10^{-13}$ matches. The largest drift from 28 to 50 decimal digits was $5.80\times10^{-25}$ matches. A [50-digit calculation by subtraction](../scripts/verify_boundary_extrema.py) checked both limits and omission ranges. Maximum discrepancies were $4.11\times10^{-13}$ matches and $7.66\times10^{-14}$ per 10,000 remaining pairs. These checks share inputs. They cannot validate the time marks themselves.
- **Speaker reference.** The [finite witness and algebraic identities](../proofs/SpeakerOrder.lean) passed Lean. [Exact enumeration](../scripts/verify_speaker.py) checked 127,550 coded strings and 593,268 adjacent probabilities, with 48,804 strings admitting multiple orders. On the speech data, [forward draws](../bench_harness/speaker_order.py) and [reverse placements](../scripts/speaker_reference.py) agreed on every pair to within $1.74\times10^{-16}$. The largest change between 28- and 50-digit reverse calculations was below $5.00\times10^{-29}$. The maximum discrepancies in cell totals, boundary extrema and omission rates were below $8.65\times10^{-14}$ matches, $1.28\times10^{-13}$ matches and $2.32\times10^{-14}$ per 10,000 pairs, respectively. The comparison shares the original corpus, lexical rules, reference constraints and random draws. An independent review of the public aggregates recomputed the six common cells’ contributions, both paired shifts, endpoint coupling and same-code shares. It did not reconstruct per-recording omissions or bootstrap draws. Those checks belong to the source replay. A second review verified the net-change percentages, crossing shares and rounded values in the draft and figure. The speaker revision used the local PaperOrchestra stages.
- **Claim review.** Local PaperOrchestra stages covered evidence selection, drafting, citation checks, independent critical review and revision. Separate Feynman tasks checked the claims and challenged their scope. We reviewed the relevant passages of sources 4, 5 and 10–13 in the [study](equation-evaluation-scales.md#sources). For source 4 the review used the published abstract. For source 5 the exact mean uses equations (3) and (5). The upstream generation pipeline did not run. For the boundary revision, an independent reader recomputed the transferred contributions and verified all four rows of the table against the stored bounds and omission extrema. That review used aggregates only. The source replay above checked the individual omissions. A comprehensive correction and retraction index check remains unverified.

The [offline publisher](../scripts/word_finding.py) checks the reviewed aggregates, [speaker dependencies](../scripts/position_publication.py), both boundary designs and the original study files before building the figure and the CSV. It refuses an unexpected strict result, incomplete coverage, inconsistent ranges or altered evidence. This display check takes place after measurement. [Original checks](../tests/test_word_finding.py) · [Publication tests](../tests/test_boundary_publication.py) · [Offline figure checks](../tests/check_word_order.cjs)

To inspect the four selectable views, open the [local figure](../index.html#word-order). With Node.js, Playwright and Chromium installed, run `node tests/check_word_order.cjs`. It checks six viewport widths with JavaScript enabled and disabled. With scripting enabled the address also records the selected group and rule. The six-letter example is synthetic. It uses no transcript material.

## Interpretation

The reserve contains 14 distinct recordings from the same corpus as the first 46. Speakers and contexts can recur. The negative direction required by the protocol failed in Parts 1–3 and was unresolved in Part 4. The recording bootstrap describes sensitivity to sample composition. The signs of the within and across contributions survived both boundary conventions and all single omissions. Their sizes depend on the convention. The post-audit ranges and omission extremes have no confidence level. This study supports no causal account of speaker behaviour, general verdict on Zipf's law or validated scale across equation families.
