# Review of the EquationRadar overview

**30 December 2026.** The [README](../../README.md) is the authoritative overview. The [outline](outline.json), [research question](idea_sparse.md) and [evidence log](experimental_log.md) record the writing inputs. The overview distinguishes published comparisons from the R1 local routing demonstrations. The latter share a per-call time ceiling. Search effort remains unmatched.

## Writing route

We followed the local PaperOrchestra stages for evidence selection, outline, writing, revision and independent review. The preflight verified the 50 pinned files of [Google Research PaperOrchestra](https://github.com/google-research/paper-orchestra/tree/290527df7be696e772d2adff1ee257cfe2224bc5). The [preparation script](../../scripts/prepare_readme.py) ran the upstream literature task planner, BibTeX generator, citation and figure formatting helpers, and loaded four prompt templates. It resolved 18 search tasks against a curated set of 42 references. The figure context records the delivered SVG and its digest. The local draft uses the resulting evidence packet. The cloud generation and review pipeline was not run. No external model received the packet.

The local command below rebuilds the writing context in a preflighted checkout. Replace the path with the pinned checkout on the authoring machine. Add `--write` only when refreshing the bibliography after an edition change. The offline publication build has no dependency on PaperOrchestra.

~~~sh
python scripts/prepare_readme.py --checkout <path-to-paper-orchestra-290527df7be696e772d2adff1ee257cfe2224bc5>
~~~

## Independent claim review

A separate reviewer using the [Feynman research workflow](https://github.com/Companion-Inc/feynman/tree/85e356b7ffcfc98dfc961f4d37bef194f75f21ea) checked the principal comparisons without editing the draft. The review used primary sources and separate counting code. Its findings are bounded by the sources below.

| Evidence examined | Resolution |
| --- | --- |
| [Original SRBench archive](../srbench-audit.md) and the [proceedings report](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=10) | The independent read of all 69,088 records reproduced the four Feynman denominators, both pairs of counts in Fig. 1, the directions under extreme missing-outcome assignments and the Strogatz counterexample. The source of the 53% versus 57.32% discrepancy is still unknown. |
| [LLM-PySR supplement, p. 100](https://arxiv.org/pdf/2607.04156v1#page=100) and the [appendix records](../../data/xie_v1_supplement.csv) | III.19.51 has no controller formula. A separate recount confirmed the 73-task common set, the 5.61 percentage point margin and 16 wins, 52 ties and five losses. Preserve the printed summary separately. |
| [LaSR introduction, p. 2](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf#page=2) and [Tables 1–2, p. 6](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf#page=6) | The introduction says 66 of 100. Both tables say 72 of 100. The overview and comparison now identify the table estimate and disclose the discrepancy. |
| [LLM-SRBench, Tables 1 and 3](https://creddy.net/papers/ICML25.pdf#page=23) and [EvoMath v2, Table 4](https://arxiv.org/pdf/2606.28381v2#page=12) | The order of the selected methods changes with the judge in the 111-task subset. The counts on 216 laws use noiseless holdout rows, one seed and a 300 s ceiling. State the judge, budget and limits with each claim. |

The verification concerns extraction, aggregation and interpretation of selected results. All recounts of a release inherit its omissions. The review does not supply fresh solver runs, independent experimental observations or a universal ranking.

## Review of the local routing results

A separate Feynman review read both run records and recalculated the primary comparison from the original [NIST measurements](https://www.itl.nist.gov/div898/strd/nls/data/chwirut1.shtml). It checked the three leading losses, the failed attenuation probes, the five distance residuals and the difference between group-balanced and row-level evaluation. It also checked the equivalent symbolic expressions, the 13 swapped test pairs with counterparts in development and the [ADeLe visualization source](../ability-profiles.md). The display separates both error definitions and preserves ties in validation loss. This checks the analysis of the two saved runs. New search seeds and independent measurements remain open.

## Release checks

Use the [offline commands](../../README.md#reproduce-the-evidence) to compare the CSV, SVG, tables, references, reading index and HTML with their sources. The [site test](../../tests/check_site.cjs) checks local-file navigation, score selection and display at five widths. The [profile test](../../tests/check_profiles.cjs) checks both local records, the residual plot, the SVG used in the overview and the per-method CSV export. Check reading packages separately against the shared catalog. The [version policy](../discovery.md) retains one active edition and leaves unverified publications open.
