# Q: Diagnosing three sources of error

[Українською](MANIFEST.uk.md)

Reuse eight previously seen D1 variants from [Gemma-dev](../neu-q-gemma-control-2026-12-17/): two groups with YES, NO, missing, and conflict cases. This is diagnostic, not Q confirmation. First paired run: Qwen3.5-9B Q4_K_M, SHA-256 d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43, llama.cpp b13171 (88405c1af), cloud CPU with 6 threads, without OMEN or API. Two requests per case, seed 1217, ctx 2048, temperature 0, 96-token cap, 35 seconds per request and 8 minutes overall. Randomize arm order with the seed. Both arms use the same documents.

1. Direct decision and its evidence (visible ID list).
2. The model returns the rule ID and an exhaustive list of current records relevant to the target metric and task, without deciding. Code reads numbers only from the cited fragments, checks sufficiency, and performs a simple numeric comparison. It does not filter records by title, environment, or metric; the test measures whether the model selected the correct records.
3. Code with gold IDs is a positive control for the evaluator, not a model result. Count absent evidence, equally valid conflicting values, wrong references, and invalid format separately. Count an abstention as justified only if its evidence set is exact; invalid formats do not count.

Measure validity, the exact evidence set in arm 2 (not merely whether the IDs exist), supported correct decisions, missing and conflicting cases separately, paired wins and losses, and cases with correct IDs but wrong decisions. The decomposition is eligible for fresh dev only with ≥3/4 supported complete decisions, ≥3/4 justified abstentions, and at least one paired win with no losses. Otherwise record the diagnosis and neither tune against the test nor open the holdout or L. This compares two workflows, not a causal demonstration of the merits of JSON or code alone.
