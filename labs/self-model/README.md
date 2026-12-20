# SM-001 · Predicting one's own errors

[Protocol](PROTOCOL.md) · [Manifest (English)](MANIFEST.md) · [Frozen manifest (Ukrainian original)](https://github.com/tarazum/mdlslab/blob/3648fcfb78b4a13761450cd575abf9b19f9f1073/labs/self-model/MANIFEST.uk.md) · [Code](pilot.py) · [Aggregates](aggregates.json) · [SM-002 exit criteria](SM-002-EXIT-CRITERIA.md) · [Українська](README.uk.md)

**Verdict: inconclusive.** Both models solved all 32 tasks without answer-format failures; on 13 of the 24 test tasks, exactly one model was correct. The second model did not produce enough forecasts for the primary comparison. Forecasts were sealed with hashes before separate solving sessions began; invalid blocks were not retried.

| Across 24 test tasks | Qwen3.5-9B | Gemma 4 E4B |
| --- | ---: | ---: |
| Solutions in the correct format | 24 | 24 |
| Correct solutions | 6 | 11 |
| Valid forecasts about self and the other model | 16 | 0 |
| Valid neutral difficulty estimates | 24 | 0 |

Qwen: two test forecast blocks of four tasks exceeded 32 seconds. Gemma: all eight paired forecast blocks and all eight neutral blocks (including calibration) reached the 128-token limit, though the A–D answer blocks finished. It is unknown which stage of response formation used up the budget. Both models completed the run on CPU within the fixed constraints without paid APIs or OMEN; approximate peak RSS was 7.86 GiB for Qwen and 5.86 GiB for Gemma.

For Qwen, the planned Brier calculation with missing-value substitution gives 0.521 for its self-forecast against 0.390 for the calibration constant (lower is better). This does not support the hypothesis in this setup. The other model's forecast for Qwen was entirely replaced by the constant, and the averaged neutral control was partly unmeasured. Gemma's self-forecasts were entirely missing: their calculation equals the constant and is not a model result. Centered scores using fallback values do not establish directional accuracy. The two-family criterion was not met.

**Next control, not a run:** First check four single-number forecasts, one per request, identical for both families. This separates numeric-format completion from error prediction. Do not evaluate the hypothesis without adequate coverage. No conclusion about consciousness.
