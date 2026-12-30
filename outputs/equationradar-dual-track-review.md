# Can EquationRadar distinguish recovery from discovery?

**Design review · R2 proposal**

[Research plan](../PLAN.md) · [Evaluation contract](../docs/evaluation-contract.md) · [Review scope](.plans/equationradar-dual-track-review-plan.md) · [Evidence and counterexamples](.drafts/equationradar-dual-track-review-evidence.md)

## Summary assessment

The first independent test should measure recovery of known laws. The discovery board asks whether a reproducible correction can predict something the baseline misses. The proposed separation makes both claims testable. It provides no evidence yet that routing improves either outcome.

## Strengths

A common total budget charges the router for building its candidate pool. Pairing methods by law family avoids treating ten seeds of one law as ten laws. Retaining a weak term allows a later development check without using the final domain to choose the term.

## Critical issues

| Risk | Counterexample | Required safeguard |
| --- | --- | --- |
| A source score is mistaken for exact recovery | A judge can accept an expression for some coefficients even when the returned coefficients fail. [1](#source-paper) | Keep the published judgment separate. Check the submitted function, branch and coefficients before interpreting numerical tests. |
| A residual corrects a weak baseline | Fitting *x* to *x*² leaves *x*² − *x*, a perfect correction with no extra mechanism. | Compare with a flexible baseline and direct search. Challenge the term with a prediction on which alternatives disagree. |
| Search consumes its own test | The evaluator reveals a large error in one held domain and a solver then repairs it. | Move that domain to development. Score the revision on new, sealed evidence. |
| A syntactic change earns novelty | Expansion changes the tree. Abstracting constants makes unequal functions share a tree. | Preserve historical matches, compare in the original coordinates and report the equivalence verdict beside both distance measures. |

## Major issues

**A missing prediction cannot supply a loss.** Keep failures, withheld candidates and abstentions in scheduled delivery counts. Describe NMSE on the observed pairs and disclose missing coverage. A conditional gain alone cannot identify the mean loss across failed runs.

**A term and a whole formula can have different evidence.** A quarantined unit conflict needs a corrected candidate or documented resolution. A weak deletion can leave the term unresolved while the complete equation remains useful for prediction. Record both verdicts.

**Independence also depends on solver state.** An anonymous task can inherit information from a named version through retained prompts, caches or learned concepts. Restore the frozen starting state for every attempt and check whether reversing the order changes the result.

**Decision following review.** The [graded admission rule](../docs/evaluation-contract.md#graded-admission-for-measured-data) allows a predictive entry on sealed independent measurements. Supporting a mechanism requires a separate test that distinguishes the proposed explanation from an alternative. The role of noise in the primary recovery comparison remains open. Family counts, margins, detection targets, budgets and stopping rules still require a pilot and a locked design.

## Minor issues

The cost figure should label seconds, objective calls and independent data increments separately. Report repeat measurements and empty checkpoints explicitly. The nearest historical equation need not be the strongest baseline for prediction. An equivalent expression can also lie far away in tree space. An incomplete equivalence search leaves novelty unresolved.

## Reproducibility and verification

Companion-Inc Feynman supplied the research, adversarial review and verification roles. The lead reviewed the underlying pages and reconciled the changes. The [evidence record](.drafts/equationradar-dual-track-review-evidence.md) gives source identity, locators, counterexamples and exclusions. These checks concern the design. No R2 implementation, pilot, cost curve or independent outcome was tested.

## Inline annotations

- [Evidence boundary](../docs/evaluation-contract.md#protect-the-evidence-boundary). Use shifted training folds to locate residual patterns. Keep final outcomes and private restrictions sealed.
- [Selective retention](../docs/evaluation-contract.md#preserve-weak-signals-without-relaxing-final-checks). Freeze the eligibility rule before the first search. Repeated seeds cannot resolve a physical contradiction.
- [Historical comparison](../docs/evaluation-contract.md#discovery-cost-and-structural-novelty). Lock the library and acquisition policy. A high tree distance gives no credit for predictive accuracy.
- [Confirmatory comparisons](../docs/evaluation-contract.md#confirmatory-comparisons). Require every recovery condition on the same submitted equation. Separate null releases from planted-term detections.

## Recommendation

Resolve the [noise criterion](../PLAN.md#open-questions) before freezing a pilot. A failed null control blocks a discovery claim. A confidence interval that does not clear the minimum useful gain leaves recovery superiority unestablished. A reproducible loss reduction with no identifiable added term supports only a predictive result.

## Sources

<a id="source-paper"></a>

1. Shojaee, P. et al. [LLM-SRBench: A New Benchmark for Scientific Equation Discovery with Large Language Models](https://proceedings.mlr.press/v267/shojaee25a.html). *Proc. Mach. Learn. Res.* **267**, 55325–55359 (2025). Fig. 3, §§2.1–2.3 and 3.1, Appendices A.2, B.2 and E. See the [registered edition](../docs/agents.md#read-llmsrbench) for review limits.
