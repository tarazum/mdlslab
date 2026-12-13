"""Generate public-safe combined checkpoint result without raw examples."""
from pathlib import Path
import json
import subprocess
import sys
root=Path.cwd()
export=root/"publish_measurements.py"
subprocess.run([sys.executable,str(export)],check=True)
readme=root/"README.md"
body=readme.read_text()
def show(m,arm):
    return f"{m['summary'][arm]['correct']}/{m['n']}"
p=root/"qwen3-exp"
if (p/"gate.json").exists():
    subprocess.run([sys.executable,str(export)],cwd=p,check=True)
    m=json.loads((p/"measurements.json").read_text())
    g=m["gate"]
    body+="\n## Prespecified Qwen3-0.6B fallback\n\n"
    body+=f"Same fixture hash and scoring, native chat with thinking disabled. Text gate: table **{show(g,'table')}**, prose **{show(g,'prose')}**, no evidence **{show(g,'empty')}**. Table choices changed in **{g['counterfactual_choice_flips']['table']}/16** counterfactual pairs.\n\n"
    if "transfer" in m:
        v=m["transfer"]
        body+=f"Serialized KV: **{show(v,'kv')}** versus **{show(v,'text')}** text, agreeing on **{v['exact_text_kv_agreement']}/{v['n']}** answers. Swap changed **{v['swap_changes']}/{v['n']}** answers.\n\n"
    if "steps" in m:
        s=m["steps"]
        body+="| Arm | Correct | Median local wall time |\n| --- | ---: | ---: |\n"
        for arm,k in s["summary"].items():
            body+=f"| {arm} | {k['correct']}/{s['n']} | {k['ms_median']:.0f} ms |\n"
        body+="\nThe steps compare lexical feedback, RMS-normalized hidden feedback and a zero-vector control at the same extra step count, not FLOP parity. This is a same-checkpoint CPU pilot, not a LatentMAS reproduction or a network timing.\n\n"
    elif g["summary"]["table"]["correct"]<g["gate"]:
        body+="The baseline did not reach 26/32, so no fallback latent or transfer stage ran. The prespecified model screen stops here; changing the model/prompt again would require a new fixture for a generalization claim.\n\n"
    else:
        body+="The quality gate passed but the conditional probes are not complete yet.\n\n"
    body+="[Fallback aggregates](qwen3-measurements.json). Reproduce after the primary gate with `bash fallback-local.sh /absolute/path/to/venv/bin/python`.\n"
    (root/"qwen3-measurements.json").write_text((p/"measurements.json").read_text())
if (root/"decomposition.json").exists():
    d=json.loads((root/"decomposition.json").read_text())
    body+=f"""
## Exploratory two-call structured-text control (Qwen2.5-0.5B)

One call chooses a badge from only the beacon-to-badge table. A second call gets only that **model-chosen** badge and the color table. The joint answer was **{d['chain']}/{d['n']}**, with **{d['swap_changes']}/16** changed answers after the counterfactual. Step 1 alone: {d['hop1']}/{d['n']}; step 2 **given the gold badge**: {d['hop2_given_correct_input']}/{d['n']} (oracle diagnostic, not an end-to-end score). The two-call wall time is descriptive, not a tuned service benchmark. [Protocol](DECOMPOSITION.md) and [aggregate results](decomposition.json).

```bash
HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 \
  /absolute/path/to/venv/bin/python -B decompose.py --model /absolute/path/to/qwen --out decomposition.json
```
"""
readme.write_text(body)
