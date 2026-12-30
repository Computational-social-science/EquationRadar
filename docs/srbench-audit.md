# Audit of the released SRBench ground-truth table

Protocol fixed after inspecting the schema and field levels, before counting successes. The target is the official [results file](https://github.com/cavalab/srbench/blob/e5ded4715ed5721703353d3500a2fdb99004faf1/results/ground-truth_results.feather) at commit `e5ded4715ed5721703353d3500a2fdb99004faf1`. Its Git LFS pointer specifies 79,038,794 bytes and SHA-256 `ec4d843c511d957d3f97f2497045d94b71da4095da486eab4d1cfad4ef0a73ad`. Use the public trial outcomes as recorded. The audit checks aggregation only. No solver is retrained, no released model is evaluated, and no inferred coefficient is accepted as a recovered law.

## Questions and controls

1. Do the released AI Feynman and GP-GOMEA Feynman recovery rates at zero noise agree to the nearest percentage point with [La Cava et al., §5](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=10)? Reserve the paper as a comparison to the file. It is linked to the same study and supplies no independent replication.
2. Does the relative order of AI Feynman 2.0 and Operon depend on whether the criterion is a recorded symbolic solution or test R² > 0.999? Check each of the four target noise levels (0, 0.001, 0.01, 0.1 of target RMS) and keep Feynman separate from Strogatz. Compare identical dataset and random-state pairs. Include all algorithms in the coverage audit.
3. Use 116 and 14 targets respectively, ten planned seeds each and zero feature noise. Require one row per algorithm, dataset, seed and noise. Reject duplicates, unknown levels and missing identifiers. Report observed counts, the fraction of recorded attempts, attainable fractions if all unrecorded attempts fail or succeed, and the intersection of trial keys. Exclude no present failed fit. Retain anomalous R² as numerical failures. Treat the authors’ Boolean `symbolic_solution` as the outcome. It can allow a constant offset or scale. Preserve the distinction from a literal identity.
4. A clear reversal requires opposite strict order on the two outcomes in a common cohort. Evaluate whether the fixed-denominator bounds support the ordering. Do not apply independent-trial tests across repeated seeds, pool noise levels, or infer that noisy results imply robustness on new tasks. Use an independent aggregation of recorded trials and spot-check difficult cells. Test a planted reversal, a missing trial, a duplicate and a threshold boundary first.

The [formal paper, Definition 4.1](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=8) also requires a nonconstant prediction. The high-fit criterion comes from Fig. 8 in the [official supplement](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Supplemental-round1.zip), printed p. 26. Section 5 of the proceedings includes 1% noise in the range where DSR, gplearn, AFP_FE and AFP surpass AI Feynman on the authors’ recovery measure. That statement uses the paper’s aggregation. The paired comparisons below use only released keys in common.

The proof in [Counts.lean](../proofs/Counts.lean) establishes the missing-outcome bounds and paired comparison for counts with common denominators. It does not verify the source flags. The audit is limited to a single CPU reader, an input under 80 MB and a few minutes per pass. Stop if the edition, identity, controls or independent counts disagree.

## Recount of the frozen release

There are 69,088 distinct rows out of 72,800 possible trial keys if all 14 methods used all ten seeds at all four noise levels. [Table 2 in the proceedings](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=5) lists 54,600 ground-truth comparisons. The product of 130 targets, 14 methods, ten seeds and four noise settings is 72,800. Neither printed nor planned totals measure how many rows are present. Reasons for individual missing keys remain unknown. The table below pairs only AI Feynman 2.0 and Operon. Each pair has the same equation, seed, target noise and zero feature noise. Repeated seeds are dependent observations within an equation. The counts reflect trials, not that many independent laws.

| Domain | Noise, fraction of target RMS | Paired trials | Equations | Symbolic successes, AI Feynman / Operon | Test R² > 0.999, AI Feynman / Operon |
| --- | ---: | ---: | ---: | ---: | ---: |
| Feynman | 0 | 1059 | 114 | 607 / 187 | 834 / 919 |
| Feynman | 0.001 | 1093 | 115 | 368 / 148 | 838 / 942 |
| Feynman | 0.01 | 1003 | 112 | 139 / 20 | 732 / 845 |
| Feynman | 0.1 | 964 | 114 | 8 / 1 | 113 / 717 |
| Strogatz | 0 | 131 | 14 | 37 / 15 | 51 / 113 |
| Strogatz | 0.001 | 140 | 14 | 31 / 7 | 58 / 122 |
| Strogatz | 0.01 | 140 | 14 | 13 / 1 | 56 / 119 |
| Strogatz | 0.1 | 139 | 14 | 3 / 0 | 16 / 6 |

**What changes with the criterion?** In every Feynman noise condition, AI Feynman has more symbolic successes and Operon has more high-fit results. The sign of each difference survives assigning all unrecorded trials the most favourable binary outcome for the trailing method. At 10% noise in Strogatz, AI Feynman leads on both counts. At that level, symbolic successes are sparse. Neither result identifies a causal effect of the search algorithm.

At zero noise in the Feynman set, the released AI Feynman trials cover 114 of 116 equations. There are 607 symbolic successes in 1,059 available trials (57.32%). Counting an unrecorded trial as either a failure or a success gives bounds of 52.33% to 61.03% over the full 1,160 planned keys. Giving each available equation the same weight yields 55.78%. The paper reports 53% in §5. The 26.83% observed for GP-GOMEA rounds to the paper's 27%. The exact provenance of the AI Feynman difference is unresolved. No correction to the published value is assumed. [Paper, p. 10](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/file/c0c7c76d30bd3dcaefc96f40275bdc0a-Paper-round1.pdf#page=10) · [Author summary code, cells 5, 7 and 11](https://github.com/cavalab/srbench/blob/e5ded4715ed5721703353d3500a2fdb99004faf1/postprocessing/groundtruth_results.ipynb) · [Method roster](https://cavalab.org/srbench/#srbench-v20-2021)

## Holding the trial population fixed

A [secondary analysis](paired-protocol.md) fixed the cohort across all four noise levels and both solvers. It retained **828 of 1,160** planned equation–seed keys on **105 of 116** equations. The other 332 keys were absent in at least one required cell. The analysis first averaged over the retained seeds of each equation, and then weighted each equation equally. The [frozen record](../data/srbench_2021_fixed.json) includes membership, per-equation outcome counts, pooled contrasts and all eight equation-level comparisons.

| Noise (% of target RMS) | Symbolic difference (pp) | Wins / ties / losses | High-fit difference (pp) | Wins / ties / losses |
| ---: | ---: | ---: | ---: | ---: |
| 0 | +35.04 [26.51, 43.56] | 54 / 49 / 2 | −10.88 [−17.63, −4.24] | 9 / 70 / 26 |
| 0.1 | +17.74 [9.78, 25.98] | 37 / 48 / 20 | −11.48 [−18.31, −4.85] | 9 / 74 / 22 |
| 1 | +11.35 [7.33, 15.86] | 37 / 65 / 3 | −14.10 [−21.58, −6.93] | 16 / 61 / 28 |
| 10 | +0.64 [−0.14, 1.81] | 4 / 100 / 1 | −63.91 [−72.01, −55.29] | 8 / 9 / 88 |

Differences are AI Feynman 2.0 minus Operon in percentage points (pp). Brackets show pointwise 95% percentile intervals from 20,000 paired resamples of entire equations with seed 20261230. Counts classify an equation by its paired seed average. The signs also survive every single-equation deletion. At 10% noise, only five equations differ in symbolic success. The resampling interval includes zero. These intervals describe sensitivity to the mix of observed equations, which can include related formula families. They leave selection of the benchmark and missing trials unresolved.

At zero noise, **567 of Operon's 700** high fits (81.00%) and **194 of AI Feynman's 628** (30.89%) lack a symbolic success. These fractions count high-fit trials in the common cohort, with no equation weighting. This mismatch motivates checking a proposed mechanism separately. A negative symbolic flag alone does not demonstrate mathematical inequivalence.

## Reproduce

Save the [pinned Feather file](https://media.githubusercontent.com/media/cavalab/srbench/e5ded4715ed5721703353d3500a2fdb99004faf1/results/ground-truth_results.feather) under the ignored `local/` directory. Run these commands at the project root. Source checks used Python 3.11 and PyArrow 21.0.0.

~~~sh
python scripts/audit_srbench.py local/srbench-2021.feather
python scripts/check_srbench_sql.py local/srbench-2021.feather
lean proofs/Counts.lean
lean proofs/PairedCohort.lean
python scripts/paired_cohort.py local/srbench-2021.feather
python scripts/check_fixed_sql.py local/srbench-2021.feather
python scripts/paired_cohort.py
~~~

The first reader uses the saved outcome field. The second reads Arrow IPC batches, reconstructs the flags from primitive fields and checks them with SQL, following the [collation code](https://github.com/cavalab/srbench/blob/e5ded4715ed5721703353d3500a2fdb99004faf1/postprocessing/collate_groundtruth_results.py). Both agree on all 224 method-by-metric summaries and the eight paired panels. The two fixed-cohort scripts also agree on all 828 keys, the 105 equation-level records at each setting and the eight contrasts. The final command checks the portable record without the archive. They use the same released table. Neither rederives the solver outputs or symbolically verifies the submitted equations.

[Per-method counts and 14-way intersection](../data/srbench_2021.csv) · [Paired counts and bounds](../data/srbench_2021_pairs.json)
