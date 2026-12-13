#!/usr/bin/env bash
set -euo pipefail
# Inputs: pinned Python, previous three-role experiment source,
# frozen prior fixture directory, verified Qwen model directory, new output directory.
py=$1; source=$2; old=$3; model=$4; out=$5
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
mkdir "$out"
cp "$old/write.json" "$out"
run() {
  "$py" - "$source" "$1" "$model" "$2" "$out" <<'PY'
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1])
import three
three.BRIDGE_REV="7ae557604adf67be50417f59c2c2f167def9a775"
stage,model,text,out=sys.argv[2:]
if stage=="score":
    three.score(Path(out))
    raise SystemExit
three.run(SimpleNamespace(stage=stage,model=Path(model),text=Path(text) if text else None,
                          packets=Path(out)/"packets",out=Path(out)/(stage+".json")))
PY
}
run text "$old/text-only-control"
"$py" - "$out" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
a={r["id"]:r["answers"] for r in json.loads((p/"write.json").read_text())}
b=json.loads((p/"text.json").read_text())
counts=[sum(r["prediction"]==a[r["id"]][k] for r in b if r["k"]==k) for k in (0,1)]
if len(a)!=24 or {(r["id"],r["k"]) for r in b}!={(cid,k) for cid in a for k in (0,1)} or len(b)!=48:
    raise ValueError("incomplete fixture")
print(f"Qwen text scores, direct and two-hop: {counts}")
(p/"text-gate.json").write_text(json.dumps(dict(direct=counts[0],two_hop=counts[1],n=24,gate=18),indent=2)+"\n")
PY
if "$py" -c 'import json,sys; d=json.load(open(sys.argv[1])); raise SystemExit(0 if min(d["direct"],d["two_hop"]) >= d["gate"] else 1)' "$out/text-gate.json"; then
    mkdir "$out/packets"
    run encode "$old/text-only-control"
    for stage in latent swap empty score; do run "$stage" ""; done
else
    echo "Text-only baseline did not pass the quality threshold; no latent test run."
fi
