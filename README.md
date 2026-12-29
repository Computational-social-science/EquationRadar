# EquationRadar

Which symbolic regression methods recover the equation, and which predict well outside the observed range?

EquationRadar compares symbolic regression and scientific equation discovery. Results are grouped by task, measurement and search budget. An equation recovered by symbolic simplification, a prediction within a tolerance and a formula judged plausible by a model answer different questions.

[Source specification](docs/EquationRadar.md) · [Research plan](PLAN.md) · [Evidence policy](docs/methodology.md)

## Initial evidence

- On 100 perturbed Feynman problems the LaSR study reports 72 exact matches for LaSR and 59 for PySR. Both used 40 search iterations. The LLM calls add work. The AI Feynman value in that table comes from earlier work. [Grayeli et al., NeurIPS 2024, Table 1 and §4.1](https://proceedings.neurips.cc/paper_files/paper/2024/file/4ec3ddc465c6d650c9c419fb91f1c00a-Paper-Conference.pdf#page=6)
- A 216-law preprint reports 194 fits with test R² ≥ 0.999 for PySR and 193 for Operon. Its stricter exact counts are 125 and 60. The comparison uses one seed and a 300-second cap per law. [EvoMath v2, Table 4](https://arxiv.org/html/2606.28381v2#S6.T4)
- A later study resampled the problems, refitted constants and used a joint in-domain and out-of-domain error criterion. Its estimates belong to a separate comparison. [HybridSR v1, pp. 5–6](https://arxiv.org/pdf/2612.12051v1#page=5)

This repository is independent of downstream corpus studies. The backup contains public links, original analysis, aggregate scores and code. Raw corpora, papers, model weights, credentials and private project paths stay outside it.
