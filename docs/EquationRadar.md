# EquationRadar

**A living research blueprint, compute-normalized benchmark specification, and automated GitHub tracker for Symbolic Regression & Data-Driven Equation Discovery.**

> **Status:** Living Specification & Tracker (Updated: December 2026)  
> **Scope:** Classical/GP Engines (`Operon C++`, `PySR`, `AI-Feynman`), LLM-Guided & Hybrid Systems (`LLM-SR`, `LLM-PySR`, `LaSR`, `LangLaw`, `L2G-SR`), and Anti-Memorization Benchmarks (`SRBench`, `LLM-SRBench`).

---

## 1. Repository Mission & Naming Rationale

**EquationRadar** tracks what actually advances data-driven equation discovery—separating reproducible gains in **symbolic recovery**, **OOD extrapolation**, and **structural fidelity** from memorization artifacts or unmatched compute budgets.

### Core Research Questions
1. **RQ1 (Compute-Normalized Parity):** Under matched wall-clock budgets, evaluation counts, and constant optimizers, where do `Operon`, `PySR`, `AI-Feynman`, `LLM-SR`, and `LLM-PySR` dominate?
2. **RQ2 (Memorization vs. Induction):** How steeply do LLM-guided methods degrade under variable anonymization, algebraic rewrites (`LSR-Transform`), and synthetic discovery tasks (`LSR-Synth`)?
3. **RQ3 (Structure-Guided Search):** Do learned structural verifiers and hybrid controllers (e.g., `L2G-SR`, `LLM-PySR`) improve Tree Edit Distance (TED) and OOD generalization without inflating expression complexity?

---

## 2. Comparative Landscape & Performance Synthesis

| System | Paradigm / Backend | Strengths | Primary Bottlenecks | Memorization Risk |
| :--- | :--- | :--- | :--- | :--- |
| **Operon (C++)** | Multi-threaded GP + nonlinear least squares | Extreme throughput, strong tabular/numeric fits | Limited semantic/domain priors | Low (no text prior) |
| **PySR** | Julia `SymbolicRegression.jl` + Python API | Pareto front control, custom operators, mature ecosystem | Python–Julia bridge overhead | Low (unless prompted externally) |
| **AI-Feynman** | NN fitting + symmetry/separability recursion | Physics-motivated decomposition on clean laws | High runtime; brittle under high noise/dims | Low–Moderate |
| **LLM-SR** | Program search + LLM hypothesis/mutation loop | Context-aware candidate structures; competitive on `LLM-SRBench` | Inference cost, latency, seed variance | **High** (name/unit leakage) |
| **LLM-PySR** | LLM-guided configuration / hybrid SR search | Lower complexity & structural guidance vs. raw baselines | End-to-end runtime overhead vs. standalone PySR | **Moderate–High** |
| **L2G-SR** | Learned structural verifier (TED) + LLM search | Aligns search beyond MSE alone | Extra verifier training/inference complexity | **Moderate–High** (LLM-dependent) |
| **LaSR / LangLaw** | Concept libraries / language-guided hybrids | Reusable domain abstractions across tasks | Repo stability, empty-concept edge cases | **Moderate–High** |

### Key Benchmark Signals
- **LLM-SRBench (ICML 2025 Oral):** 239 scientific equation discovery problems (`LSR-Transform` for anti-recall reformulations, `LSR-Synth` for synthetic cross-domain discovery), where top reported symbolic accuracy remains modest (~31.5% peak in initial evaluations).
- **SRBench Lineage:** Standardized baseline for Pareto-front, noise-sweep, and runtime-budget reporting.

---

## 3. Experimental Evaluation Protocol

### 3.1 Datasets & Anonymization Tiers
1. **Canonical & Transformed Physics:** Raw and algebraically transformed equations (`LSR-Transform`).
2. **Synthetic Cross-Domain Discovery:** Chemistry, biology, physics, and materials science splits (`LSR-Synth`).
3. **Leakage-Control Tiers:**
   - **Tier A (Context-Rich):** Original variable names, physical units, and domain narrative.
   - **Tier B (Unit-Only):** Anonymous symbols (`x0, x1`) with physical units only.
   - **Tier C (Blind):** Anonymous symbols, stripped units, zero domain context.
4. **Noise & Extrapolation:** Gaussian noise sweeps ($\sigma \in \{0, 10^{-3}, 10^{-2}, 10^{-1}\}$) plus held-out OOD intervals.

### 3.2 Mandatory Metrics & Reporting Standards
- **Symbolic Accuracy (SA):** Exact/canonical algebraic equivalence rate.
- **Numeric Precision:** $\text{Acc}_{\tau}$ ($\tau \in \{0.01, 0.1\}$) and in-distribution / OOD **NMSE**.
- **Structural Distance:** Constant-abstracted, symmetry-aware Tree Edit Distance (TED).
- **Complexity & Compute Cost:** AST node count, wall-clock time, CPU/GPU hours, and LLM token spend.
- **Statistical Rigor:** Report both *best-of-$K$* and *median-of-seeds* outcomes with confidence intervals and anytime budget curves.

---

## 4. Inclusion & Maintenance Criteria

To keep the registry high-signal, every tracked repository is tagged under one of three tiers:
- **Active Core:** Maintained within the last 6 months, reproducible install, documented CLI/API, and open-source license.
- **Research Frontier:** Peer-reviewed paper or major preprint (last 18 months) with released code, flagged if API-dependent or unmaintained.
- **Archived / Reference:** Historical baselines (e.g., frozen forks or commercial references) retained strictly for benchmark lineage.

---

## 5. Repository Architecture

```text
EquationRadar/
├── .github/
│   └── workflows/
│       ├── track_repos.yml          # Weekly GitHub API & release watcher
│       ├── track_papers.yml         # arXiv / OpenReview digest collector
│       └── validate_schemas.yml     # CSV/JSONL schema & link checks
├── data/
│   ├── tools_registry.csv           # Metadata, licenses, backends, stars, status
│   ├── benchmarks_leaderboard.csv   # Versioned SA, Acc, NMSE, TED, budgets
│   └── papers_feed.jsonl            # Deduplicated literature entries + tags
├── configs/
│   ├── watched_repos.yaml           # Monitored orgs/repos & search queries
│   └── eval_budgets.yaml            # Matched time/token/seed protocols
├── scripts/
│   ├── fetch_github_stats.py        # Releases, commits, archival status
│   ├── fetch_arxiv_sr.py            # Query & classify SR / LLM-SR papers
│   └── build_digest.py              # Render Markdown tables & changelog
├── bench_harness/
│   ├── anonymize.py                 # Tier A/B/C dataset wrappers
│   ├── metrics.py                   # SymPy equivalence, TED, OOD NMSE
│   └── runners/                     # Adapters for PySR, Operon, LLM-SR, etc.
└── docs/
    ├── methodology.md
    └── failure_modes.md