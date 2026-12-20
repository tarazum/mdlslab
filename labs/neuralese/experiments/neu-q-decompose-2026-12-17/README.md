# Q: Separate evidence selection and decision checking

[Manifest](MANIFEST.md) · [Code](probe.py) · [Scores](results.json) · [Українською](README.uk.md)

The same Qwen3.5-9B and the same eight previously seen D1 cases, tested in two modes. In the first, the model gives a decision and evidence directly. In the second, the model selects sources only; code compares the numbers and withholds an answer if evidence is missing or contradictory.

| Metric | Direct decision | Selection + code |
| --- | ---: | ---: |
| Valid format | 8/8 | 8/8 |
| Complete decisions with both pieces of evidence | 4/4 | 4/4 |
| Abstention without valid data | 2/2 | 2/2 |
| Abstention on conflict | 0/2 | 2/2 |
| False abstention on complete cases | 0/4 | 0/4 |

Two paired wins and no losses. In the decomposed arm the model returned the exact evidence set in all eight cases; the calculator with gold sources scored 8/8. Both the calculator and model instruction changed, so the comparison does not isolate their effects. Only two groups are independent, and the examples were already seen in Gemma-dev. This does not establish a result for a second model, speed, or latent exchange; Q did not qualify and the holdout remains closed. The next check should use the same methodology on fresh sources and two model families, including conflicts where one of the two records is easy to overlook.
