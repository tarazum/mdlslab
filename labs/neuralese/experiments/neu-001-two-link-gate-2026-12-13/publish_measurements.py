"""Export only aggregates and generate a result summary for public documentation."""
import json
from pathlib import Path
P=Path(".")
stages={}
for name in ("gate","transfer","steps"):
    f=P/f"{name}.json"
    if not f.is_file():
        continue
    r=json.loads(f.read_text())
    assert len(r["rows"])==r["n"]*len(r["summary"])
    if "gate" in stages:
        assert r["fixture_sha256"]==stages["gate"]["fixture_sha256"] and r["model"]==stages["gate"]["model"]
    if name=="transfer":
        g={(x["id"],x["arm"]):x for x in r["rows"]}
        cases={x["id"] for x in r["rows"]}
        r["exact_text_kv_agreement"]=sum(g[c,"text"]["prediction"]==g[c,"kv"]["prediction"] for c in cases)
        r["swap_changes"]=sum(g[c,"kv"]["prediction"]!=g[c,"swap"]["prediction"] for c in cases)
        r["largest_label_logit_delta"]=max(g[c,"kv"]["max_label_delta"] for c in cases)
        from statistics import median
        r["median_kv_bytes"]=median(g[c,"kv"]["packet_bytes"] for c in cases)
    if name=="gate":
        g={(x["arm"],int(x["id"])):x["prediction"] for x in r["rows"]}
        r["counterfactual_choice_flips"]={arm:sum(g[arm,j]!=g[arm,j+1] for j in range(0,r["n"],2)) for arm in r["summary"]}
    del r["rows"]
    stages[name]=r
if "gate" not in stages:
    raise SystemExit("No evaluated model")
g=stages["gate"]
passed=g["summary"]["table"]["correct"]>=g["gate"]
assert passed or list(stages)==["gate"]
(P/"measurements.json").write_text(json.dumps(stages,indent=2,allow_nan=False)+"\n")
body=f"""# NEU-001 pilot: frozen two-link gate and conditional latent probes

This is a local CPU pilot in the Neuralese series, not a reproduction of [LatentMAS](https://proceedings.mlr.press/v306/zou26k.html). The [frozen plan](PLAN.md) sets the stop/go criteria. The fixture uses a deterministic seed and 16 paired counterfactuals. The pair changes which badge a beacon points to, not the question, answer choices, or badge-color facts. A deterministic two-lookup parser independently checks all 32 gold answers from the presented tables and is never used during model inference. No evidence gives a balanced chance baseline of 16/32. The answer is the higher logit of two explicitly offered one-token colors.

CPU measurements on a single AMD EPYC cloud host, two threads, FP32, warm model weights. The reported times are median per case in a randomized arm order where applicable; model startup, real network transport and disk persistence are not counted. Same checkpoint within every latent comparison, no trained cross-model alignment. Model revision and runtime versions are in [measurements.json](measurements.json). Synthetic data only and no public per-case rationale strings or activation tensors.

## Results

| Phase | Arm | Correct out of {g['n']} | Median wall time per case |
| --- | --- | ---: | ---: |
"""
for stage,m in stages.items():
    for arm,s in m["summary"].items():
        body+=f"| {stage} | {arm} | {s['correct']} | {s['ms_median']:.0f} ms |\n"
body+="\n"
if passed:
    body+="The compact text arm passed the prespecified quality gate. This is a different fixture and prompt format from the original 24-case run; its scores are not a matched improvement on that older test.\n\n"
else:
    body+="The compact text arm did not meet the prespecified quality gate; no latent stages were run for that checkpoint.\n\n"
flips=g["counterfactual_choice_flips"]
body+=f"Paired counterfactual choice changes (16 pairs): table **{flips['table']}**, prose **{flips['prose']}**, no evidence **{flips['empty']}**. The choice should change whenever the pointer selects the other colored badge.\n\n"
if "transfer" in stages:
    t=stages["transfer"]
    body+=f"Text and KV chose the same answer on **{t['exact_text_kv_agreement']}/{t['n']}** cases. Swapping the evidence changed **{t['swap_changes']}/{t['n']}** choices. Max answer-logit difference: {t['largest_label_logit_delta']:.6g}. The serialized packet's median size was {t['median_kv_bytes']:,.0f} bytes.\n\n"
    body+="Transport serializes the same prefix KV in memory, then reconstructs it for the question tail; the latent scoring call receives no prefix tokens. Prefix–tail tokenization equality is enforced. This is not an independent-process or real-network measurement, and matching logits are not a new reasoning capability.\n\n"
if "steps" in stages:
    body+="The four-step variants have the same number of extra model calls, not identical FLOPs. Text steps choose lexical tokens, continuous steps feed back the last hidden vector scaled to the embedding RMS, and zero steps use a vector with no case-derived content. The lexical and continuous variants share the same prefix cache and answer suffix. The zero control checks whether changing only extra sequence positions/steps can explain a result. The direct and marker-only controls distinguish a reasoning prefix from the effect of additional computation. No variant is the authors' full LatentMAS method.\n\n"
body+="""## Reproduce

Use the previously pinned stack and verified Qwen weights from the [handoff-cost experiment](../neu-000-handoff-cost-2026-12-13/). For the 0.5B model run:

```bash
bash run-local.sh /absolute/path/to/venv/bin/python /absolute/path/to/qwen \
  7ae557604adf67be50417f59c2c2f167def9a775 /absolute/path/to/output
```

For export, run `publish_measurements.py` from a directory containing verified stage JSON outputs. Only the aggregate export is intended for publication.
"""
(P/"README.md").write_text(body)
