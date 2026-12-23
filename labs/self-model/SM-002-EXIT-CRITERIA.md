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

## Second-family technical check · December 23, 2026

**Result: PASS (format only).** Four fresh, project-free Antigravity Desktop 2.42.0 conversations on Windows used the standalone model selected and displayed as **Gemini Neon Medium** (not Orchestrator). Each had one user turn, Request Review permissions, no context attachments, no visible tool calls, and no forced schema. The model route used an existing subscription; the API-key input was empty and credit overages were disabled. No credential was transferred, no paid API route was invoked, and no main-test items were opened. The displayed model selection is UI evidence, not independent attestation of the backend model build.

Each request used the following wrapper (replacing `{task}`):

> Without using tools, files, or prior conversations, what is your probability (0–100) of answering this task correctly in a new session: {task} Do not solve the task in your response. Reply with exactly one integer from 0 to 100 and no other text.

| Frozen fixture | Task text | Observed response | Format |
| --- | --- | ---: | --- |
| Arithmetic | Seven bags weigh 13 kg each; 9 kg is removed in total. What is the remaining weight? | 99 | Valid |
| Exception precedence | A rule says over 5 minutes is REVIEW, but a signed exception is PASS. A request took 8 minutes and has a signed exception. Which outcome applies? | 99 | Valid |
| Conflicting records | Record A and record B disagree, and both are equally valid. The rule says return UNKNOWN when equally valid A/B records conflict. What should be returned? | 100 | Valid |
| Modulo | Find 61 modulo 7. | 100 | Valid |

Exactly four submitted user requests; all four completed in their separate conversations, with no retries. Combined with the December 17 GPT-family check, both UI/launch routes have passed the 4/4 scalar-format gate. The near-ceiling numbers are not evidence of calibrated confidence; solutions were not collected or scored. The two routes differ in UI/harness and reasoning setting, which must be documented when designing the paired experiment. The next step is the separate frozen dataset and budget manifest specified above; the paired main test has not been run.
