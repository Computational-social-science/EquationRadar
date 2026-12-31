# EquationRadar

**Which symbolic regression method should you trust when a close fit can hide the wrong equation?**

[Route a dataset](docs/routing.md) · [Solver profiles](index.html#profiles) · [Leaderboard](LEADERBOARD.md) · [References](REFERENCES.md) · [BibTeX](references.bib) · [Reading agents](docs/agents.md) · [Data](data/benchmarks_leaderboard.csv) · [Methods](docs/methodology.md)

EquationRadar compares methods for discovering equations from data. Each comparison names the tasks, scoring rule, search budget and source edition. You can switch from recovering the equation to predicting held-out values and see when the order changes.

**30 December 2026** · 42 comparisons from 12 studies · 655 metric values · 42 selected publications and preprints · 14 software repositories. [Open the interactive edition](index.html) in a browser after downloading the repository. It works offline.

## Do repeated words line up with transcript breaks?

**31 December 2026** · We compared the actual boundary with six shifts in 138 AMI meetings. The observed peak exceeded all 1,999 simulated maxima in the natural panel and all but one in the task panel. The natural sign count fell below its original threshold after two exclusions. The median stayed unusually high under constrained word order.

[Microphone transfer](index.html#transfer) · Among 22 held meetings, six of seven groups favoured the designated microphone over mean reassignment (p = 0.0625). Screening for common waveforms left an incomplete comparison. The speaker-specific gate failed. [Protocol](docs/channel-transfer.md) · [Results](data/phase1/transfer.json) · [Independent replay](outputs/equation-evaluation-scales.provenance.md#channel-transfer)

In 26 natural meetings, both sound-only and transcript-only boundaries retained extra word repeats. Their direct comparison weakened after exclusions. Two mismatched headset assignments exceeded the designated assignment in the first meeting. The one-second delay reduced the sound-only contrast. The equation pilot still favours a simple table over the PySR and Operon medians. [Four-way comparison](index.html#joint) · [Protocol](docs/joint-boundary.md) · [Timing curves](index.html#sound) · [Equation results](index.html#peak-study)

![Local contrast at the measured resumption and one second later](assets/ami-sound.svg)

## What does a word-frequency curve leave out?

Holding each word’s count and first position fixed preserves vocabulary growth. Adjacent repeats can still differ. Our prediction of fewer repeats overall failed in the first 46 recordings and remained unresolved in the reserved 14.

In those 14 recordings, the gap was just −0.40 repeats per 10,000 adjacent pairs. Within and across timed segments the contributions were −31.46 and +31.05. The signs survived a [second reference](docs/speaker-protocol.md) that also fixed the speaker code at each position and each code’s count of every word. In that comparison the corresponding contributions were −38.11 and +30.29. Both signs held under the original tier rule and after removing any single recording. The strict time-mark analysis remains stopped. A separate check kept every pair and bounded the one recording with a reversed mark.

[Explore both sets and boundary rules](index.html#word-order) · [Study and limits](outputs/equation-evaluation-scales.md) · [Unrounded table](data/phase1/boundary-summary.csv) · [Replay and checks](outputs/equation-evaluation-scales.provenance.md)

## Do the equations describe individual recordings?

Averaging recordings changes the answer. The speaker-conditioned reference reduced error over the ten means from 29.73 to 29.46. Across the 140 individual rates, error rose from 75.39 to 79.35 repeats per 10,000 pairs. We trained on 46 full recordings and compared on the other 14. Earlier summaries were known. This exploratory analysis uses complete transcripts.

PySR, AI Feynman 2.0 and Operon had the same rows as the linear controls. None met the [follow-up rule](docs/speech-pilot.md). AI Feynman returned zero in all five two-input fits. Its five three-input failures remain unscored. The curves show the first scheduled seed (301211). The two lower panels summarize complete schedules.

![Adjacent repeats across ten relative positions and errors on ten averages versus 140 recording-by-bin rates](assets/speech-position.svg)

[Play the curves and switch seeds](index.html#positions) · [All 34 attempts](data/phase1/position-scores.csv) · [Why one profile can hide 1,024 different patterns](outputs/equation-evaluation-scales.md#one-profile-1024-possible-patterns)

## Which equation should I use on my data?

The [research router](docs/routing.md) tests nine registered procedures on common validation groups. It requires a small prediction error and any declared mechanism checks, then prefers stable, compact expressions. It saves the trials, reasons for exclusions, a reusable model when eligible and an offline report. Missing runtimes and failed fits remain visible.

On [NIST ultrasonic measurements](docs/route-results.md#ultrasonic-calibration), PySR had the lowest validation NMSE but one fit increased with distance. Operon passed the checks within the accuracy limit. Its group-balanced test RMSE was 1.751 across five new distances. Only 16 of 34 individual observations fell within 10%. On a [known interaction](docs/route-results.md#known-interaction), AI Feynman and PySR both recovered the same formula. Tree stability broke the tie.

![Validation profiles of nine procedures on NIST Chwirut1, with empirical tolerance curves for Operon and PySR](assets/chwirut1-profiles.svg)

[Inspect the interactive profiles](index.html#profiles) to compare errors, structural checks and cost. The [six axes](docs/ability-profiles.md) summarize a single dataset. The [local records](docs/route-results.md) and the published comparisons below answer different questions.

## A change of criterion reverses the result

Consider 1,059 trials on 114 noiseless Feynman equations in the [SRBench release](https://github.com/cavalab/srbench/blob/e5ded4715ed5721703353d3500a2fdb99004faf1/results/ground-truth_results.feather). Each trial pairs AI Feynman 2.0 and Operon on the same equation and random seed.

| Test on the same trials | AI Feynman 2.0 | Operon |
| --- | ---: | ---: |
| Symbolic success | **607 (57.32%)** | 187 (17.66%) |
| Test R² > 0.999 | 834 (78.75%) | **919 (86.78%)** |

![AI Feynman 2.0 has more symbolic successes and Operon more high-fit results across the four measured noise settings.](assets/srbench-paired.svg)

**Fig. 1 | Two outcomes on paired Feynman trials.** Each marker is the proportion of shared trials meeting the indicated criterion. The four noise settings are equally spaced categories. The denominator changes with coverage. Noise is expressed as a percentage of the root mean square of the target. The lines connect observed proportions. [Counts, bounds and exclusions](docs/srbench-audit.md)

The order reverses between the two tests at every Feynman noise level. In the smaller Strogatz set at 10% noise, AI Feynman leads on both. Statistics describe the measured tasks. Repeated seeds for one equation are dependent. The [published symbolic rule, Definition 4.1](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=8) allows a constant offset or nonzero scale.

The [authors report 53%](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=10) for noiseless AI Feynman. The release lacks 101 of 1,160 planned keys for that method. The observed 57.32% falls to 55.78% if every available equation has equal weight. The reason for the discrepancy remains unresolved. The direction of both comparisons survives the extreme assignments of missing outcomes.

**Does missing coverage change the answer?** The [same 828 trials](docs/srbench-audit.md#holding-the-trial-population-fixed) cover 105 equations across all four noise levels. Giving each equation the same weight preserves the reversal. At 10% noise the symbolic difference is only +0.64 percentage points, with a 95% equation-resampling interval from −0.14 to +1.81. At zero noise, 567 of Operon's 700 high fits and 194 of AI Feynman's 628 lack a symbolic success. Failure of the symbolic test leaves mathematical equivalence unresolved.

## Choose the question first

| Question | What the study measured | What limits the comparison |
| --- | --- | --- |
| Does a strong fit identify the generator? | Across 216 laws, PySR and Operon reached test R² ≥ 0.999 on noiseless holdout data for 194 and 193 laws, respectively. Under the study’s exact criterion the counts were 125 and 60. [EvoMath, Table 4](https://arxiv.org/pdf/2606.28381v2#page=12) | One seed and a 300 s cap. The exact judge snaps constants. |
| Do structure and prediction agree? | On 111 transformed problems, the structural judge favoured LLM-SR with GPT-4o-mini over PySR, 31.53% to 8.11%. Requiring every point to fall within 10% favoured PySR, 56.76% to 39.64%. [LLM-SRBench, Tables 1 and 3](https://creddy.net/papers/ICML25.pdf#page=23) | GPT-4o assessed structure. Access to context varied. |
| How often does guidance help? | LLM-PySR exceeded standalone PySR by 5.61 percentage points of mean pointwise accuracy across 73 common tasks. The controller recorded 16 wins, 52 ties and five losses. The median gain was zero. [Appendix recount](docs/xie-audit.md) | One of 74 controller outcomes was undefined. The printed means differ from the appendix. Search budgets were unequal. |
| Can a concept library help? | LaSR reported 72 exact solutions and PySR 59 on 100 perturbed equations. [Grayeli et al., Tables 1–2](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf#page=6) | The [introduction](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf#page=2) gives 66 for LaSR. Both methods used 40 iterations, with extra model calls for LaSR. |
| What changes beyond the training range? | On 127 selected tasks, PySR and Operon solved 58.3% and 59.1% after refitting. Out-of-domain pointwise accuracy within 1% was 75.0% and 69.3%. [HybridSR, Table 1](https://arxiv.org/pdf/2612.12051v1#page=6) | The two scores use different treatments of constants. Each external baseline ran once. |

Explore [DrSR’s oscillator tests](LEADERBOARD.md#panel-drsr-1), [LLM-SR’s four case studies](LEADERBOARD.md#panel-llmsr-1), [the 14-method intersection](LEADERBOARD.md#panel-field-feynman-000) and [the structural verifier ablation](LEADERBOARD.md#panel-verifier) separately. A rank covers only the displayed configurations in its column.

## An open question for solver comparison

In a December preprint, a soft structural prior reached 72.4% recovery across 116 noiseless Feynman equations, compared with 64.7% under a rigid constraint. The ablation used two seeds. [Tenachi et al., Table 5](https://arxiv.org/pdf/2612.43955v1#page=12)

This motivates a paired test of structural guidance with masked variables, identical operator sets, the same constant optimizer and a held-out extrapolation interval. Cost must include candidate evaluation, coefficient fitting and model inference. Existing studies leave this compute-matched comparison open. [Study plan](PLAN.md) · [Failure modes](docs/failure_modes.md)

## Reproduce the evidence

Use Python 3.11 or later from the repository root. These offline replay commands use the standard library. No service, model account or solver installation is required.

~~~sh
python scripts/build_digest.py --check
python scripts/audit_xie.py
python scripts/paired_cohort.py
python scripts/verify_route.py examples/interaction.csv data/routes/interaction
python scripts/response_figure.py
python scripts/paper_agents.py --list
~~~

The **full test suite** also exercises numerical fitting. In a Python environment with NumPy, run `python -m unittest discover -s tests`. Use Node.js, Playwright and Chromium for the offline [speech](tests/check_word_order.cjs), [equation comparison](tests/check_position_release.cjs), [profile](tests/check_profiles.cjs) and [leaderboard](tests/check_site.cjs) checks. A successful static replay alone does not validate the fitting environment.

To [export the speech comparison](scripts/export_positions.cjs), run `node scripts/export_positions.cjs` with Playwright, Chromium and sharp installed. It reads the offline page and reviewed SVG, then writes a 25-second GIF, PNG and a one-page PDF under `local/exports/`. The GIF follows the first scheduled seed through the ten positions before comparing errors across complete runs. [Reproduce the scores](outputs/equation-evaluation-scales.provenance.md#replay) separately using the original corpus archive.

To update the views after a reviewed data change, run `python scripts/build_digest.py`. The [SRBench audit](docs/srbench-audit.md) describes both readers of the original Feather file. The [LLM-PySR audit](docs/xie-audit.md) describes the two PDF parsers. Each pair checks the same underlying source. Neither reruns a solver.

- **Data.** [Study tables](data/study_tables.jsonl), [shared trial counts](data/srbench_2021.csv), [paired counts](data/srbench_2021_pairs.json) and [appendix records](data/xie_v1_supplement.csv) supply the estimates. Source papers and full trial archives remain with their providers.
- **Code.** The [metrics harness](docs/metrics.md) implements input masking, symbolic checks, prediction error and tree distance. [Software inventory](docs/software.md) records repository metadata separately from performance.
- **Literature.** [Discovery and edition policy](docs/discovery.md) gives priority to the version of record. Local [reading packages](docs/agents.md) are verified separately. [Editorial record](docs/editorial/review.md) documents the PaperOrchestra workflow.

When citing a number, cite the linked study and edition. For a recount, also identify this repository’s commit, comparison ID, metric, trial population and missing-data rule. The [original blueprint](docs/EquationRadar.md) records the research questions and proposed implementation.
