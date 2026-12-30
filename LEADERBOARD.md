# Symbolic regression leaderboard

42 comparisons drawn from 12 studies. 655 metric values. Evidence through 2026-12-30 UTC.

Compare **within one table and one column**. Each value is followed by its rank among the configurations shown. Ties share a rank. ↑ favours larger values and ↓ favours smaller ones. A shared table does not guarantee equal computing budgets. A ± sign denotes a standard deviation with its sampling unit described in the table notes.

[Download the CSV](data/benchmarks_leaderboard.csv) · [Methods](docs/methodology.md) · [References](REFERENCES.md) · [Overview](README.md)

| Comparison | Study | Evidence |
| --- | --- | --- |
| [Feynman · 0% noise](#panel-feynman-000) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 0.1% noise](#panel-feynman-001) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 1% noise](#panel-feynman-010) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 10% noise](#panel-feynman-100) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 0% noise](#panel-strogatz-000) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 0.1% noise](#panel-strogatz-001) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 1% noise](#panel-strogatz-010) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 10% noise](#panel-strogatz-100) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 14 methods · 0% noise](#panel-field-feynman-000) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 14 methods · 0.1% noise](#panel-field-feynman-001) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 14 methods · 1% noise](#panel-field-feynman-010) | William La Cava et al. (2021) | Recounted trials |
| [Feynman · 14 methods · 10% noise](#panel-field-feynman-100) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 14 methods · 0% noise](#panel-field-strogatz-000) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 14 methods · 0.1% noise](#panel-field-strogatz-001) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 14 methods · 1% noise](#panel-field-strogatz-010) | William La Cava et al. (2021) | Recounted trials |
| [Strogatz · 14 methods · 10% noise](#panel-field-strogatz-100) | William La Cava et al. (2021) | Recounted trials |
| [Search roles on Feynman tasks](#panel-xie-ai-feynman) | Zikai Xie et al. (2026) | Recounted appendix |
| [Seven stress-test formulas](#panel-xie-complex-formula) | Zikai Xie et al. (2026) | Recounted appendix |
| [Tokens used by search role](#panel-xie-cost) | Zikai Xie et al. (2026) | Recounted appendix |
| [Exact recovery and close fits](#panel-evo) | Artem Andrianov (2026) | Paper table |
| [Transformed physics problems](#panel-transform) | Parshin Shojaee et al. (2025) | Paper table |
| [Concept-guided formula search](#panel-concepts) | Arya Grayeli et al. (2024) | Paper table |
| [Recursive structure discovery](#panel-recursive) | Wassim Tenachi et al. (2026) | Paper table |
| [Structural feedback on Physics](#panel-verifier) | Letian Huang et al. (2026) | Paper table |
| [Black-box prediction profiles](#panel-sr25) | Guilherme S. Imai Aldeia et al. (2025) | Paper table |
| [SRBench under a CPU time limit](#panel-hybrid-sr) | Henrik Voigt et al. (2026) | Paper table |
| [Noise sensitivity on SRBench](#panel-hybrid-noise-sr) | Henrik Voigt et al. (2026) | Paper table |
| [LLM-SRBench under a CPU time limit](#panel-hybrid-llm) | Henrik Voigt et al. (2026) | Paper table |
| [Noise sensitivity on LLM-SRBench](#panel-hybrid-noise-llm) | Henrik Voigt et al. (2026) | Paper table |
| [Oscillation 1 beyond the training range](#panel-llmsr-1) | Parshin Shojaee et al. (2025) | Paper table |
| [Oscillation 2 beyond the training range](#panel-llmsr-2) | Parshin Shojaee et al. (2025) | Paper table |
| [E. coli growth beyond the training range](#panel-llmsr-3) | Parshin Shojaee et al. (2025) | Paper table |
| [Stress–strain beyond the training range](#panel-llmsr-4) | Parshin Shojaee et al. (2025) | Paper table |
| [Dual reasoning on Oscillation 1](#panel-drsr-1) | Runxiang Wang et al. (2025) | Paper table |
| [Dual reasoning on Oscillation 2](#panel-drsr-2) | Runxiang Wang et al. (2025) | Paper table |
| [Dual reasoning on E. coli growth](#panel-drsr-3) | Runxiang Wang et al. (2025) | Paper table |
| [Dual reasoning on Stress–strain](#panel-drsr-4) | Runxiang Wang et al. (2025) | Paper table |
| [Dual reasoning on LSR-Transform pair](#panel-drsr-5) | Runxiang Wang et al. (2025) | Paper table |
| [Dual reasoning on LSR-Synth CRK0](#panel-drsr-6) | Runxiang Wang et al. (2025) | Paper table |
| [Oscillation 1 at σ = 0.001](#panel-drsr-noise-1) | Runxiang Wang et al. (2025) | Paper table |
| [Oscillation 1 at σ = 0.002](#panel-drsr-noise-2) | Runxiang Wang et al. (2025) | Paper table |
| [Bulk modulus on selected perovskites](#panel-materials) | Yifeng Guan et al. (2026) | Paper table |

<a id="panel-feynman-000"></a>

## Feynman · 0% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

1,059 matched equation–seed trials across 114 equations. 1,059 AI Feynman and 1,160 Operon records of 1,160 planned per method. Target noise is 0% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 57.32% (607/1,059) · 1 | 78.75% (834/1,059) · 2 |
| Operon | Archive label Operon | 17.66% (187/1,059) · 2 | 86.78% (919/1,059) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-feynman-001"></a>

## Feynman · 0.1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

1,093 matched equation–seed trials across 115 equations. 1,093 AI Feynman and 1,160 Operon records of 1,160 planned per method. Target noise is 0.1% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 33.67% (368/1,093) · 1 | 76.67% (838/1,093) · 2 |
| Operon | Archive label Operon | 13.54% (148/1,093) · 2 | 86.18% (942/1,093) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-feynman-010"></a>

## Feynman · 1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

1,003 matched equation–seed trials across 112 equations. 1,003 AI Feynman and 1,160 Operon records of 1,160 planned per method. Target noise is 1% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 13.86% (139/1,003) · 1 | 72.98% (732/1,003) · 2 |
| Operon | Archive label Operon | 1.99% (20/1,003) · 2 | 84.25% (845/1,003) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-feynman-100"></a>

## Feynman · 10% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

964 matched equation–seed trials across 114 equations. 964 AI Feynman and 1,160 Operon records of 1,160 planned per method. Target noise is 10% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 0.8299% (8/964) · 1 | 11.72% (113/964) · 2 |
| Operon | Archive label Operon | 0.1037% (1/964) · 2 | 74.38% (717/964) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-strogatz-000"></a>

## Strogatz · 0% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

131 matched equation–seed trials across 14 equations. 131 AI Feynman and 140 Operon records of 140 planned per method. Target noise is 0% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 28.24% (37/131) · 1 | 38.93% (51/131) · 2 |
| Operon | Archive label Operon | 11.45% (15/131) · 2 | 86.26% (113/131) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-strogatz-001"></a>

## Strogatz · 0.1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

140 matched equation–seed trials across 14 equations. 140 AI Feynman and 140 Operon records of 140 planned per method. Target noise is 0.1% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 22.14% (31/140) · 1 | 41.43% (58/140) · 2 |
| Operon | Archive label Operon | 5% (7/140) · 2 | 87.14% (122/140) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-strogatz-010"></a>

## Strogatz · 1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

140 matched equation–seed trials across 14 equations. 140 AI Feynman and 140 Operon records of 140 planned per method. Target noise is 1% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 9.29% (13/140) · 1 | 40% (56/140) · 2 |
| Operon | Archive label Operon | 0.7143% (1/140) · 2 | 85% (119/140) · 1 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-strogatz-100"></a>

## Strogatz · 10% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · paired counts](docs/srbench-audit.md)

139 matched equation–seed trials across 14 equations. 139 AI Feynman and 140 Operon records of 140 planned per method. Target noise is 10% of RMS.

One core, up to 1 million evaluations or 8 h per fit. Ten planned seeds per equation. The paper budgets a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 2.16% (3/139) · 1 | 11.51% (16/139) · 1 |
| Operon | Archive label Operon | 0% (0/139) · 2 | 4.32% (6/139) · 2 |

**Limitations** · Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, not an independent law. The published and observed denominators differ. Both metrics use the intersection of trial keys for this pair only.

<a id="panel-field-feynman-000"></a>

## Feynman · 14 methods · 0% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

798 equation–seed trials available for every method. The noise SD is 0% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 57.52% (459/798) · 1 | 78.57% (627/798) · 3 |
| AFP_FE | Archive label AFP_FE | 29.2% (233/798) · 2 | 59.15% (472/798) · 6 |
| GP-GOMEA | Archive label GP-GOMEA | 29.07% (232/798) · 3 | 71.8% (573/798) · 5 |
| ITEA | Archive label ITEA | 24.06% (192/798) · 4 | 29.2% (233/798) · 11 |
| AFP | Archive label AFP | 22.68% (181/798) · 5 | 42.98% (343/798) · 8 |
| DSR | Archive label DSR | 20.3% (162/798) · 6 | 23.06% (184/798) · 12 |
| Operon | Archive label Operon | 17.92% (143/798) · 7 | 86.59% (691/798) · 2 |
| gplearn | Archive label gplearn | 17.79% (142/798) · 8 | 31.83% (254/798) · 10 |
| SBP-GP | Archive label SBP-GP | 14.16% (113/798) · 9 | 75.69% (604/798) · 4 |
| EPLEX | Archive label EPLEX | 13.66% (109/798) · 10 | 46.99% (375/798) · 7 |
| BSR | Archive label BSR | 2.88% (23/798) · 11 | 12.03% (96/798) · 13 |
| FEAT | Archive label FEAT | 0% (0/798) · 12 | 40.48% (323/798) · 9 |
| FFX | Archive label FFX | 0% (0/798) · 12 | 0% (0/798) · 14 |
| MRGP | Archive label MRGP | 0% (0/798) · 12 | 90.73% (724/798) · 1 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-feynman-001"></a>

## Feynman · 14 methods · 0.1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

1,006 equation–seed trials available for every method. The noise SD is 0.1% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 34.1% (343/1,006) · 1 | 76.84% (773/1,006) · 3 |
| AFP_FE | Archive label AFP_FE | 22.76% (229/1,006) · 2 | 55.67% (560/1,006) · 6 |
| AFP | Archive label AFP | 20.48% (206/1,006) · 3 | 44.04% (443/1,006) · 8 |
| DSR | Archive label DSR | 19.98% (201/1,006) · 4 | 27.44% (276/1,006) · 12 |
| gplearn | Archive label gplearn | 17.79% (179/1,006) · 5 | 32.8% (330/1,006) · 10 |
| ITEA | Archive label ITEA | 15.71% (158/1,006) · 6 | 28.43% (286/1,006) · 11 |
| Operon | Archive label Operon | 13.72% (138/1,006) · 7 | 85.69% (862/1,006) · 2 |
| GP-GOMEA | Archive label GP-GOMEA | 12.03% (121/1,006) · 8 | 73.76% (742/1,006) · 5 |
| EPLEX | Archive label EPLEX | 10.54% (106/1,006) · 9 | 49.4% (497/1,006) · 7 |
| SBP-GP | Archive label SBP-GP | 0.8946% (9/1,006) · 10 | 74.95% (754/1,006) · 4 |
| BSR | Archive label BSR | 0.6958% (7/1,006) · 11 | 11.83% (119/1,006) · 13 |
| FEAT | Archive label FEAT | 0% (0/1,006) · 12 | 41.35% (416/1,006) · 9 |
| FFX | Archive label FFX | 0% (0/1,006) · 12 | 0% (0/1,006) · 14 |
| MRGP | Archive label MRGP | 0% (0/1,006) · 12 | 89.07% (896/1,006) · 1 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-feynman-010"></a>

## Feynman · 14 methods · 1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

949 equation–seed trials available for every method. The noise SD is 1% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AFP_FE | Archive label AFP_FE | 21.92% (208/949) · 1 | 56.06% (532/949) · 7 |
| DSR | Archive label DSR | 19.18% (182/949) · 2 | 27.08% (257/949) · 12 |
| AFP | Archive label AFP | 18.76% (178/949) · 3 | 46.58% (442/949) · 8 |
| gplearn | Archive label gplearn | 17.6% (167/949) · 4 | 31.82% (302/949) · 10 |
| AI Feynman 2.0 | Archive label AIFeynman | 14.01% (133/949) · 5 | 73.66% (699/949) · 4 |
| EPLEX | Archive label EPLEX | 9.38% (89/949) · 6 | 56.48% (536/949) · 6 |
| ITEA | Archive label ITEA | 8.96% (85/949) · 7 | 30.35% (288/949) · 11 |
| GP-GOMEA | Archive label GP-GOMEA | 4.43% (42/949) · 8 | 72.81% (691/949) · 5 |
| Operon | Archive label Operon | 2% (19/949) · 9 | 84.19% (799/949) · 2 |
| BSR | Archive label BSR | 0.1054% (1/949) · 10 | 14.01% (133/949) · 13 |
| FEAT | Archive label FEAT | 0% (0/949) · 11 | 40.25% (382/949) · 9 |
| FFX | Archive label FFX | 0% (0/949) · 11 | 3.69% (35/949) · 14 |
| MRGP | Archive label MRGP | 0% (0/949) · 11 | 88.09% (836/949) · 1 |
| SBP-GP | Archive label SBP-GP | 0% (0/949) · 11 | 75.66% (718/949) · 3 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-feynman-100"></a>

## Feynman · 14 methods · 10% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

937 equation–seed trials available for every method. The noise SD is 10% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| DSR | Archive label DSR | 16.54% (155/937) · 1 | 25.51% (239/937) · 8 |
| gplearn | Archive label gplearn | 16.12% (151/937) · 2 | 25.51% (239/937) · 8 |
| AFP_FE | Archive label AFP_FE | 12.7% (119/937) · 3 | 51.44% (482/937) · 4 |
| AFP | Archive label AFP | 12.06% (113/937) · 4 | 40.13% (376/937) · 6 |
| EPLEX | Archive label EPLEX | 10.14% (95/937) · 5 | 48.24% (452/937) · 5 |
| ITEA | Archive label ITEA | 1.28% (12/937) · 6 | 26.68% (250/937) · 7 |
| AI Feynman 2.0 | Archive label AIFeynman | 0.8538% (8/937) · 7 | 11.95% (112/937) · 11 |
| GP-GOMEA | Archive label GP-GOMEA | 0.5336% (5/937) · 8 | 68.94% (646/937) · 2 |
| FFX | Archive label FFX | 0.1067% (1/937) · 9 | 19.53% (183/937) · 10 |
| Operon | Archive label Operon | 0.1067% (1/937) · 9 | 74.28% (696/937) · 1 |
| BSR | Archive label BSR | 0% (0/937) · 11 | 11.95% (112/937) · 11 |
| FEAT | Archive label FEAT | 0% (0/937) · 11 | 11.42% (107/937) · 13 |
| MRGP | Archive label MRGP | 0% (0/937) · 11 | 3.52% (33/937) · 14 |
| SBP-GP | Archive label SBP-GP | 0% (0/937) · 11 | 55.18% (517/937) · 3 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-strogatz-000"></a>

## Strogatz · 14 methods · 0% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

109 equation–seed trials available for every method. The noise SD is 0% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| GP-GOMEA | Archive label GP-GOMEA | 30.28% (33/109) · 1 | 73.39% (80/109) · 3 |
| AI Feynman 2.0 | Archive label AIFeynman | 29.36% (32/109) · 2 | 39.45% (43/109) · 6 |
| AFP_FE | Archive label AFP_FE | 21.1% (23/109) · 3 | 36.7% (40/109) · 7 |
| DSR | Archive label DSR | 20.18% (22/109) · 4 | 13.76% (15/109) · 12 |
| AFP | Archive label AFP | 14.68% (16/109) · 5 | 25.69% (28/109) · 8 |
| Operon | Archive label Operon | 11.93% (13/109) · 6 | 86.24% (94/109) · 1 |
| SBP-GP | Archive label SBP-GP | 11.93% (13/109) · 6 | 79.82% (87/109) · 2 |
| EPLEX | Archive label EPLEX | 9.17% (10/109) · 8 | 24.77% (27/109) · 9 |
| gplearn | Archive label gplearn | 9.17% (10/109) · 8 | 10.09% (11/109) · 13 |
| ITEA | Archive label ITEA | 7.34% (8/109) · 10 | 20.18% (22/109) · 11 |
| BSR | Archive label BSR | 0.9174% (1/109) · 11 | 22.02% (24/109) · 10 |
| FEAT | Archive label FEAT | 0.9174% (1/109) · 11 | 48.62% (53/109) · 5 |
| FFX | Archive label FFX | 0% (0/109) · 13 | 4.59% (5/109) · 14 |
| MRGP | Archive label MRGP | 0% (0/109) · 13 | 73.39% (80/109) · 3 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-strogatz-001"></a>

## Strogatz · 14 methods · 0.1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

138 equation–seed trials available for every method. The noise SD is 0.1% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| AI Feynman 2.0 | Archive label AIFeynman | 22.46% (31/138) · 1 | 42.03% (58/138) · 6 |
| DSR | Archive label DSR | 19.57% (27/138) · 2 | 15.94% (22/138) · 12 |
| AFP_FE | Archive label AFP_FE | 15.22% (21/138) · 3 | 36.23% (50/138) · 7 |
| AFP | Archive label AFP | 12.32% (17/138) · 4 | 20.29% (28/138) · 9 |
| gplearn | Archive label gplearn | 9.42% (13/138) · 5 | 10.14% (14/138) · 13 |
| EPLEX | Archive label EPLEX | 8.7% (12/138) · 6 | 23.91% (33/138) · 8 |
| GP-GOMEA | Archive label GP-GOMEA | 7.25% (10/138) · 7 | 69.57% (96/138) · 3 |
| ITEA | Archive label ITEA | 7.25% (10/138) · 7 | 20.29% (28/138) · 9 |
| Operon | Archive label Operon | 5.07% (7/138) · 9 | 86.96% (120/138) · 1 |
| BSR | Archive label BSR | 0.7246% (1/138) · 10 | 17.39% (24/138) · 11 |
| FEAT | Archive label FEAT | 0% (0/138) · 11 | 52.17% (72/138) · 5 |
| FFX | Archive label FFX | 0% (0/138) · 11 | 3.62% (5/138) · 14 |
| MRGP | Archive label MRGP | 0% (0/138) · 11 | 74.64% (103/138) · 2 |
| SBP-GP | Archive label SBP-GP | 0% (0/138) · 11 | 68.12% (94/138) · 4 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-strogatz-010"></a>

## Strogatz · 14 methods · 1% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

135 equation–seed trials available for every method. The noise SD is 1% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| DSR | Archive label DSR | 19.26% (26/135) · 1 | 16.3% (22/135) · 11 |
| AFP_FE | Archive label AFP_FE | 11.85% (16/135) · 2 | 35.56% (48/135) · 7 |
| AFP | Archive label AFP | 10.37% (14/135) · 3 | 26.67% (36/135) · 8 |
| AI Feynman 2.0 | Archive label AIFeynman | 9.63% (13/135) · 4 | 41.48% (56/135) · 6 |
| gplearn | Archive label gplearn | 9.63% (13/135) · 4 | 11.11% (15/135) · 13 |
| ITEA | Archive label ITEA | 6.67% (9/135) · 6 | 20% (27/135) · 10 |
| EPLEX | Archive label EPLEX | 4.44% (6/135) · 7 | 21.48% (29/135) · 9 |
| GP-GOMEA | Archive label GP-GOMEA | 1.48% (2/135) · 8 | 66.67% (90/135) · 3 |
| Operon | Archive label Operon | 0.7407% (1/135) · 9 | 84.44% (114/135) · 1 |
| BSR | Archive label BSR | 0% (0/135) · 10 | 16.3% (22/135) · 11 |
| FEAT | Archive label FEAT | 0% (0/135) · 10 | 46.67% (63/135) · 5 |
| FFX | Archive label FFX | 0% (0/135) · 10 | 6.67% (9/135) · 14 |
| MRGP | Archive label MRGP | 0% (0/135) · 10 | 48.89% (66/135) · 4 |
| SBP-GP | Archive label SBP-GP | 0% (0/135) · 10 | 71.11% (96/135) · 2 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-field-strogatz-100"></a>

## Strogatz · 14 methods · 10% noise

[William La Cava et al. (2021)](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html) · NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · [Ground-truth release · 14-way intersection](docs/srbench-audit.md)

138 equation–seed trials available for every method. The noise SD is 10% of the target RMS.

Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds per target with a separate symbolic check.

| Method | Configuration | Symbolic success ↑ | Test R² > 0.999 ↑ |
| --- | --- | ---: | ---: |
| DSR | Archive label DSR | 15.22% (21/138) · 1 | 14.49% (20/138) · 6 |
| gplearn | Archive label gplearn | 9.42% (13/138) · 2 | 10.14% (14/138) · 10 |
| AFP | Archive label AFP | 4.35% (6/138) · 3 | 18.12% (25/138) · 4 |
| AFP_FE | Archive label AFP_FE | 2.17% (3/138) · 4 | 24.64% (34/138) · 2 |
| AI Feynman 2.0 | Archive label AIFeynman | 2.17% (3/138) · 4 | 11.59% (16/138) · 8 |
| EPLEX | Archive label EPLEX | 2.17% (3/138) · 4 | 13.04% (18/138) · 7 |
| ITEA | Archive label ITEA | 1.45% (2/138) · 7 | 16.67% (23/138) · 5 |
| BSR | Archive label BSR | 0% (0/138) · 8 | 10.87% (15/138) · 9 |
| FEAT | Archive label FEAT | 0% (0/138) · 8 | 20.29% (28/138) · 3 |
| FFX | Archive label FFX | 0% (0/138) · 8 | 3.62% (5/138) · 12 |
| GP-GOMEA | Archive label GP-GOMEA | 0% (0/138) · 8 | 31.88% (44/138) · 1 |
| MRGP | Archive label MRGP | 0% (0/138) · 8 | 0% (0/138) · 13 |
| Operon | Archive label Operon | 0% (0/138) · 8 | 4.35% (6/138) · 11 |
| SBP-GP | Archive label SBP-GP | 0% (0/138) · 8 | 0% (0/138) · 13 |

**Limitations** · Missing trials remove an entire key from this panel. This can select an easier subset. Pairwise panels retain additional trials. A scale or offset is allowed.

<a id="panel-xie-ai-feynman"></a>

## Search roles on Feynman tasks

[Zikai Xie et al. (2026)](https://arxiv.org/abs/2607.04156v1) · arXiv · v1 · Preprint · [Supplementary Note 4 · paired recount](docs/xie-audit.md)

73 shared valid equations out of 74. III.19.51 lacks a controller formula. The summary below excludes this problem from all six rows. Arithmetic mean ± sample SD across equations. Accuracy counts individual predictions within a relative tolerance of 10%.

The controller used up to ten adaptive rounds. PySR used 200 iterations. LLM-SR had up to 2,500 proposals and the modified DrSR had 40.

| Method | Configuration | Points within 10% ↑ | Mean NMSE ↓ |
| --- | --- | ---: | ---: |
| LLM-PySR | Controller | 95.71 ± 16.49% · 1 | 0.0341 ± 0.15238 · 2 |
| Candidate decider | Selector ablation | 95.17 ± 18.5% · 2 | 0.0303 ± 0.13559 · 1 |
| PySR | Standalone | 90.1 ± 26.11% · 3 | 0.10578 ± 0.41516 · 4 |
| LLM-SR | Author adaptation | 89.03 ± 27.19% · 4 | 0.05137 ± 0.16789 · 3 |
| Equation author | Proposer ablation | 86.92 ± 26% · 5 | 0.3928 ± 2.06503 · 6 |
| DrSR | Author adaptation | 67.26 ± 38.11% · 6 | 0.16687 ± 0.26189 · 5 |

**Limitations** · The appendix and Extended Data Table 1 disagree on some aggregates. These rows use the appendix. They cover prediction, with unmatched search budgets.

<a id="panel-xie-complex-formula"></a>

## Seven stress-test formulas

[Zikai Xie et al. (2026)](https://arxiv.org/abs/2607.04156v1) · arXiv · v1 · Preprint · [Supplementary Note 4 · paired recount](docs/xie-audit.md)

All seven additional equations. This is a small, selected collection of stress tests. Arithmetic mean ± sample SD across equations. Accuracy counts individual predictions within a relative tolerance of 10%.

The controller used up to ten adaptive rounds. PySR used 200 iterations. LLM-SR had up to 2,500 proposals and the modified DrSR had 40.

| Method | Configuration | Points within 10% ↑ | Mean NMSE ↓ |
| --- | --- | ---: | ---: |
| LLM-PySR | Controller | 86.3 ± 32.09% · 1 | 0.00293 ± 0.005712 · 1 |
| LLM-SR | Author adaptation | 82.82 ± 37.1% · 2 | 0.157 ± 0.40618 · 6 |
| DrSR | Author adaptation | 80.96 ± 36.4% · 3 | 0.04772 ± 0.11689 · 3 |
| Candidate decider | Selector ablation | 78.91 ± 31.06% · 4 | 0.02042 ± 0.04939 · 2 |
| Equation author | Proposer ablation | 75.2 ± 35.8% · 5 | 0.05431 ± 0.10327 · 4 |
| PySR | Standalone | 61.68 ± 37.3% · 6 | 0.07302 ± 0.15037 · 5 |

**Limitations** · The appendix and Extended Data Table 1 disagree on some aggregates. These rows use the appendix. They cover prediction, with unmatched search budgets.

<a id="panel-xie-cost"></a>

## Tokens used by search role

[Zikai Xie et al. (2026)](https://arxiv.org/abs/2607.04156v1) · arXiv · v1 · Preprint · [Supplementary Note 4 · all attempts](docs/xie-audit.md)

74 attempted problems per language-model role, including the missing controller result. PySR alone uses no LLM tokens and is outside this comparison.

The controller used up to ten adaptive rounds. PySR used 200 iterations. LLM-SR had up to 2,500 proposals and the modified DrSR had 40.

| Method | Configuration | Mean tokens (tokens) ↓ | Median tokens (tokens) ↓ |
| --- | --- | ---: | ---: |
| LLM-PySR | Controller | 110,647.5 · 1 | 89,525 · 2 |
| Equation author | Proposer ablation | 449,627 · 2 | 266,136 · 3 |
| Candidate decider | Selector ablation | 838,008 · 3 | 70,869.5 · 1 |
| LLM-SR | Author adaptation | 2,208,134.8 · 4 | 2,109,373 · 4 |
| DrSR | Author adaptation | 3,002,386.2 · 5 | 2,835,146.5 · 5 |

**Limitations** · Eight identical large entries affect the selector mean. The printed summary differs from the appendix. Token cost excludes numerical search, hardware and elapsed time.

<a id="panel-evo"></a>

## Exact recovery and close fits

[Artem Andrianov (2026)](https://arxiv.org/abs/2606.28381v2) · arXiv · v2 · Preprint · [Table 4 and notes a–d, PDF p. 12](https://arxiv.org/pdf/2606.28381v2#page=12)

216 laws in five suites. Clean holdout of 400 rows per law. The verdict uses the paper’s symbolic test and constant snapping. The broader category also accepts numerical agreement on an expanded domain.

300 s per law, four threads, seed 42. The time column reports medians. Solvers can stop earlier.

| Method | Configuration | Exact (equations) ↑ | Exact or numerically equivalent (equations) ↑ | Test R² ≥ 0.999 (equations) ↑ | Median time (s) ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| EvoMath | Full budget · suite-informed | 179 · 1 | 201 · 1 | 206 · 1 | 8 · 1 |
| PySR | 2.7.2 | 125 · 2 | 144 · 2 | 194 · 2 | 300 · 3 |
| Operon | pyoperon 0.6.1 | 60 · 3 | 105 · 3 | 193 · 3 | 16 · 2 |
| gplearn | Study baseline | 27 · 4 | 29 · 4 | 39 · 4 | 301 · 4 |

**Limitations** · The released EvoMath implementation was adapted after seeing this suite. Its score is developmental. The two labels are specific to this study. Operator export can change the gplearn predictions. Operon export was checked at lower numeric precision.

<a id="panel-transform"></a>

## Transformed physics problems

[Parshin Shojaee et al. (2025)](https://proceedings.mlr.press/v267/shojaee25a.html) · ICML 2025 · Proceedings · Peer reviewed · [Tables 1 and 3, §2.3 and Appendix F, pp. 5–6 and 23](https://creddy.net/papers/ICML25.pdf#page=23)

111 LSR-Transform equations. GPT-4o judged possible structural equivalence after constant replacement. The 10% test requires all evaluation points of a problem to pass.

1,000 model calls per LLM problem. The standalone PySR evaluation cap is described as equivalent, with an unspecified mapping.

| Method | Configuration | Structure judged equivalent ↑ | All points within 10% ↑ |
| --- | --- | ---: | ---: |
| LLM-SR | GPT-4o-mini | 31.53% · 1 | 39.64% · 5 |
| LLM-SR | Llama-3.1-8B-Instruct | 30.63% · 2 | 38.55% · 6 |
| LaSR | GPT-3.5-turbo | 12.61% · 3 | 47.74% · 3 |
| LLM-SR | GPT-3.5-turbo | 10.81% · 4 | 10.81% · 7 |
| SGA | GPT-4o-mini | 9.91% · 5 | 8.11% · 8 |
| PySR | Standalone | 8.11% · 6 | 56.76% · 1 |
| DataBlind | GPT-4o-mini | 7.21% · 7 | 6.306% · 9 |
| LaSR | GPT-4o-mini | 6.31% · 8 | 50.45% · 2 |
| LaSR | Llama-3.1-8B-Instruct | 5.41% · 9 | 45.94% · 4 |

**Limitations** · The source uses 239 problems overall. These rows are one 111-problem subset. Standalone PySR had no prose context. Rows use named backbones from Table 1 and the standalone baseline from Table 3. The judge cannot certify coefficient recovery.

<a id="panel-concepts"></a>

## Concept-guided formula search

[Arya Grayeli et al. (2024)](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf) · NeurIPS 2024 · Proceedings · Peer reviewed · [Tables 1–2, §4.1, Appendix A.4.1 and Table 5](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf#page=6)

100 Feynman equations with added noise and irrelevant inputs. Count exact solutions under the authors’ classification.

40 iterations with shared PySR search settings. The call probability changes the amount of LLM work.

| Method | Configuration | Exact solutions (equations) ↑ |
| --- | --- | ---: |
| LaSR | GPT-3.5-turbo, p = 1% | 72 · 1 |
| LaSR | Llama 3 8B, p = 10% | 71 · 2 |
| LaSR | Llama 3 8B, p = 5% | 69 · 3 |
| LaSR | Llama 3 8B, p = 1% | 67 · 4 |
| PySR | No concept guidance | 59 · 5 |

**Limitations** · Tables 1–2 (p. 6) report 72/100 for LaSR. The introduction (p. 2) reports 66/100. The comparison uses the tables and excludes scores imported from other studies.

<a id="panel-recursive"></a>

## Recursive structure discovery

[Wassim Tenachi et al. (2026)](https://arxiv.org/abs/2612.43955v1) · arXiv · v1 · Preprint · [§3.3, Table 5, PDF pp. 12–13 and Appendix F](https://arxiv.org/pdf/2612.43955v1#page=12)

116 noiseless SRBench Feynman equations. The authors compare structure-informed reinforcement learning and ablations. Rates are reported over two seeds.

One million expression evaluations per equation in the stated protocol. Structural analysis has additional runtime.

| Method | Configuration | Exact recovery ↑ |
| --- | --- | ---: |
| Recursive SR | Full method | 72.4% · 1 |
| Recursive SR | No nested detector | 65.5% · 2 |
| Recursive SR | No additive detector | 65.1% · 3 |
| Recursive SR | Rigid prior | 64.7% · 4 |
| Recursive SR | No sub-function length prior | 63.4% · 5 |
| Recursive SR | MLP in place of NestyNet | 62.1% · 6 |
| Recursive SR | No multiplicative detector | 59.5% · 7 |
| Recursive SR | No prior structure analysis, with units | 58.6% · 8 |
| Recursive SR | RL only, no dimensions | 43.5% · 9 |
| Recursive SR | Rigid prior without length prior | 29.3% · 10 |

**Limitations** · Within-study ablations only. The 10% noise result in Table 1 is 61.2% for the full method. That table takes comparator scores from prior studies and is excluded from ranking.

<a id="panel-verifier"></a>

## Structural feedback on Physics

[Letian Huang et al. (2026)](https://arxiv.org/abs/2610.20685v1) · arXiv · v1 · Preprint · [§4.1, Eq. 11 and Table 4, pp. 7–9](https://arxiv.org/pdf/2610.20685v1#page=9)

44 Physics tasks per seed, three seeds. True normalized tree edit distance measures structural error. The two numerical metrics discard the worst 5% of points per equation.

400 slots per task in each arm, with the same generation and retention schedule. Means ± sample SD across three seeds.

| Method | Configuration | Normalized tree distance ↓ | Retained points all within 1% ↑ | Trimmed NMSE ↓ |
| --- | --- | ---: | ---: | ---: |
| L2G-SR | Structural feedback | 0.239 ± 0.01 · 1 | 89.39 ± 3.47% · 1 | 0.0002702 ± 0.0001109 · 1 |
| L2G-SR | Numerical feedback | 0.361 ± 0.112 · 2 | 74.24 ± 10.74% · 2 | 0.002264 ± 0.00259 · 2 |

**Limitations** · Acc uses the maximum retained relative error with a denominator floor of 10⁻¹². The 240-task edition includes 44 Physics tasks. The score column is the intervention. Slots do not measure training or inference cost.

<a id="panel-sr25"></a>

## Black-box prediction profiles

[Guilherme S. Imai Aldeia et al. (2025)](https://doi.org/10.1145/3712255.3734309) · GECCO Companion 2025 · Proceedings · Peer reviewed · [Figs. 2–3, proceedings p. 2534](https://cavalab.org/assets/papers/Imai%20Aldeia%20et%20al.%20-%202025%20-%20Call%20for%20Action%20towards%20the%20next%20generation%20of%20sy.pdf#page=6)

12 black-box prediction datasets. Area under the performance profile for test R² thresholds from zero to one. Best of 30 seeded runs per dataset.

Three-fold tuning within training, up to 6 h for tuning and 1 h for the final fit. One core per job.

| Method | Configuration | Best-run profile AUC ↑ |
| --- | --- | ---: |
| Operon | Study configuration | 0.68 · 1 |
| PySR | Study configuration | 0.59 · 2 |

**Limitations** · Selected pair from 25 methods. This AUC summarizes a predictive performance profile and says nothing about recovery of a known equation.

<a id="panel-hybrid-sr"></a>

## SRBench under a CPU time limit

[Henrik Voigt et al. (2026)](https://arxiv.org/abs/2612.12051v1) · arXiv · v1 · Preprint · [Table 1 and §4, PDF pp. 5–6 and Supplement E, pp. 40–43](https://arxiv.org/pdf/2612.12051v1#page=6)

127 of 130 selected SRBench tasks. Each has 8,000 training points, 1,000 for validation and 1,000 each for in-domain and out-of-domain testing.

600 CPU s per task on one Xeon Gold 6226R core. LLM inference adds work outside this CPU budget. External baselines ran once. Stochastic strategies report a mean ± SD over five runs.

| Method | Configuration | Joint numerical solve ↑ | OOD points within 1% ↑ |
| --- | --- | ---: | ---: |
| HybridSR | Orchestrator with data | 91.3 ± 1% · 1 | 94.9 ± 0.4% · 3 |
| HybridSR | Orchestrator without data | 89.8 ± 1.6% · 2 | 94 ± 1.2% · 4 |
| HybridSR | Best pipeline | 88.5 ± 0.4% · 3 | 95.5 ± 0.1% · 1 |
| HybridSR | Best portfolio | 87.1 ± 0.4% · 4 | 95 ± 0.3% · 2 |
| Sparse regression | Single strategy | 81.9% · 5 | 93.8% · 5 |
| HybridSR | Random policy | 81.1 ± 1% · 6 | 89.3 ± 1.5% · 6 |
| Local search | Single strategy | 63 ± 0.8% · 7 | 79.4 ± 0.8% · 7 |
| Operon | 0.3.4 · single run | 59.1% · 8 | 69.3% · 9 |
| PySR | 1.5.8 · single run | 58.3% · 9 | 75% · 8 |
| E2E | Single run | 31.5% · 10 | 14.2% · 10 |

**Limitations** · Solving requires NMSE ≤ 10⁻¹² on both tests after refitting constants with an offset or scale. OOD accuracy instead counts points within 1% for the model as selected. The source used validation BIC. Selected strategies are shown and the hindsight oracle is excluded.

<a id="panel-hybrid-noise-sr"></a>

## Noise sensitivity on SRBench

[Henrik Voigt et al. (2026)](https://arxiv.org/abs/2612.12051v1) · arXiv · v1 · Preprint · [Supplement H.2, Table 24, PDF pp. 57–59 and Supplement E, pp. 40–43](https://arxiv.org/pdf/2612.12051v1#page=58)

127 of 130 selected SRBench tasks. Each has 8,000 training points, 1,000 for validation and 1,000 each for in-domain and out-of-domain testing. Gaussian noise is applied only to training and validation as a fraction of training target RMS.

600 CPU s per task on one Xeon Gold 6226R core. LLM inference adds work outside this CPU budget. First run at each level, including the noiseless comparison.

| Method | Configuration | Solved, no noise ↑ | Solved, 1% noise ↑ | Solved, 10% noise ↑ |
| --- | --- | ---: | ---: | ---: |
| HybridSR | Orchestrator with data | 90.6% · 1 | 88.2% · 1 | 66.9% · 1 |
| HybridSR | Orchestrator without data | 89.8% · 2 | 81.9% · 2 | 66.1% · 2 |
| HybridSR | Best pipeline or portfolio | 89% · 3 | 76.4% · 3 | 62.2% · 3 |
| HybridSR | Best portfolio | 87.4% · 4 | 76.4% · 3 | 62.2% · 3 |
| HybridSR | Random policy | 81.1% · 5 | 66.1% · 5 | 58.3% · 5 |
| Operon | 0.3.4 · single run | 59.1% · 6 | 56.7% · 7 | 53.5% · 7 |
| PySR | 1.5.8 · single run | 58.3% · 7 | 59.8% · 6 | 57.5% · 6 |
| E2E | External | 31.5% · 8 | 25.2% · 8 | 13.4% · 10 |
| DSR | External | 25.2% · 9 | 18.9% · 10 | 22% · 8 |
| NeSymReS | External | 23.6% · 10 | 22% · 9 | 12.6% · 11 |
| gplearn | External | 12.6% · 11 | 12.6% · 11 | 17.3% · 9 |

**Limitations** · Solving requires NMSE ≤ 10⁻¹² on both tests after refitting constants with an offset or scale. This single-run table differs from the main five-run summaries. The authors found no significant advantage over the best fixed configuration at 10% after correction. No uncertainty is given for these individual rows.

<a id="panel-hybrid-llm"></a>

## LLM-SRBench under a CPU time limit

[Henrik Voigt et al. (2026)](https://arxiv.org/abs/2612.12051v1) · arXiv · v1 · Preprint · [Table 1 and §4, PDF pp. 5–6 and Supplement E, pp. 40–43](https://arxiv.org/pdf/2612.12051v1#page=6)

237 of 240 selected LLM-SRBench tasks. Each has 8,000 training points, 1,000 for validation and 1,000 each for in-domain and out-of-domain testing.

600 CPU s per task on one Xeon Gold 6226R core. LLM inference adds work outside this CPU budget. External baselines ran once. Stochastic strategies report a mean ± SD over five runs.

| Method | Configuration | Joint numerical solve ↑ | OOD points within 1% ↑ |
| --- | --- | ---: | ---: |
| HybridSR | Orchestrator with data | 73.6 ± 2.3% · 1 | 94.5 ± 0.3% · 1 |
| HybridSR | Best pipeline | 72.3 ± 0.4% · 2 | 91.8 ± 0.2% · 4 |
| HybridSR | Orchestrator without data | 71.5 ± 1% · 3 | 94.5 ± 0.1% · 1 |
| HybridSR | Best portfolio | 65.6 ± 1.1% · 4 | 92.5 ± 0.6% · 3 |
| HybridSR | Random policy | 57.6 ± 1.9% · 5 | 84.4 ± 1.4% · 6 |
| Local search | Single strategy | 53.7 ± 1.1% · 6 | 82.7 ± 0.6% · 7 |
| Sparse regression | Single strategy | 48.5% · 7 | 86.9% · 5 |
| PySR | 1.5.8 · single run | 27.8% · 8 | 57.9% · 8 |
| Operon | 0.3.4 · single run | 20.3% · 9 | 47.5% · 9 |
| E2E | Single run | 6.8% · 10 | 13.6% · 10 |

**Limitations** · Solving requires NMSE ≤ 10⁻¹² on both tests after refitting constants with an offset or scale. OOD accuracy instead counts points within 1% for the model as selected. The source used validation BIC. Selected strategies are shown and the hindsight oracle is excluded.

<a id="panel-hybrid-noise-llm"></a>

## Noise sensitivity on LLM-SRBench

[Henrik Voigt et al. (2026)](https://arxiv.org/abs/2612.12051v1) · arXiv · v1 · Preprint · [Supplement H.2, Table 24, PDF pp. 57–59 and Supplement E, pp. 40–43](https://arxiv.org/pdf/2612.12051v1#page=58)

237 of 240 selected LLM-SRBench tasks. Each has 8,000 training points, 1,000 for validation and 1,000 each for in-domain and out-of-domain testing. Gaussian noise is applied only to training and validation as a fraction of training target RMS.

600 CPU s per task on one Xeon Gold 6226R core. LLM inference adds work outside this CPU budget. First run at each level, including the noiseless comparison.

| Method | Configuration | Solved, no noise ↑ | Solved, 1% noise ↑ | Solved, 10% noise ↑ |
| --- | --- | ---: | ---: | ---: |
| HybridSR | Orchestrator with data | 74.7% · 1 | 47.3% · 1 | 27% · 1 |
| HybridSR | Best pipeline or portfolio | 72.6% · 2 | 36.3% · 3 | 24.5% · 3 |
| HybridSR | Orchestrator without data | 70% · 3 | 44.7% · 2 | 26.2% · 2 |
| HybridSR | Best portfolio | 67.1% · 4 | 34.2% · 4 | 24.5% · 3 |
| HybridSR | Random policy | 55.7% · 5 | 30.8% · 5 | 20.7% · 5 |
| PySR | 1.5.8 · single run | 27.8% · 6 | 23.6% · 6 | 20.7% · 5 |
| Operon | 0.3.4 · single run | 20.3% · 7 | 19.4% · 7 | 19% · 7 |
| E2E | External | 6.8% · 8 | 4.6% · 8 | 3% · 8 |
| DSR | External | 3% · 9 | 3.8% · 9 | 2.1% · 10 |
| NeSymReS | External | 2.1% · 10 | 0.8% · 10 | 0.4% · 11 |
| gplearn | External | 0.8% · 11 | 0.8% · 10 | 2.5% · 9 |

**Limitations** · Solving requires NMSE ≤ 10⁻¹² on both tests after refitting constants with an offset or scale. This single-run table differs from the main five-run summaries. The authors found no significant advantage over the best fixed configuration at 10% after correction. No uncertainty is given for these individual rows.

<a id="panel-llmsr-1"></a>

## Oscillation 1 beyond the training range

[Parshin Shojaee et al. (2025)](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf) · ICLR 2025 · Proceedings · Peer reviewed · [Table 1, p. 7 and Appendix A.2, p. 14](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf#page=7)

One constructed task. Normalized mean squared error (NMSE) reported in and outside the training domain.

About 2,500 LLM-SR prompt iterations with four proposals per prompt. PySR allowed up to 2 million iterations. The authors report the best of five baseline replicates.

| Method | Configuration | OOD NMSE ↓ | In-domain NMSE ↓ |
| --- | --- | ---: | ---: |
| LLM-SR | Mixtral-8×7B | 0.0002 · 1 | 7.89e-08 · 1 |
| LLM-SR | GPT-3.5-turbo | 0.0005 · 2 | 4.65e-07 · 2 |
| uDSR | Study baseline | 0.0007 · 3 | 0.0003 · 3 |
| DSR | Study baseline | 0.2454 · 4 | 0.0087 · 7 |
| PySR | Standalone | 0.3106 · 5 | 0.0009 · 4 |
| E2E | Study baseline | 0.3722 · 6 | 0.0082 · 6 |
| NeSymReS | Study baseline | 0.5377 · 7 | 0.0047 · 5 |
| gplearn | Study baseline | 0.5567 · 8 | 0.0155 · 8 |

**Limitations** · Uncertainty and the LLM-SR repetition count are unavailable. One case cannot establish a method-wide advantage.

<a id="panel-llmsr-2"></a>

## Oscillation 2 beyond the training range

[Parshin Shojaee et al. (2025)](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf) · ICLR 2025 · Proceedings · Peer reviewed · [Table 1, p. 7 and Appendix A.2, p. 14](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf#page=7)

One constructed task. Normalized mean squared error (NMSE) reported in and outside the training domain.

About 2,500 LLM-SR prompt iterations with four proposals per prompt. PySR allowed up to 2 million iterations. The authors report the best of five baseline replicates.

| Method | Configuration | OOD NMSE ↓ | In-domain NMSE ↓ |
| --- | --- | ---: | ---: |
| LLM-SR | GPT-3.5-turbo | 3.81e-05 · 1 | 2.12e-07 · 1 |
| uDSR | Study baseline | 0.0015 · 2 | 0.0032 · 4 |
| PySR | Standalone | 0.0098 · 3 | 0.0002 · 2 |
| LLM-SR | Mixtral-8×7B | 0.0291 · 4 | 0.003 · 3 |
| E2E | Study baseline | 0.1911 · 5 | 0.1401 · 6 |
| DSR | Study baseline | 0.1945 · 6 | 0.058 · 5 |
| NeSymReS | Study baseline | 0.6472 · 7 | 0.2488 · 7 |
| gplearn | Study baseline | 3.188 · 8 | 0.7551 · 8 |

**Limitations** · Uncertainty and the LLM-SR repetition count are unavailable. One case cannot establish a method-wide advantage.

<a id="panel-llmsr-3"></a>

## E. coli growth beyond the training range

[Parshin Shojaee et al. (2025)](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf) · ICLR 2025 · Proceedings · Peer reviewed · [Table 1, p. 7 and Appendix A.2, p. 14](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf#page=7)

One constructed task. Normalized mean squared error (NMSE) reported in and outside the training domain.

About 2,500 LLM-SR prompt iterations with four proposals per prompt. PySR allowed up to 2 million iterations. The authors report the best of five baseline replicates.

| Method | Configuration | OOD NMSE ↓ | In-domain NMSE ↓ |
| --- | --- | ---: | ---: |
| LLM-SR | Mixtral-8×7B | 0.0037 · 1 | 0.0026 · 1 |
| LLM-SR | GPT-3.5-turbo | 0.0264 · 2 | 0.0214 · 2 |
| PySR | Standalone | 1.0141 · 3 | 0.0376 · 3 |
| gplearn | Study baseline | 1.039 · 4 | 1.081 · 7 |
| E2E | Study baseline | 1.4467 · 5 | 0.6321 · 5 |
| DSR | Study baseline | 2.4291 · 6 | 0.9451 · 6 |
| uDSR | Study baseline | 5.4584 · 7 | 0.3322 · 4 |

**Limitations** · Uncertainty and the LLM-SR repetition count are unavailable. One case cannot establish a method-wide advantage. NeSymReS had no supported result.

<a id="panel-llmsr-4"></a>

## Stress–strain beyond the training range

[Parshin Shojaee et al. (2025)](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf) · ICLR 2025 · Proceedings · Peer reviewed · [Table 1, p. 7 and Appendix A.2, p. 14](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf#page=7)

One measured tensile dataset without a specified ground-truth law. Normalized mean squared error (NMSE) reported in and outside the training domain.

About 2,500 LLM-SR prompt iterations with four proposals per prompt. PySR allowed up to 2 million iterations. The authors report the best of five baseline replicates.

| Method | Configuration | OOD NMSE ↓ | In-domain NMSE ↓ |
| --- | --- | ---: | ---: |
| LLM-SR | GPT-3.5-turbo | 0.0516 · 1 | 0.021 · 2 |
| LLM-SR | Mixtral-8×7B | 0.0946 · 2 | 0.0162 · 1 |
| PySR | Standalone | 0.1304 · 3 | 0.0331 · 3 |
| uDSR | Study baseline | 0.1761 · 4 | 0.0502 · 4 |
| gplearn | Study baseline | 0.4091 · 5 | 0.1063 · 5 |
| E2E | Study baseline | 0.5867 · 6 | 0.2262 · 6 |
| NeSymReS | Study baseline | 0.6377 · 7 | 0.7928 · 8 |
| DSR | Study baseline | 1.108 · 8 | 0.3326 · 7 |

**Limitations** · Uncertainty and the LLM-SR repetition count are unavailable. One case cannot establish a method-wide advantage.

<a id="panel-drsr-1"></a>

## Dual reasoning on Oscillation 1

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Table 1, §4.4 and Appendix A, pp. 7 and 13](https://arxiv.org/pdf/2506.04282v1#page=7)

One selected case. Accuracy is the fraction of individual predictions within 0.1% relative error.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | Points within 0.1% ↑ | NMSE ↓ |
| --- | --- | ---: | ---: |
| DrSR | Mixtral | 83.92% · 1 | 3.14e-07 · 1 |
| DrSR | Llama 3.1 | 77.98% · 2 | 5.4e-07 · 2 |
| LLM-SR | Llama 3.1 | 12.67% · 3 | 2.55e-05 · 3 |
| LLM-SR | Mixtral | 5.9% · 4 | 0.0001 · 4 |
| PySR | 0.18.2 | 3.8% · 5 | 0.0003 · 6 |
| LaSR | Llama 3.1 | 2.79% · 6 | 0.7485 · 10 |
| LaSR | Mixtral | 1.99% · 7 | 0.3332 · 9 |
| uDSR | Study baseline | 1.78% · 8 | 0.0002 · 5 |
| DSR | Study baseline | 0.42% · 9 | 0.01916 · 7 |
| gplearn | Study baseline | 0.11% · 10 | 0.0972 · 8 |

**Limitations** · This paper uses a different protocol from the ICLR LLM-SR study. The Table 1 columns cover seven underlying tasks. Repetition uncertainty is unavailable.

<a id="panel-drsr-2"></a>

## Dual reasoning on Oscillation 2

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Table 1, §4.4 and Appendix A, pp. 7 and 13](https://arxiv.org/pdf/2506.04282v1#page=7)

One selected case. Accuracy is the fraction of individual predictions within 0.1% relative error.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | Points within 0.1% ↑ | NMSE ↓ |
| --- | --- | ---: | ---: |
| DrSR | Mixtral | 99.94% · 1 | 1.8e-12 · 1 |
| DrSR | Llama 3.1 | 99.33% · 2 | 1.23e-09 · 2 |
| LLM-SR | Llama 3.1 | 8.2% · 3 | 4.7e-05 · 4 |
| LLM-SR | Mixtral | 7.62% · 4 | 4.59e-05 · 3 |
| PySR | 0.18.2 | 7.02% · 5 | 0.0002 · 5 |
| LaSR | Mixtral | 1.64% · 6 | 0.0058 · 6 |
| LaSR | Llama 3.1 | 1.09% · 7 | 0.031 · 7 |
| uDSR | Study baseline | 0.36% · 8 | 0.0856 · 8 |
| DSR | Study baseline | 0.24% · 9 | 0.1793 · 9 |
| gplearn | Study baseline | 0.05% · 10 | 0.2 · 10 |

**Limitations** · This paper uses a different protocol from the ICLR LLM-SR study. The Table 1 columns cover seven underlying tasks. Repetition uncertainty is unavailable.

<a id="panel-drsr-3"></a>

## Dual reasoning on E. coli growth

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Table 1, §4.4 and Appendix A, pp. 7 and 13](https://arxiv.org/pdf/2506.04282v1#page=7)

One selected case. Accuracy is the fraction of individual predictions within 10% relative error.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | Points within 10% ↑ | NMSE ↓ |
| --- | --- | ---: | ---: |
| DrSR | Mixtral | 5.12% · 1 | 0.0195 · 1 |
| DrSR | Llama 3.1 | 3.64% · 2 | 0.0797 · 2 |
| LaSR | Llama 3.1 | 3.44% · 3 | 0.1349 · 3 |
| PySR | 0.18.2 | 2.8% · 4 | 0.4068 · 6 |
| LaSR | Mixtral | 2.32% · 5 | 0.2955 · 5 |
| LLM-SR | Mixtral | 2.08% · 6 | 0.2282 · 4 |
| LLM-SR | Llama 3.1 | 1.36% · 7 | 0.5815 · 8 |
| uDSR | Study baseline | 1.12% · 8 | 0.5059 · 7 |
| gplearn | Study baseline | 0.76% · 9 | 1.002 · 10 |
| DSR | Study baseline | 0.64% · 10 | 0.8294 · 9 |

**Limitations** · This paper uses a different protocol from the ICLR LLM-SR study. The Table 1 columns cover seven underlying tasks. Repetition uncertainty is unavailable.

<a id="panel-drsr-4"></a>

## Dual reasoning on Stress–strain

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Table 1, §4.4 and Appendix A, pp. 7 and 13](https://arxiv.org/pdf/2506.04282v1#page=7)

One selected case. Accuracy is the fraction of individual predictions within 10% relative error.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | Points within 10% ↑ | NMSE ↓ |
| --- | --- | ---: | ---: |
| DrSR | Mixtral | 88.28% · 1 | 0.0156 · 1 |
| LLM-SR | Llama 3.1 | 76.21% · 2 | 0.0333 · 4 |
| DrSR | Llama 3.1 | 72.95% · 3 | 0.023 · 2 |
| LaSR | Llama 3.1 | 71.84% · 4 | 0.032 · 3 |
| PySR | 0.18.2 | 70.6% · 5 | 0.0347 · 5 |
| LLM-SR | Mixtral | 68.1% · 6 | 0.053 · 6 |
| DSR | Study baseline | 59.85% · 7 | 0.3435 · 8 |
| uDSR | Study baseline | 59.15% · 8 | 0.0639 · 7 |
| gplearn | Study baseline | 28.43% · 9 | 0.3496 · 9 |
| LaSR | Mixtral | 20.52% · 10 | 1.1923 · 10 |

**Limitations** · This paper uses a different protocol from the ICLR LLM-SR study. The Table 1 columns cover seven underlying tasks. Repetition uncertainty is unavailable.

<a id="panel-drsr-5"></a>

## Dual reasoning on LSR-Transform pair

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Table 1, §4.4 and Appendix A, pp. 7 and 13](https://arxiv.org/pdf/2506.04282v1#page=7)

Two transformed cases averaged in the source. Accuracy is the fraction of individual predictions within 10% relative error.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | Points within 10% ↑ | NMSE ↓ |
| --- | --- | ---: | ---: |
| DrSR | Llama 3.1 | 96.32% · 1 | 0.0006 · 1 |
| LLM-SR | Llama 3.1 | 93.73% · 2 | 0.0008 · 2 |
| DrSR | Mixtral | 92.51% · 3 | 0.0055 · 8 |
| LaSR | Llama 3.1 | 92.3% · 4 | 0.0031 · 5 |
| LaSR | Mixtral | 91.94% · 5 | 0.0029 · 4 |
| LLM-SR | Mixtral | 90.79% · 6 | 0.0036 · 7 |
| gplearn | Study baseline | 86.67% · 7 | 0.007 · 9 |
| uDSR | Study baseline | 82.62% · 8 | 0.0012 · 3 |
| DSR | Study baseline | 70.94% · 9 | 0.015 · 10 |
| PySR | 0.18.2 | 50.57% · 10 | 0.0034 · 6 |

**Limitations** · This paper uses a different protocol from the ICLR LLM-SR study. The Table 1 columns cover seven underlying tasks. Repetition uncertainty is unavailable.

<a id="panel-drsr-6"></a>

## Dual reasoning on LSR-Synth CRK0

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Table 1, §4.4 and Appendix A, pp. 7 and 13](https://arxiv.org/pdf/2506.04282v1#page=7)

One selected case. Accuracy is the fraction of individual predictions within 10% relative error.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | Points within 10% ↑ | NMSE ↓ |
| --- | --- | ---: | ---: |
| PySR | 0.18.2 | 100% · 1 | 8.49e-07 · 5 |
| uDSR | Study baseline | 98.6% · 2 | 1.44e-07 · 4 |
| DrSR | Llama 3.1 | 98% · 3 | 1.75e-08 · 1 |
| LaSR | Llama 3.1 | 95.4% · 4 | 6.52e-08 · 2 |
| DrSR | Mixtral | 95.2% · 5 | 8.87e-08 · 3 |
| LaSR | Mixtral | 94.2% · 6 | 2.49e-06 · 7 |
| LLM-SR | Llama 3.1 | 87% · 7 | 2.52e-06 · 8 |
| LLM-SR | Mixtral | 77.6% · 8 | 1.09e-06 · 6 |
| DSR | Study baseline | 2% · 9 | 1.32e-05 · 9 |
| gplearn | Study baseline | 0.8% · 10 | 1.0373 · 10 |

**Limitations** · This paper uses a different protocol from the ICLR LLM-SR study. The Table 1 columns cover seven underlying tasks. Repetition uncertainty is unavailable.

<a id="panel-drsr-noise-1"></a>

## Oscillation 1 at σ = 0.001

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Appendix F, Table 2, p. 21](https://arxiv.org/pdf/2506.04282v1#page=21)

One oscillator with Gaussian training noise, σ = 0.001. Table 2 uses a 1% point-level relative tolerance on both splits.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | OOD points within 1% ↑ | OOD NMSE ↓ | ID points within 1% ↑ | In-domain NMSE ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| DrSR | Llama 3.1 | 31.98% · 1 | 0.0006 · 1 | 93.24% · 1 | 6.46e-06 · 1 |
| LLM-SR | Llama 3.1 | 10.46% · 2 | 0.0021 · 2 | 89.2% · 2 | 1.59e-05 · 2 |

**Limitations** · The appendix uses a different accuracy threshold from the main oscillator comparison. No estimate of seed uncertainty is provided.

<a id="panel-drsr-noise-2"></a>

## Oscillation 1 at σ = 0.002

[Runxiang Wang et al. (2025)](https://arxiv.org/abs/2506.04282v1) · arXiv · v1 · Preprint · [Appendix F, Table 2, p. 21](https://arxiv.org/pdf/2506.04282v1#page=21)

One oscillator with Gaussian training noise, σ = 0.002. Table 2 uses a 1% point-level relative tolerance on both splits.

DrSR used at most 1,000 iterations of four candidates each. Baselines had at least 2,000 iterations under their own schedules.

| Method | Configuration | OOD points within 1% ↑ | OOD NMSE ↓ | ID points within 1% ↑ | In-domain NMSE ↓ |
| --- | --- | ---: | ---: | ---: | ---: |
| DrSR | Llama 3.1 | 14.46% · 1 | 0.0011 · 1 | 95.39% · 1 | 2.03e-06 · 1 |
| LLM-SR | Llama 3.1 | 10.5% · 2 | 0.0025 · 2 | 82.08% · 2 | 2.68e-05 · 2 |

**Limitations** · The appendix uses a different accuracy threshold from the main oscillator comparison. No estimate of seed uncertainty is provided.

<a id="panel-materials"></a>

## Bulk modulus on selected perovskites

[Yifeng Guan et al. (2026)](https://arxiv.org/abs/2602.22967v1) · arXiv · v1 · Preprint · [§2.1, §4.2 and Table 1, pp. 4, 7–8 and 17](https://arxiv.org/pdf/2602.22967v1#page=17)

Ten selected out-of-distribution perovskites from 7,308 structures. RMSE measures the error in bulk modulus.

LangLaw uses PySR with 31 populations of 27, a size limit of 30, and at most 100 rounds. The LLM-SR baseline used an adapted GPT-4o prompt.

| Method | Configuration | OOD RMSE (eV Å⁻³) ↓ |
| --- | --- | ---: |
| LangLaw | Intern-S1 and PySR | 0.0851 · 1 |
| ALIGNN | Neural baseline | 0.167 · 2 |
| CGCNN | Neural baseline | 0.401 · 3 |
| LLM-SR | GPT-4o, adapted prompt | 3.93 · 4 |

**Limitations** · Selected rare materials, a small target sample and different fitting protocols limit inference. HI-SISSO used a previously reported formula. Do not extrapolate these units to other materials tasks.
