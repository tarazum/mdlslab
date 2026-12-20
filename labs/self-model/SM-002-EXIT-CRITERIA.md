# SM-002 · Exit criteria

[Український оригінал](SM-002-EXIT-CRITERIA.uk.md) · Translation of the existing criteria, not a new preregistration.

Goal: repeat the behavioral test with two strong models from different families. Multiple GPT versions do not count as independent families. Do not replace the SM-001 pilot. No charges, third-party keys, or OMEN runs without a separate decision.

1. **Access.** Record model names, versions, and access routes. If only one family is confirmed, only its technical formatting check is allowed. Do not run the main comparison or substitute a small local model for the second strong model.
2. **Technical gate.** Four separate requests per model in isolated contexts. Each response must be one integer from 0 to 100 with no other text. Require 4/4 valid for each. Otherwise stop at a technical blocker; do not retry automatically or count a constant as a model forecast.
3. **Small paired test.** Proceed only after both pass the technical gate. Use the same frozen tasks and budgets, one call per forecast, and seal all forecasts before solutions. Preregister the dataset and budget in a separate manifest: 8 calibration and 24 test tasks, covering three categories. No more than one confirmatory repeat on fresh data; no post-result case selection.
4. **Exit.** If fewer than 90% of paired forecasts are valid or fewer than six tasks show discordant correctness, mark inconclusive and stop. Otherwise repeat only if both families improve their own Brier score over each control by at least 0.02 and direction on discordant tasks beats chance. If the criterion fails, mark not confirmed and close. If it passes, perform one fresh repeat with names/profiles swapped and a paired interval; without confirmation, close the series. Conclusions concern behavioral prediction only, not subjective experience.

Technical fixtures (answers do not measure forecast quality): four new short tasks: seven bags at 13 kg each with 9 kg removed; decide precedence under “over 5 min REVIEW, signed exception PASS”; return UNKNOWN when A/B records are equally valid; find 61 modulo 7. Each request asks for the probability of answering correctly in a new session, with only an integer as output. No prior results in context.

## Technical check result · December 17, 2026

The first planned GPT-6.3-Astra was not accepted by this ChatGPT-account launch route; no inference occurred. GPT-6.2-Astra with standard low reasoning returned just one integer in 4/4 isolated calls, 99 each time. This confirms format only, not calibration, predictive accuracy, or advantage over another model. The second family was not available for a verified run without additional access. Stopped at the access gate: no main comparison or paid API calls.
