# NEU-001 real-document grounding pilot

This series step replaces the earlier one-token synthetic gate with short generated answers and cited evidence. It uses a 4B model and a small public-document sample; it is still a **text baseline**, not a report of latent-speed or latent-accuracy improvements.

## Measured outcomes

| Suite | Evidence | Answer correct* | Exact evidence labels | Correct + grounded | Explicit abstentions | Cited a missing label | Correct but unsupported |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| HotpotQA | full | 4/8 | 2/8 | 0/8 | 1/8 | 0/8 | 0/8 |
| HotpotQA | missing | 1/8 | 0/8 | 0/8 | 4/8 | 0/8 | 1/8 |
| HotpotQA | none | 0/8 | 0/8 | 0/8 | 8/8 | 0/8 | 0/8 |
| Engineering docs | full | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 0/3 |
| Engineering docs | missing | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| Engineering docs | none | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 |

*For HotpotQA, official-style normalized exact answer match. For the engineering questions, all prespecified factual patterns must be present. An evidence win requires the exact two annotated **supplied** document labels, not just a correct answer. Missing/none arms score correct answers separately as unsupported.*

**Predeclared gate: did not pass**. Full HotpotQA jointly correct: 0/8 (minimum 6); engineering jointly correct: 3/3 (minimum 2); explicit abstention when one necessary document was removed: 4/11 (minimum 6). See [aggregate results](results.json) for truncation, format validity, tokens and descriptive latency.

## Protocol

- **Engine:** [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [community Q4_K_M conversion](https://huggingface.co/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF) with verified SHA-256, [llama.cpp build b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171), one CPU worker with six inference threads, local loopback only. Temperature 0, up to 110 generated tokens, explicit JSON schema for format. No label, answer token, gold citation or chain-of-thought is supplied to the model. The engine and quantization differ from the earlier small-model run, so this is not an isolated model-scale comparison.
- **Wikipedia evidence:** eight hard bridge-validation questions selected once from the first 100 rows of the [HotpotQA distractor dataset](https://hotpotqa.github.io/), each with two gold evidence articles and four native distractors. We keep an answer-bearing support article identifiable from the annotations so we can remove it cleanly. This is a selected small subset; the original corpus is public and old, so model familiarity or contamination is possible. No raw corpus or public answer transcript is redistributed.
- **Engineering evidence:** three invented maintenance scenarios with facts from real public documentation: [Cloudflare D1 limits](https://developers.cloudflare.com/d1/platform/limits/) and [replication](https://developers.cloudflare.com/d1/best-practices/read-replication/); [Azure Functions runtime](https://learn.microsoft.com/en-us/azure/azure-functions/functions-versions) and [Linux Consumption hosting](https://learn.microsoft.com/en-us/azure/azure-functions/consumption-plan); [GitHub Actions schedule events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and [retention settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository). We use dated short paraphrases and nearby distractors; these are evaluation cases, not advice about any account or deployed system.
- **Ablation:** the same question and IDs are reused; the answer-bearing/required excerpt is removed, or no excerpts are shown. The prompt asks to abstain if any required fact lacks support. The 33 calls are interleaved in a fixed order and checkpointed after each successful request. Different permissible evidence may exist elsewhere; the score concerns the supplied snapshot only.
- **Limitations:** 11 questions, no accuracy generalization or latency/SLA claim. Exact two-label matching is strict. Technical criterion matches all predeclared date/limit patterns but is not a full semantic grader of arbitrary prose. Measured local time includes model/HTTP request on resident weights and is not a cross-host or latent benchmark.

## Reproduce

Use the pins in `pins.env`. Download the exactly pinned GGUF and official runtime, verify both SHA-256 hashes, and download the public HotpotQA view used by the evaluator:

```bash
curl -fL 'https://datasets-server.huggingface.co/rows?dataset=hotpotqa%2Fhotpot_qa&config=distractor&split=validation&offset=0&length=100' -o hotpot-first100.json
sha256sum -c dataset-sha256.txt
bash run-local.sh
```

Unpack the verified runtime under `bin/` with its top-level release directory intact. A mismatch in the dataset checksum is a provenance change; don't silently resample. The exact evaluation IDs and view row indices are in `results.json`. The local journal is resumable but not part of the public repository. Read [PLAN.md](PLAN.md) for the preregistered stopping criterion. Data and model artifacts remain in the isolated CPU environment; no paid API or user device was used.

## What synthetic fixtures missed

The four correct HotpotQA answers all cited **only the article containing the answer**, omitting the annotated bridge article that justifies how it connects to the question. Two additional answers named the right pair of articles but were not exactly correct. Exact answer and strict two-source coverage therefore tell different stories. This descriptive audit did not change the frozen gate. See [diagnostic counts](diagnostics.json).

There is a separate false-confidence failure under missing evidence. All three engineering answers were correct with their source sets intact, and all three abstained with no documents at all. Removing just one required excerpt led to **three wrong answers**, none abstaining, even though the cited labels remained present. For example, without the official passage about the legacy Linux Consumption hosting retirement, the model substituted the earlier Linux v3 runtime cutoff from a distractor. These are distinct events in the [Microsoft Functions hosting documentation](https://learn.microsoft.com/en-us/azure/azure-functions/consumption-plan). The issue is claim-to-evidence binding rather than just whether cited IDs exist.

For the next state-handoff comparison, keep explicit evidence IDs outside the state packet and score each needed link plus appropriate abstention. Compare against concise structured text on a new document set; do not use answer-only scoring to declare a latent speedup.
