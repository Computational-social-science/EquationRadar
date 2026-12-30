# Review plan for the two EquationRadar boards

**Scope.** Review [the research plan](../../PLAN.md) and [the R2 contract](../../docs/evaluation-contract.md) starting at revision `fa3a292960a262ad625bd729e3b69636144116da`. The decision is whether the proposed design can separate recovery, discovery and predictive transfer well enough to specify a pilot. This review cannot establish solver performance.

| Responsibility | Question | Acceptance check |
| --- | --- | --- |
| Source researcher | What do the published transformed and synthetic tasks actually test? | Locate both constructions and the judge in the formal paper. Identify changes made by EquationRadar. |
| Method reviewer | Could a better residual, an unusual tree or a repeated seed be mistaken for a discovery? | Give a counterexample and specify the control that would expose it. Examine data access and the total cost of each comparator. |
| Evidence verifier | Can someone reconstruct the outcome for a failure, a quarantined item and an eligible candidate on each board? | Trace the revised text, definitions, source links and uncertainty. Report any unresolved endpoint or unsupported claim. |
| Lead | Does the revised design support the claims a reader will see? | Reconcile findings in the existing plan, distinguish requirements from proposals and retain reasons for withholding a conclusion. |

Check scope, falsifiability, comparator strength, reproducibility, novelty, claims, reporting denominators and presentation. For the proposed figure, inspect axes, eligibility, missing results and data costs. No R2 observations or figure are available for replication. Keep source checks, design review, implementation checks and empirical acceptance separate.
