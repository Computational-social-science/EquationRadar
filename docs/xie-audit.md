# One tolerance, two different outcomes

[Xie et al. v1](https://arxiv.org/pdf/2607.04156v1#page=8) report the fraction of individual predictions within 10% relative error. [LLM-SRBench](https://creddy.net/papers/ICML25.pdf#page=5) measures the fraction of equations for which **every** test point meets the tolerance. A single missed point among 100 yields 99% for the first measure and zero successes for that equation for the second. Neither is an identity test.

## Recount of Xie et al.

We extracted 492 numeric records from the [supplement](https://arxiv.org/pdf/2607.04156v1#page=27). Six roles each cover 74 Feynman problems, seven additional formulas and one battery task. The Feynman group below is separate. The synthetic experiment starts with a selected subset of 74 of 100 tasks. The per-problem records do not expose seed uncertainty.

| Role | Printed ACC (%) | Valid problems | Recomputed ACC (%) | Common 73 ACC (%) | Common 73 NMSE | Printed mean tokens | All 74 mean tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Candidate decider | 95.2 | 74 | 95.24 | 95.17 | 0.03030 | 102527 | 838008.0 |
| DrSR | 66.5 | 74 | 66.46 | 67.26 | 0.16687 | 2835147 | 3002386.2 |
| Equation author | 89.2 | 74 | 87.10 | 86.92 | 0.39280 | 449627 | 449627.0 |
| LLM-PySR | 95.8 | 73 | 95.71 | 95.71 | 0.03410 | 91273 | 110647.5 |
| LLM-SR | 89.2 | 74 | 89.18 | 89.03 | 0.05137 | 2208135 | 2208134.8 |
| PySR | 92.2 | 74 | 90.24 | 90.10 | 0.10578 | – | 0.0 |

Each ACC is the arithmetic mean over the indicated equations. On [p. 100](https://arxiv.org/pdf/2607.04156v1#page=100), task III.19.51 reports a missing formula and NMSE with ACC −1 for the controller. We preserve that sentinel. The controller's mean on 73 valid tasks is 95.71%. Assigning the undefined ACC its two extreme admissible values, zero and one, gives 94.42–95.77% over 74 tasks. This is a sensitivity interval. It has no probabilistic interpretation.

On the 73 common tasks the controller exceeds PySR by **5.61 percentage points** on average. It leads on 16 tasks, ties on 52 and trails on five. The median difference is zero. Deleting any one paired task yields a mean advantage between 4.38 and 6.73 points. Against the candidate decider the controller has a positive mean advantage of 0.54 points yet wins four, ties 60 and loses nine. Its mean NMSE is also higher. Score differences at most 10⁻¹² in magnitude count as ties.

For prediction, the controller's sample SD of NMSE from valid equations is 0.1524. The value 0.023 in [Extended Data Table 1](https://arxiv.org/pdf/2607.04156v1#page=13) is close to the sample variance, 0.0232. For cost, eight candidate-decider rows each give 6,890,288 tokens. The DrSR token median is 2,835,146.5. These observations do not establish how the summary was produced. The public [results tree at the inspected commit](https://github.com/XieZikai/LLM-PySR/tree/aa6e3ac34f7add0b9fe4529f465744c88ce2a71b/results/ai_feynman) does not supply complete independent run-level evidence for these discrepancies. Both transcriptions remain visible.

The controller could use ten adaptive outer rounds. Standalone PySR used 200 fixed iterations. The comparison used a modified 40-sample DrSR and a 2,500-sample LLM-SR. Differences in access to context, search, optimization and inference prevent a compute-normalized interpretation. Tokens alone cannot measure total cost.

## Reproduce

The standard-library path reuses [the numeric extract](../data/xie_v1_supplement.csv) and verifies [the summary](../data/xie_v1_audit.json). Full extraction checks the original PDF SHA-256 and uses independent parse strategies with pypdf 6.21.4 and pdfplumber 0.11.9. Both parse the same edition and agree on all 492 keys and numeric triples. This checks transcription and aggregation. It cannot verify measurements made by the original investigators.

~~~sh
python scripts/audit_xie.py
python scripts/audit_xie.py --pdf local/2607.04156v1.pdf
~~~
