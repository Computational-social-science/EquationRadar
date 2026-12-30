# Evidence for the two-board design review

[Scope and checks](../.plans/equationradar-dual-track-review-plan.md) · [Reviewed plan](../../PLAN.md) · [R2 contract](../../docs/evaluation-contract.md)

## Source checks

The source researcher, verifier and lead matched the original `literature/llm-srbench-2025/source.pdf` in the parent research project to SHA-256 `8032f7e8949dda71bfa584c9f9a6bf3fa033a6748a2e2d57d0060c7099fe62e3`. The [shared edition record](../../docs/agents.md#read-llmsrbench) is current and reviewed with limitations. The [ICML 2025 camera-ready copy](https://creddy.net/papers/ICML25.pdf) supplies the page numbers. Page previews are derivatives. The digest identifies the original. The [formal publication](https://proceedings.mlr.press/v267/shojaee25a.html) establishes the edition. The [authors' repository](https://github.com/deep-symbolic-mathematics/llm-srbench) identifies the two categories. The following checks cover selected claims.

| Evidence checked in Shojaee et al. | Observation | Implication for this proposal |
| --- | --- | --- |
| Fig. 3 and §§2.1–2.2, pp. 4–5. Appendix E, p. 22 | Changing the target can restrict the valid input domain or obscure the original physical interpretation. The synthetic tasks introduce generated terms. | Pair transformed versions with the parent law. Score a synthetic term against its generator only if the decomposition is identifiable. |
| Appendix A.2, pp. 13–14 | A later portion of a trajectory or the high end of temperature provides the synthetic extrapolation test. | A within-task shift alone cannot establish transfer to a new family or independent experiment. |
| §2.3, p. 5. Appendix B, pp. 14–16, Fig. 11 | The symbolic judge allows free choice of parameters. The example program also clips a denominator. The reported accuracy at tolerance checks every point. | Keep returned coefficients and domain conditions in the local exact judge. Inspect behaviour where a clipping operation binds. Keep pointwise and all-points scores distinct. |
| §3.1, p. 6 and Table 2, p. 17 | DataBlind withholds observations during generation. The implementation table also lists skeleton parameter fitting. | A stricter diagnostic would freeze the proposal before fitting any constants. It cannot identify a model's training history. |

## Challenges to the design

These are analytic counterexamples and prospective controls. They are independent of any R2 outcome.

| Proposed claim | Case that breaks a weaker rule | Required response |
| --- | --- | --- |
| An accurate residual identifies a new mechanism | With *y* = *x*² and *b* = *x*, *h* = *x*² − *x* corrects the model exactly. Any shift of a common function between *b* and *h* preserves their sum. | Include a flexible baseline and a direct full search. Withhold term identity when the decomposition is ambiguous. |
| A novel tree is a new law | (*x* + 1)² and *x*² + 2*x* + 1 can have different trees. Conversely *x* + 2 and *x* + 3 share a constant-abstracted tree. | Separate domain-qualified identity, raw tree distance and predictive value. |
| A weak deletion warrants permanent exclusion | A small high-order term may be negligible near the centre. | Preserve the candidate, assess grouped deletions in shifted development folds and reserve a new block for any revised candidate. |
| A cancellation proves domain equality | (*x*² − 1) / (*x* − 1) and *x* + 1 agree on regular points. Only one is defined at *x* = 1. | Reject exact recovery on a reference interval containing 1 if the candidate leaves that point undefined. |
| A unit conflict disappears after enough restarts | A dimensionless sinusoid added directly to a length still has incompatible units. | Retain the B candidate and the witness. A corrected expression must repeat checks under a new linked ID. Unknown coefficient units stay unresolved. |
| An anonymous view is always blind | A cache can carry a named sibling into an anonymous attempt. | Reset each attempt from a recorded state. Check for dependence on arm order. |
| Seed recurrence confirms transfer | Several seeds can share one trajectory and one systematic fault. | Count independent families or blocks for inference. Preserve all scheduled attempts in the ledger. |
| A residual hot spot validates the explanation it suggested | Choosing terms after seeing the final domain exposes that domain. | Retire the exposed domain from confirmation. Require a fresh block for the revised claim. |

## Limits of the evidence

[Previous demonstrations](../../docs/route-results.md) used different decision rules. The [reference record](../../REFERENCES.md) records limits on published counts. This review did not recount public tasks, audit every row of a benchmark, rerun an engine, reproduce published scores or open R2 tests. No results from the proposed study enter the review.
