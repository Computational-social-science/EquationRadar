# Local reading agents

23 registered editions. The portable [manifest](../data/paper_agents.jsonl) contains identifiers, edition notes, source SHA-256 values and the recorded review state. Each package lives in the separately configured local library. No source PDFs, equipment-specific paths or converted papers are distributed here.

Run the following commands from the project root. Listing works after a clean clone. Live verification and passage lookup need a trusted local library in `AGENT_ROOT` with the listed editions, their review evidence and `agent_store.py`.

~~~sh
python scripts/paper_agents.py --list
python scripts/paper_agents.py --verify-all
python scripts/paper_agents.py af2
python scripts/paper_agents.py xie --find "III.19.51"
~~~

Open the returned SKILL.md and index first. A literal match locates a passage. Compare it with the original page before using a number or equation. Images, tables and OCR differences can defeat literal search. Review labels apply to a reading package. They do not certify a solver, a claim or a replication. Use the cited edition when the package and publication differ.

[All references](../REFERENCES.md)

<a id="read-recursive"></a>

### recursive · Wassim Tenachi et al. (2026)

[Recursive Structure Discovery as an Inductive Bias for Symbolic Regression](https://arxiv.org/abs/2612.43955v1)

`tenachi-2026-recursive-paper` · arXiv:2612.43955v1 · reviewed with limitations

Look up §§3.2–3.3, Tables 1 and 5, PDF pp. 12–13 and Appendix F.

- SHA-256 `be3c310a64e62e6ab6c6b5c51d1f9a4b0d3fb4efedd9d0f975f1125c7c7c128d`

<a id="read-medal"></a>

### medal · Afrah Farea et al. (2026)

[MEDAL: Multi-Equation Discovery via Weak-form and Multi-task Learning](https://arxiv.org/abs/2612.42834v1)

`farea-2026-medal-paper` · arXiv:2612.42834v1 · reviewed with limitations

Look up PDF §5, Tables 2–4, Appendix C and Fig. 6, pp. 9–11, 20–21 and 29.

- SHA-256 `3ab8dcf656e28ea34709c4c215b57aec3e9bd62b08c96b62be871a77b464bccb`

<a id="read-credo"></a>

### credo · Parisa Tayerani et al. (2026)

[CREDO-AI: A Regime-Aware Framework for Qualified Engineering Equation Discovery and Active Model Discrimination](https://arxiv.org/abs/2612.38265v1)

`tayerani-2026-credo-paper` · arXiv:2612.38265v1 · reviewed with limitations

Look up Tables 2, 6 and 8 and Appendix A1, PDF pp. 8, 36, 38 and 48–49.

- SHA-256 `1f2bf13d5b75a3b386adc721e506d2a6458116fe50eb9303461f76d5b8effc95`

<a id="read-syxplain"></a>

### syxplain · Patrik P. Süli et al. (2026)

[Syxplain: A language-model agent system for interpretable equation discovery with symbolic regression](https://arxiv.org/abs/2612.31030v1)

`suli-2026-syxplain-paper` · arXiv:2612.31030v1 · reviewed with limitations

Look up Use cases on p. 12 and supplementary examples S7–S8.

- SHA-256 `860de0d73c7dde192bcab221e682e65d6a2ae3e150d2d7d232e67b14e1654b3f`

<a id="read-support"></a>

### support · Maria Alexandr Avlukova et al. (2026)

[Library Design and Support Recovery in Sparse Symbolic Regression](https://arxiv.org/abs/2612.11976v2)

`avlukova-2026-support-paper` · arXiv:2612.11976v2 · reviewed with limitations

Look up §§4.5–4.7, Tables 4–5, PDF pp. 5, 8, 11–13 and 15–20.

- SHA-256 `ed74ce24821e510fcdee3fec9bcdf2073ffdaed63e243573eea13157650f5e3a`

<a id="read-hybridsr"></a>

### hybridsr · Henrik Voigt et al. (2026)

[HybridSR: Efficiently Guiding Search-based Symbolic Regression](https://arxiv.org/abs/2612.12051v1)

`voigt-2026-hybridsr-paper` · arXiv:2612.12051v1 · reviewed with limitations

Look up §§4–5, Table 1 and supplement H.2 Table 24, PDF pp. 5–6 and 58.

- SHA-256 `e8e77fa6217e59bd0833bc8658d60599f2a78b25408f53a013483bb518c1de54`

<a id="read-ddep"></a>

### ddep · Thiémokho Fall et al. (2026)

[Data-derived extrapolation priors for post-hoc Pareto reranking in symbolic regression](https://arxiv.org/abs/2611.38355v1)

`fall-2026-ddep-paper` · arXiv:2611.38355v1 · reviewed with limitations

Look up §§4.1–4.5 and 5.10, Tables 3 and 18, PDF pp. 3–6, 8–9 and 13.

- SHA-256 `a5787993d07306f0b8921295b3b114c4dbcee5b92f5a7f7e8684d9062a19c445`

<a id="read-evomath"></a>

### evomath · Artem Andrianov (2026)

[Evolutional Math: symbolic regression for exact closed forms, with graded verification and reproducible discovery records](https://arxiv.org/abs/2606.28381v2)

`andrianov-2026-evomath-paper` · arXiv:2606.28381v2 · reviewed with limitations

Look up §5.1 and §6, Table 4 and notes a–d.

- SHA-256 `bf9134666aa078d14781fd8d3f03ef7a03c302720fde3f777fcd13355464d1d5`

<a id="read-verifier"></a>

### verifier · Orestis Oikonomou et al. (2026)

[The Verifier Is Part of the Simulator: Evidence-View Gaming in Agentic Equation Discovery](https://arxiv.org/abs/2611.01334v1)

`oikonomou-2026-verifier-paper` · arXiv:2611.01334v1 · reviewed with limitations

Look up Tables 1–3 and 21, and workshop publication policy.

- SHA-256 `20cbae3f0fbef44b67d195194bdad201e41bb54db179ae8578834f2b58d6b30e`

<a id="read-srharness"></a>

### srharness · Zihan Yu et al. (2026)

[SRHarness: A Harness for Agentic Symbolic Regression](https://arxiv.org/abs/2609.35501v2)

`yu-2026-srharness-paper` · arXiv:2609.35501v2 · reviewed with limitations

Look up Tables 1–4 and Appendix B.7.

- SHA-256 `174b914d7877cef865432390b722a223882afc93ea43337372cb8e9c213016c0`

<a id="read-l2gsr"></a>

### l2gsr · Letian Huang et al. (2026)

[L2G-SR: Learning to Guide LLM-based Symbolic Regression](https://arxiv.org/abs/2610.20685v1)

`huang-2026-l2g-sr-paper` · arXiv:2610.20685v1 · reviewed with limitations

Look up §§4.1–4.4, Eq. 11 and Table 4, PDF pp. 7–9.

- SHA-256 `83292f50df39a49eb007dd7bf61b1bbfdd2e993d991f5cfa616b6bdf2f54f9d5`

<a id="read-xie"></a>

### xie · Zikai Xie et al. (2026)

[Language models guide symbolic equation discovery by controlling search](https://arxiv.org/abs/2607.04156v1)

`xie-2026-llm-pysr-paper` · arXiv:2607.04156v1 · reviewed with limitations

Look up Eq. 3, Extended Data Table 1 and Supplementary Note 4, PDF pp. 8, 13–14, 27–113.

- SHA-256 `a995b9bf7868478bd13041c5adc05df40153b539e4b850f2e84cf2747789751f`

<a id="read-langlaw"></a>

### langlaw · Yifeng Guan et al. (2026)

[Discovery of Interpretable Physical Laws in Materials via Language-Model-Guided Symbolic Regression](https://arxiv.org/abs/2602.22967v1)

`guan-2026-langlaw-paper` · arXiv:2602.22967v1 · reviewed with limitations

Look up §4 and Table 1, PDF pp. 7–8 and 17.

- SHA-256 `0c6b705e8d3dfebf3c988a749afdf25d7994860e40941a3ca01f44bd82e273bc`

<a id="read-llmsrbench"></a>

### llmsrbench · Parshin Shojaee et al. (2025)

[LLM-SRBench: A New Benchmark for Scientific Equation Discovery with Large Language Models](https://proceedings.mlr.press/v267/shojaee25a.html)

`llm-srbench-2025-paper` · ICML 2025 author-hosted camera-ready edition · reviewed with limitations

Look up §2.3, Table 1, Appendix B, Table 3, PDF pp. 5–6, 15 and 23.

- SHA-256 `8032f7e8949dda71bfa584c9f9a6bf3fa033a6748a2e2d57d0060c7099fe62e3`

<a id="read-srbench25"></a>

### srbench25 · Guilherme S. Imai Aldeia et al. (2025)

[Call for Action: towards the next generation of symbolic regression benchmark](https://doi.org/10.1145/3712255.3734309)

`aldeia-2025-srbench-paper` · GECCO Companion 2025 author-hosted proceedings · reviewed

Look up §3 and Figs. 2–3, proceedings p. 2534.

- SHA-256 `bf2cc81fa41b8d22900c0cf11cc2e8e03cf06f608c84be0950e3304315f0e46d`

<a id="read-drsr"></a>

### drsr · Runxiang Wang et al. (2025)

[DrSR: LLM based Scientific Equation Discovery with Dual Reasoning from Data and Experience](https://arxiv.org/abs/2506.04282v1)

`wang-2025-drsr-paper` · arXiv:2506.04282v1 · reviewed with limitations

Look up §4 and Tables 1–2, PDF pp. 7 and 21.

- SHA-256 `e5973d84abc42e23574351c7067f1f282513981d44b4f076adc9d3489fdc9794`

<a id="read-llmsr"></a>

### llmsr · Parshin Shojaee et al. (2025)

[LLM-SR: Scientific Equation Discovery via Programming with Large Language Models](https://proceedings.iclr.cc/paper_files/paper/2025/file/28df8e730c054c5331855fd4d5403ba9-Paper-Conference.pdf)

`llm-sr-2025-paper` · ICLR 2025 Proceedings · reviewed with limitations

Look up Table 1 and Appendices A–B, PDF pp. 7 and 14–16.

- SHA-256 `8ab1800d1d029ed840c109667de7f60d9c87e57bb0adf8280c7fc7ac6f1a53da`

<a id="read-lasr"></a>

### lasr · Arya Grayeli et al. (2024)

[Symbolic Regression with a Learned Concept Library](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf)

`grayeli-2024-lasr-paper` · NeurIPS 2024 Proceedings · reviewed with limitations

Look up Introduction, §4.1 and Tables 1–2 and 5, PDF pp. 2, 6 and 20.

- SHA-256 `fcbcc6867c8cafde560b74609fca4937af9d2e67777e968af9c7a887a81cbb55`

<a id="read-pysr"></a>

### pysr · Miles Cranmer (2023)

[Interpretable Machine Learning for Science with PySR and SymbolicRegression.jl](https://arxiv.org/abs/2305.01582v3)

`cranmer-2023-pysr-paper` · arXiv:2305.01582v3 · reviewed with limitations

Look up Algorithms 1–2 and EmpiricalBench protocol.

- SHA-256 `231a9e250e879938a5119d1269764b34101de743181351fe77f4507a62b835b9`

<a id="read-srbench21"></a>

### srbench21 · William La Cava et al. (2021)

[Contemporary Symbolic Regression Methods and their Relative Performance](https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/c0c7c76d30bd3dcaefc96f40275bdc0a-Abstract-round1.html)

`lacava-2021-neurips-srbench-paper` · NeurIPS 2021 proceedings and official appendix, in order · reviewed with limitations

Look up Proceedings pp. 5 and 8–10, Tables 1–2, Fig. 3, Definition 4.1 and §5, appendix Fig. 8 and the ground-truth release.

- SHA-256 `41fb8f22c1b553224d4aeddaaf68d2208f53199653d453826e40ed4990a9acdb`
- SHA-256 `d0983cc0a3af22014e44e98497cd68c8e1c1fd379b4db70bf394851d290df071`

<a id="read-af2"></a>

### af2 · Silviu-Marian Udrescu et al. (2020)

[AI Feynman 2.0: Pareto-optimal symbolic regression exploiting graph modularity](https://proceedings.neurips.cc/paper/2020/hash/33a854e247155d590883b93bca53848a-Abstract.html)

`udrescu-2020-ai-feynman-2-paper` · NeurIPS 2020 main paper and separate supplement, in order · reviewed with limitations

Look up Main paper §3, Table 3, pp. 7–8, with a separate supplement.

- SHA-256 `35f14114095fc5eb94372c73b648c0ad0f87ec86400bd4d763f1977df185faf2`
- SHA-256 `2126abb774bae9ac70a139f1aa62ed94c90373741b22331081a84f7aaeada1b3`

<a id="read-operon"></a>

### operon · Bogdan Burlacu et al. (2020)

[Operon C++: An Efficient Genetic Programming Framework for Symbolic Regression](https://doi.org/10.1145/3377929.3398099)

`burlacu-operon-paper` · GECCO Companion 2020 Proceedings · reviewed with limitations

Look up Methods and performance experiments, pp. 1562–1570.

- SHA-256 `5ec740bd3b46a69feec2acdf5188409221207aa22fbefd99a3da476c274c56fa`

<a id="read-af1"></a>

### af1 · Silviu-Marian Udrescu et al. (2020)

[AI Feynman: A physics-inspired method for symbolic regression](https://doi.org/10.1126/sciadv.aay2631)

`udrescu-2020-ai-feynman-paper` · Science Advances 2020 article · reviewed with limitations

Look up Results and Feynman datasets.

- SHA-256 `e8019f1f8078d7eb3e72d158a9d6be8d32c1a7050e400ad8437f08b8845d033b`
