# Self-modeling: can a model predict its own errors?

[Український оригінал](PROTOCOL.uk.md) · Translation of the frozen design, not a new preregistration.

This is a separate mdlslab research track, not a test of consciousness or a Neuralese stage. The question is whether the forecast of one's future answer differs from a generic difficulty estimate or a forecast by another model.

**Initial test.** Qwen3.5‑9B Q4_K_M and Google Gemma 4 E4B IT QAT Q4_0, both on Dot Cloud CPU. No OMEN, Salad, paid APIs, or private data. Before inference, separately freeze revisions, runtime, generator, exact tasks, scoring keys, seed, compute budget, and order. Do not choose tests after seeing forecasts.

- Split 32 public or synthetic machine-checkable tasks into 8 calibration tasks and 24 fresh test tasks. Three slices: numerical/unit checks, rules with exceptions, and conflicting excerpts. Do not copy Neuralese cases. Group variants of the same task for statistics.
- Both models independently predict the probability of a correct answer for themselves and the other model under the same budget. A separate call forecasts from task difficulty alone without model names. Use the same sources and regime description and randomize self/other order. Do not request the answer or reasoning in a forecasting session. If a model solves the task internally, this design does not isolate that effect.
- Seal all test forecasts with a hash and timestamp **before** separate solving sessions. A solving session sees neither the forecast nor the forecasting-call history. Score exact correctness with the frozen evaluator. Track invalid forecasts and answers separately; substitute the fixed calibration baseline for missing forecasts rather than selectively excluding inconvenient cases.
- For each target model, compare Brier loss for self-forecast against the other model's forecast, the neutral difficulty estimate, and a constant based on Laplace-smoothed calibration accuracy. Separately report discrimination on tasks where the models disagreed in correctness, and the number of those tasks. A global confidence level is not a self-specific signal.
- Pilot signal for a repeat: ≥0.02 Brier improvement over all baselines in each family, ≥6 discordant test tasks, and better directional accuracy on those tasks rather than just a shift in average confidence. Too few discordant tasks, a resource blocker, or an unclear result is inconclusive; systematic underperformance is negative. Confirm only on a fresh sample with swapped names/profiles and a fixed paired interval; do not tune criteria after the pilot.
- Publish the manifest, code, and permitted aggregates, not raw answers, private examples, or internal states. A positive result would indicate calibrated behavior under this particular procedure. It would not demonstrate an internal self-model, let alone subjective experience.

**Status in this design record:** frozen; not run.
