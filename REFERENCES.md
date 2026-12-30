# References and source checks

42 sources through 2026-12-30 UTC. Dates follow the selected edition. Month-only dates indicate publication months. This is a curated reading list. An abstract can establish relevance but cannot supply a ranked result.

[BibTeX](references.bib) · [Source records](data/papers_feed.jsonl) · [Reading packages](docs/agents.md) · [Leaderboard](LEADERBOARD.md)

<a id="ref-recursive"></a>

### [Recursive Structure Discovery as an Inductive Bias for Symbolic Regression](https://arxiv.org/abs/2612.43955v1)

Wassim Tenachi, Rodrigo Ibata, Alejandro Miguel Illescas Giménez, Yashar Hezaveh, Laurence Perreault Levasseur, Pierre-Luc Bacon. arXiv · v1 · Preprint · 2026-12-27.

**Table or figure checked.** Tests additive, multiplicative and nested structure detection. The two-seed ablation tests a soft prior against a rigid constraint. §§3.2–3.3, Tables 1 and 5, PDF pp. 12–13 and Appendix F.

Decomposition · Inductive bias · [Reading package](docs/agents.md#read-recursive) · [Comparison](LEADERBOARD.md#panel-recursive)

<a id="ref-medal"></a>

### [MEDAL: Multi-Equation Discovery via Weak-form and Multi-task Learning](https://arxiv.org/abs/2612.42834v1)

Afrah Farea, Saiful Khan. arXiv · v1 · Preprint · 2026-12-26.

**Table or figure checked.** At 20% noise the PDF reports support F1 of 0.759 for MEDAL, averaging five collections equally. The study uses 21 PDEs and three initial conditions each. The landing abstract differs. Forward error excludes failed simulations. Keep this grouped PDE study separate from single-equation recovery. PDF §5, Tables 2–4, Appendix C and Fig. 6, pp. 9–11, 20–21 and 29.

MEDAL · PDE · Sparse discovery · [Reading package](docs/agents.md#read-medal)

<a id="ref-credo"></a>

### [CREDO-AI: A Regime-Aware Framework for Qualified Engineering Equation Discovery and Active Model Discrimination](https://arxiv.org/abs/2612.38265v1)

Parisa Tayerani, Serena L. Green, Mahmood Mousavi. arXiv · v1 · Preprint · 2026-12-23.

**Table or figure checked.** In an experiment with 362 measurements overall, leave-one-pipe-out mean absolute percentage error for CREDO-AI changed from 4.26% in raw coordinates to 1.18% in similarity coordinates. Several methods were close in the latter setting. The synthetic tasks fall within the proposed model class. Grid checks have finite coverage. Tables 2, 6 and 8 and Appendix A1, PDF pp. 8, 36, 38 and 48–49.

CREDO-AI · Validity · [Reading package](docs/agents.md#read-credo)

<a id="ref-reg-sindy"></a>

### [Convergence of regularized SINDy](https://arxiv.org/abs/2612.32454v1)

Purba Das, Martin Dattge, David J. Prömel. arXiv · v1 · Preprint · 2026-12-19.

**Abstract only.** Studies convergence of regularized sparse identification from discretely observed dynamics. Abstract and submission history.

SINDy · Theory

<a id="ref-syxplain"></a>

### [Syxplain: A language-model agent system for interpretable equation discovery with symbolic regression](https://arxiv.org/abs/2612.31030v1)

Patrik P. Süli, Gergő Szabó, György Eigner, Nándor Fodor, Roland Hollós. arXiv · v1 · Preprint · 2026-12-18.

**Method notes.** Single demonstrations with hosted backbones and simplified local trials have different scopes. The authors’ SoftwareX submission is separate from a published article. Use cases on p. 12 and supplementary examples S7–S8.

Syxplain · Agents · [Reading package](docs/agents.md#read-syxplain)

<a id="ref-semantic"></a>

### [Beyond Blind Operators: Large Language Models as Semantic Guides in Evolutionary-Based Symbolic Regression](https://arxiv.org/abs/2612.26359v1)

Jiří Kubalík, Erik Derner, Naďa Fučelová, Robert Babuška. arXiv · v1 · Preprint · 2026-12-16.

**Abstract only.** Studies the use of semantic information to guide variation operators during evolutionary search. Abstract and submission history.

Evolution · LLM

<a id="ref-bayes-agent"></a>

### [Bayesian Agentic Equation Discovery for Marginalizing over Uncertain Subgrid Physics](https://arxiv.org/abs/2612.25370v1)

Chinmay Ambasht, Digvijay Wadekar, Shivam Pandey. arXiv · v1 · Workshop acceptance reported · 2026-12-15.

**Abstract only.** Studies equation discovery across simulators with different assumptions. The authors report ML4PS workshop acceptance. Abstract and submission history.

Uncertainty · Simulation

<a id="ref-motsr"></a>

### [MOT-SR: Multi-Objective Tool-Augmented Scientific Equation Discovery with Large Language Models](https://arxiv.org/abs/2607.29561v2)

Boxiao Wang, Runxiang Wang, Kai Li, Chongming Li, Zhiwei Chen, Yifan Zhang, Jian Cheng. arXiv · v2 · Acceptance reported · 2026-12-10.

**Abstract only.** Augments equation search with tools and multiple objectives. The authors report KDD 2027 oral acceptance. Abstract and submission history.

MOT-SR · Multi-objective

<a id="ref-support"></a>

### [Library Design and Support Recovery in Sparse Symbolic Regression](https://arxiv.org/abs/2612.11976v2)

Maria Alexandr Avlukova, Natali Becerra, Rainne Eliot Busque, Mikhail Delos Trinos, Sebastian Alexander Prestia, Jimmie Adriazola. arXiv · v2 · Preprint · 2026-12-09.

**Table or figure checked.** The designated support was recovered in a rank-deficient library. This does not establish uniqueness. The radical examples supply the outer form. The record lists Adriazola as an author and the PDF names him as advisor. §§4.5–4.7, Tables 4–5, PDF pp. 5, 8, 11–13 and 15–20.

Sparse discovery · Libraries · [Reading package](docs/agents.md#read-support)

<a id="ref-hybridsr"></a>

### [HybridSR: Efficiently Guiding Search-based Symbolic Regression](https://arxiv.org/abs/2612.12051v1)

Henrik Voigt, Maurice Wenig, Michael Habeck, Joachim Giesen. arXiv · v1 · Preprint · 2026-12-07.

**Table or figure checked.** Search portfolios and an LLM controller under a common CPU cap. The solve criterion requires two numerical tests after refitting. §§4–5, Table 1 and supplement H.2 Table 24, PDF pp. 5–6 and 58.

HybridSR · PySR · Operon · OOD · Noise · [Reading package](docs/agents.md#read-hybridsr) · [First of 4 comparisons](LEADERBOARD.md#panel-hybrid-sr)

<a id="ref-design"></a>

### [Learning to Design SR Solvers: Harness Optimization for Symbolic Regression](https://arxiv.org/abs/2610.16966v3)

Qian Li, Yuxiao Hu, Qihao Duan, Jinyue Yan, Yuntian Chen. arXiv · v3 · Preprint · 2026-12-03.

**Abstract only.** Studies optimization of the procedure surrounding a solver and its effect on equation discovery. Abstract and submission history.

Harness design · LLM

<a id="ref-symmatika"></a>

### [SymMatika: High-Impact Substructure-Reuse for Symbolic Discovery](https://arxiv.org/abs/2507.03110v3)

Michael Scherk, Boyuan Chen. arXiv · v3 · Preprint · 2026-11-29.

**Abstract only.** Investigates reuse of informative substructures across symbolic discovery tasks. Abstract and submission history.

SymMatika · Substructures

<a id="ref-ddep"></a>

### [Data-derived extrapolation priors for post-hoc Pareto reranking in symbolic regression](https://arxiv.org/abs/2611.38355v1)

Thiémokho Fall, Yaé U. Gaba. arXiv · v1 · Preprint · 2026-11-27.

**Table or figure checked.** DDEP reranks a saved PySR front. The synthetic gain did not carry to the external SRBench subset. Both selectors reached 60% above OOD R² of 0.5. On 20 external targets, the mean R² differences gave seven wins, three ties and ten losses. §§4.1–4.5 and 5.10, Tables 3 and 18, PDF pp. 3–6, 8–9 and 13.

DDEP · OOD · PySR · [Reading package](docs/agents.md#read-ddep)

<a id="ref-evomath"></a>

### [Evolutional Math: symbolic regression for exact closed forms, with graded verification and reproducible discovery records](https://arxiv.org/abs/2606.28381v2)

Artem Andrianov. arXiv · v2 · Preprint · 2026-11-26.

**Table or figure checked.** Version 2 replaces illustrative results with 216 measured tasks. Records separate exact, equivalent and high-fit solutions. §5.1 and §6, Table 4 and notes a–d.

EvoMath · PySR · Operon · Verification · [Reading package](docs/agents.md#read-evomath) · [Comparison](LEADERBOARD.md#panel-evo)

<a id="ref-dass"></a>

### [DASS: A Solver-Adaptable Dynamic Auxiliary Search Strategy for Symbolic Regression](https://arxiv.org/abs/2610.16812v2)

Yuxiao Hu, Qian Li, Ding Wang, Yekun Zheng, Jinyue Yan, Yuntian Chen. arXiv · v2 · Conference programme · 2026-11-02.

**Abstract only.** A solver-adaptable auxiliary search. The NeurIPS 2026 programme lists this work. No archived proceedings version was verified. Versioned abstract and NeurIPS 2026 poster 149310.

DASS · Search · [Venue record](https://neurips.cc/virtual/2026/poster/149310)

<a id="ref-verifier"></a>

### [The Verifier Is Part of the Simulator: Evidence-View Gaming in Agentic Equation Discovery](https://arxiv.org/abs/2611.01334v1)

Orestis Oikonomou, Bogdan Raonic. arXiv · v1 · Non-archival workshop · 2026-10-31.

**Method notes.** Incomplete verification views can reward an incorrect equation. False-acceptance counts are clustered over trajectories. The workshop specifies non-archival presentation. Tables 1–3 and 21, and workshop publication policy.

Verification · Simulation · [Venue record](https://www.sim2science.com/cfp.html) · [Reading package](docs/agents.md#read-verifier)

<a id="ref-uncertainty"></a>

### [Know When the Equation Is Wrong: Structural Uncertainty for LLM-Guided Symbolic Regression under Extrapolation](https://arxiv.org/abs/2610.42024v1)

Mostafa Cham, Bayu Adhi Tama, Jianwu Wang. arXiv · v1 · Preprint · 2026-10-30.

**Abstract only.** Studies uncertainty over competing symbolic structures under extrapolation. Abstract and submission history.

Uncertainty · OOD

<a id="ref-srharness"></a>

### [SRHarness: A Harness for Agentic Symbolic Regression](https://arxiv.org/abs/2609.35501v2)

Zihan Yu, Shixuan Zhou, Hao Huang, Jingtao Ding, Yong Li. arXiv · v2 · Preprint · 2026-10-24.

**Method notes.** The single-run result and the three-run ablation average represent different summaries. Counts for the released task sets need reconciliation. Tables 1–4 and Appendix B.7.

SRHarness · LLM · [Reading package](docs/agents.md#read-srharness)

<a id="ref-l2gsr"></a>

### [L2G-SR: Learning to Guide LLM-based Symbolic Regression](https://arxiv.org/abs/2610.20685v1)

Letian Huang, Xiangyu Wang, Haowei Lin, Di He. arXiv · v1 · Preprint · 2026-10-14.

**Table or figure checked.** A structural verifier guides formula generation. The within-paper Physics ablation isolates the scoring channel at a fixed slot budget. §§4.1–4.4, Eq. 11 and Table 4, PDF pp. 7–9.

L2G-SR · TED · Verifier · [Reading package](docs/agents.md#read-l2gsr) · [Comparison](LEADERBOARD.md#panel-verifier)

<a id="ref-morphingnet"></a>

### [MorphingNet: Symbolic Regression Where the Network Is the Formula](https://arxiv.org/abs/2610.19942v1)

Jincheng Gao, Jiahe Yi, Shuo Sun. arXiv · v1 · Preprint · 2026-10-14.

**Abstract only.** Uses units that change their functional form during training. Relevant to compact networks that yield explicit equations. Abstract and submission history.

Neural SR · MorphingNet

<a id="ref-risr"></a>

### [RISR: Residual-Informed Scientific Equation Discovery with Large Language Models](https://arxiv.org/abs/2610.11387v1)

Haobo Li, Wenshuo Zhang, Wenxiao Zhao, Eunseo Jung, Rui Sheng, Yushi Sun, Peiqin Zhuang, Hao Chen, Fenghua Ling. arXiv · v1 · Preprint · 2026-10-08.

**Abstract only.** Uses patterns in the remaining prediction error to guide the next formula proposal. Abstract and submission history.

RISR · Residuals

<a id="ref-smile"></a>

### [SMILE: Bridging Continuous Optimization and Discrete Symbolic Recovery](https://arxiv.org/abs/2609.04639v3)

Mansooreh Montazerin, Antonio Ortega, Ajitesh Srivastava. arXiv · v3 · Conference programme · 2026-10-01.

**Abstract only.** Continuous optimization and discrete formula recovery. The NeurIPS 2026 programme lists the paper. No archived proceedings version was verified. Versioned abstract and NeurIPS 2026 poster 152682.

SMILE · Neural SR · [Venue record](https://neurips.cc/virtual/2026/poster/152682)

<a id="ref-errless"></a>

### [Bayesian Symbolic Regression with Entropic Reinforcement Learning](https://proceedings.mlr.press/v337/boussif26a.html)

Oussama Boussif, Mohammed Mahfoud, Younesse Kaddar, Moksh Jain, Sida Li, Damiano Fornasiere, Xiaoyin Chen, Yoshua Bengio, Esmeralda S. Whitammer. UAI 2026 · Proceedings · Peer reviewed · 2026-08.

**Abstract only.** Samples expression structures to characterize uncertainty across competing explanations. PMLR abstract and proceedings metadata.

ERRLESS · Uncertainty

<a id="ref-vasst"></a>

### [VaSST: Variational Inference for Symbolic Regression using Soft Symbolic Trees](https://proceedings.mlr.press/v337/roy26a.html)

Somjit Roy, Pritam Dey, Bani Mallick. UAI 2026 · Proceedings · Peer reviewed · 2026-08.

**Abstract only.** Uses a continuous relaxation of trees to estimate uncertainty over symbolic expressions. PMLR abstract and proceedings metadata.

VaSST · Uncertainty

<a id="ref-xie"></a>

### [Language models guide symbolic equation discovery by controlling search](https://arxiv.org/abs/2607.04156v1)

Zikai Xie, Wenmei Li, Man Luo, Jun Jiang, Linjiang Chen. arXiv · v1 · Preprint · 2026-07-05.

**Recounted.** Controller, proposer and selector roles have distinct budgets. The printed means and the per-problem reconstruction are preserved separately. Eq. 3, Extended Data Table 1 and Supplementary Note 4, PDF pp. 8, 13–14, 27–113.

LLM-PySR · PySR · DrSR · LLM-SR · Control · [Reading package](docs/agents.md#read-xie) · [First of 3 comparisons](LEADERBOARD.md#panel-xie-ai-feynman)

<a id="ref-de"></a>

### [Deliberate Evolution: Agentic Reasoning for Sample-Efficient Symbolic Regression with LLMs](https://proceedings.mlr.press/v306/pang26f.html)

Xinyu Pang, Zhanke Zhou, Xuan Li, Fangrui Lv, Shanshan Wei, Sen Cui, Bo Han, Changshui Zhang. ICML 2026 · Proceedings · Peer reviewed · 2026-07.

**Abstract only.** Separates candidate generation from control to study search efficiency. PMLR abstract and proceedings metadata.

Deliberate Evolution · LLM

<a id="ref-eic"></a>

### [Beyond Accuracy and Complexity: The Effective Information Criterion for Structurally Stable Symbolic Regression](https://proceedings.mlr.press/v306/yu26az.html)

Zihan Yu, Guanren Wang, Jingtao Ding, Huandong Wang, Yong Li. ICML 2026 · Proceedings · Peer reviewed · 2026-07.

**Abstract only.** Investigates structural stability alongside accuracy and formula complexity. PMLR abstract and proceedings metadata.

EIC · Stability

<a id="ref-eqlz"></a>

### [Stabilizing Equation Learning via Zero-Point Constraints](https://proceedings.mlr.press/v306/liu26n.html)

Sannyuya Liu, Ao Chen, Lin Liu, Ruxia Liang, Xiaoxuan Shen, Jianwen Sun. ICML 2026 · Proceedings · Peer reviewed · 2026-07.

**Abstract only.** Targets residual gradients that can prevent sparsity in differentiable equation learners. PMLR abstract and proceedings metadata.

EQL-Z · Neural SR

<a id="ref-gcnsr"></a>

### [Neural–Evolutionary Symbolic Regression with Global Constraints: Constraint-Aware Decoding and Reward Shaping](https://proceedings.mlr.press/v306/wu26bj.html)

Xiangdong Wu, Wenjun Wu, Ziyu Wei, Bingrun Chen, Zhenbo Song, Rongye Shi. ICML 2026 · Proceedings · Peer reviewed · 2026-07.

**Abstract only.** Connects tree-aligned decoding to evolutionary refinement and global constraints. PMLR abstract and proceedings metadata.

GCN-SR · Graph search

<a id="ref-simplification"></a>

### [Breaking the Simplification Bottleneck in Amortized Neural Symbolic Regression](https://proceedings.mlr.press/v306/saegert26a.html)

Paul Saegert, Ullrich Koethe. ICML 2026 · Proceedings · Peer reviewed · 2026-07.

**Abstract only.** Examines simplification costs when constructing training data for neural equation discovery. PMLR abstract and proceedings metadata.

Amortized SR · Simplification

<a id="ref-langlaw"></a>

### [Discovery of Interpretable Physical Laws in Materials via Language-Model-Guided Symbolic Regression](https://arxiv.org/abs/2602.22967v1)

Yifeng Guan, Chuyi Liu, Dongzhan Zhou, Lei Bai, Wan-jian Yin, Jingyuan Li, Mao Su. arXiv · v1 · Preprint · 2026-02-26.

**Table or figure checked.** Language-guided feature restriction for materials. Table 1 has outcome-specific error units. The axes and caption of Fig. 4 give conflicting error labels. §4 and Table 1, PDF pp. 7–8 and 17.

LangLaw · PySR · Materials · [Reading package](docs/agents.md#read-langlaw) · [Comparison](LEADERBOARD.md#panel-materials)

<a id="ref-llmsrbench"></a>

### [LLM-SRBench: A New Benchmark for Scientific Equation Discovery with Large Language Models](https://proceedings.mlr.press/v267/shojaee25a.html)

Parshin Shojaee, Ngoc-Hieu Nguyen, Kazem Meidani, Amir Barati Farimani, Khoa D Doan, Chandan K Reddy. ICML 2025 · Proceedings · Peer reviewed · 2025-07.

**Table or figure checked.** The 111 transformed problems use a structural judge and an all-test-points criterion. Published counts for synthetic physics require care. §2.3, Table 1, Appendix B, Table 3, PDF pp. 5–6, 15 and 23.

LLM-SRBench · LaSR · LLM-SR · PySR · [Reading package](docs/agents.md#read-llmsrbench) · [Comparison](LEADERBOARD.md#panel-transform)

<a id="ref-srbench25"></a>

### [Call for Action: towards the next generation of symbolic regression benchmark](https://doi.org/10.1145/3712255.3734309)

Guilherme S. Imai Aldeia, Hengzhe Zhang, Geoffrey Bomarito, Miles Cranmer, Alcides Fonseca, Bogdan Burlacu, William G. La Cava, Fabrício Olivetti de França. GECCO Companion 2025 · Proceedings · Peer reviewed · 2025-07.

**Table or figure checked.** Prediction profiles on 12 black-box datasets are distinct from the companion scientific tasks. The aggregate uses the best of 30 runs. §3 and Figs. 2–3, proceedings p. 2534.

SRBench · Operon · PySR · Prediction · [Reading package](docs/agents.md#read-srbench25) · [Comparison](LEADERBOARD.md#panel-sr25)

<a id="ref-drsr"></a>

### [DrSR: LLM based Scientific Equation Discovery with Dual Reasoning from Data and Experience](https://arxiv.org/abs/2506.04282v1)

Runxiang Wang, Boxiao Wang, Kai Li, Yifan Zhang, Jian Cheng. arXiv · v1 · Preprint · 2025-06-04.

**Table or figure checked.** Dual reasoning over data and previous proposals. Two oscillators use a stricter point-level threshold than the other columns. §4 and Tables 1–2, PDF pp. 7 and 21.

DrSR · LLM-SR · LaSR · PySR · [Reading package](docs/agents.md#read-drsr) · [First of 8 comparisons](LEADERBOARD.md#panel-drsr-1)

<a id="ref-llmsr"></a>

### [LLM-SR: Scientific Equation Discovery via Programming with Large Language Models](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf)

Parshin Shojaee, Kazem Meidani, Shashank Gupta, Amir Barati Farimani, Chandan K Reddy. ICLR 2025 · Proceedings · Peer reviewed · 2025-04.

**Table or figure checked.** Program search with language models on four examples. Three constructed systems and one measured stress–strain dataset are distinct cases. Table 1 and Appendices A–B, PDF pp. 7 and 14–16.

LLM-SR · PySR · OOD · [Reading package](docs/agents.md#read-llmsr) · [First of 4 comparisons](LEADERBOARD.md#panel-llmsr-1)

<a id="ref-lasr"></a>

### [Symbolic Regression with a Learned Concept Library](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf)

Arya Grayeli, Atharva Sehgal, Omar Costilla-Reyes, Miles Cranmer, Swarat Chaudhuri. NeurIPS 2024 · Proceedings · Peer reviewed · 2024-12.

**Table or figure checked.** A learned concept library guides a fraction of proposals. Tables 1–2 give 72 exact solutions on 100 equations, whereas the introduction gives 66. The table comparison excludes scores imported from other protocols. Introduction, §4.1 and Tables 1–2 and 5, PDF pp. 2, 6 and 20.

LaSR · PySR · Concepts · [Reading package](docs/agents.md#read-lasr) · [Comparison](LEADERBOARD.md#panel-concepts)

<a id="ref-pysr"></a>

### [Interpretable Machine Learning for Science with PySR and SymbolicRegression.jl](https://arxiv.org/abs/2305.01582v3)

Miles Cranmer. arXiv · v3 · Preprint · 2023-05-05.

**Method notes.** The Python interface and the Julia search engine belong to one stack. Search settings and model selection both affect results. Algorithms 1–2 and EmpiricalBench protocol.

PySR · SymbolicRegression.jl · GP · [Reading package](docs/agents.md#read-pysr)

<a id="ref-srbench21"></a>

### [Contemporary Symbolic Regression Methods and their Relative Performance](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html)

William La Cava, Patryk Orzechowski, Bogdan Burlacu, Fabrício Olivetti de França, Marco Virgolin, Ying Jin, Michael Kommenda, Jason H. Moore. NeurIPS Datasets and Benchmarks 2021 · Proceedings · Peer reviewed · 2021-12.

**Recounted.** At noise of 1% and above the paper reports several methods ahead of AI Feynman on recovery. The official archive permits a separate paired recount and has different observable denominators. Proceedings pp. 5 and 8–10, Tables 1–2, Fig. 3, Definition 4.1 and §5, appendix Fig. 8 and the ground-truth release.

SRBench · AI Feynman 2.0 · Operon · Noise · [Reading package](docs/agents.md#read-srbench21) · [First of 16 comparisons](LEADERBOARD.md#panel-feynman-000)

<a id="ref-af2"></a>

### [AI Feynman 2.0: Pareto-optimal symbolic regression exploiting graph modularity](https://proceedings.neurips.cc/paper/2020/hash/33a854e247155d590883b93bca53848a-Abstract.html)

Silviu-Marian Udrescu, Andrew Tan, Jiahai Feng, Orisvaldo Neto, Tailin Wu, Max Tegmark. NeurIPS 2020 · Proceedings · Peer reviewed · 2020-12.

**Method notes.** Graph modularity and a complexity–accuracy frontier guide decomposition. Its original noise experiment differs from SRBench. Main paper §3, Table 3, pp. 7–8, with a separate supplement.

AI Feynman 2.0 · Decomposition · [Reading package](docs/agents.md#read-af2)

<a id="ref-operon"></a>

### [Operon C++: An Efficient Genetic Programming Framework for Symbolic Regression](https://doi.org/10.1145/3377929.3398099)

Bogdan Burlacu, Gabriel Kronberger, Michael Kommenda. GECCO Companion 2020 · Proceedings · Peer reviewed · 2020-07.

**Method notes.** Genetic programming with local constant optimization. The method paper establishes the implementation lineage. Methods and performance experiments, pp. 1562–1570.

Operon · C++ · GP · [Reading package](docs/agents.md#read-operon)

<a id="ref-af1"></a>

### [AI Feynman: A physics-inspired method for symbolic regression](https://doi.org/10.1126/sciadv.aay2631)

Silviu-Marian Udrescu, Max Tegmark. Science Advances · Journal · Peer reviewed · 2020-04-15.

**Method notes.** Original physics-inspired recursion. The second edition introduces a different search procedure. Results and Feynman datasets.

AI Feynman · Decomposition · [Reading package](docs/agents.md#read-af1)

<a id="ref-sindy"></a>

### [Discovering governing equations from data by sparse identification of nonlinear dynamical systems](https://doi.org/10.1073/pnas.1517384113)

Steven L. Brunton, Joshua L. Proctor, J. Nathan Kutz. PNAS · Journal · Peer reviewed · 2016-04.

**Method notes.** Sparse identification estimates dynamical equations from a candidate library. This task has distinct inputs and validation criteria. Abstract and method.

SINDy · Sparse discovery
