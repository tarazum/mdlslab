"""Create publication-safe prose from the frozen plan and aggregate-only results."""
import json
from pathlib import Path
p=Path(".")
d=json.loads((p/"results.json").read_text())
s=d["summary"]
total=sum(row["n"] for suite in s.values() for row in suite.values())
if total!=33: raise ValueError("unexpected run coverage")
assert s["hotpot"]["full"]["n"]==8 and s["technical"]["full"]["n"]==3
pass_h=s["hotpot"]["full"]["joint"]>=6
pass_t=s["technical"]["full"]["joint"]>=2
missing=sum(x["missing"]["abstained"] for x in s.values())
passed=pass_h and pass_t and missing>=6
out="""# NEU-001 real-document grounding pilot

This series step replaces the earlier one-token synthetic gate with short generated answers and cited evidence. It uses a 4B model and a small public-document sample; it is still a **text baseline**, not a report of latent-speed or latent-accuracy improvements.

## Measured outcomes

| Suite | Evidence | Answer correct* | Exact evidence labels | Correct + grounded | Explicit abstentions | Cited a missing label | Correct but unsupported |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
"""
for suite,title in (("hotpot","HotpotQA"),("technical","Engineering docs")):
    for arm in ("full","missing","none"):
        r=s[suite][arm]; n=r["n"]
        out+=f"| {title} | {arm} | "+" | ".join(f"{r[k]}/{n}" for k in ("correct","citations_exact","joint","abstained","invalid_citation","unsupported_correct"))+" |\n"
out+="\n*For HotpotQA, official-style normalized exact answer match. For the engineering questions, all prespecified factual patterns must be present. An evidence win requires the exact two annotated **supplied** document labels, not just a correct answer. Missing/none arms score correct answers separately as unsupported.*\n\n"
out+=f"**Predeclared gate: {'passed' if passed else 'did not pass'}**. Full HotpotQA jointly correct: {s['hotpot']['full']['joint']}/8 (minimum 6); engineering jointly correct: {s['technical']['full']['joint']}/3 (minimum 2); explicit abstention when one necessary document was removed: {missing}/11 (minimum 6). See [aggregate results](results.json) for truncation, format validity, tokens and descriptive latency.\n\n"
out+="""## Protocol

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
"""
(p/"README.md").write_text(out)
