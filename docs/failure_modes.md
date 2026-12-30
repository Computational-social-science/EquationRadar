# Failure modes and decisions

| What can go wrong | How to detect it | How the comparison changes |
| --- | --- | --- |
| A high test R² hides an incorrect expression | Score a nearly correct coefficient and a shifted output against a known target | Retain numerical success, exact identity and the source-specific symbolic flag separately |
| Unavailable results favour one solver | Count unique equation–seed keys before merging and inspect the unmatched sets | Show paired and all-method intersections separately. Report bounds for all planned attempts |
| Correlated seeds inflate apparent sample size | Count distinct equations, training splits and repeat runs | State the independent unit. Avoid confidence intervals that treat seeds as independent equations |
| A failed run is removed or converted to zero | Read sentinels and compare reported and observed denominators | Keep the failure visible, specify the conditional population and report a failure sensitivity analysis |
| A judge sees the target or privileged context | Inspect exactly what was passed to the solver and selection code | Separate original labels, units-only and blind input. Exclude target access from a blind claim |
| A controller sees more search opportunities | Count outer rounds, proposals, optimizer calls, real time, cores and tokens | Keep costs by resource. Never infer parity from matching just one limit |
| A task is tuned after inspecting results | Freeze discovery, validation and final holdout roles before evaluation | Label the exposed result developmental. Final checks require untouched evidence |
| Extrapolation appears reliable after trimming | Compare point masks, refitting policy and denominator floors | Preserve full-test, trimmed and post-refit results as different criteria |
| A restored equation has a domain hole | Check denominator zeros and unsupported operators | Return an indeterminate verdict where domains or equivalence cannot be established |
| An article changes between editions | Match the work and check the final pages, definitions and appendices | Retire earlier active citations. Re-extract changed values before ranking |
| Several papers reuse one benchmark | Record dataset lineage and imported results | Reject a cross-paper grand mean and avoid treating copied scores as replications |

The [paired archive](srbench-audit.md) and [appendix](xie-audit.md) show actual discrepancies. Other entries describe prospective checks. [Methods](methodology.md) and [metrics](metrics.md) define the active scoring rules.
