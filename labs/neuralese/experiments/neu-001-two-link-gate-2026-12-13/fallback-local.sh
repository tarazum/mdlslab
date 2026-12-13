#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
py=${1:?Supply pinned Python}
"$py" - <<'PY'
import json
r=json.load(open("gate.json"))
assert r["stage"]=="gate" and r["n"]==32 and r["model"]=="7ae557604adf67be50417f59c2c2f167def9a775"
if r["summary"]["table"]["correct"]>=r["gate"]:
    raise SystemExit(42)
PY
rev=c1899de289a04d12100db370d81485cdf75e47ca
mkdir -p qwen3 qwen3-exp
for f in config.json tokenizer.json tokenizer_config.json model.safetensors; do
  if [[ ! -s "qwen3/$f" ]]; then
    curl -fsSL --retry 1 --retry-max-time 250 --max-time 220 "https://huggingface.co/Qwen/Qwen3-0.6B/resolve/$rev/$f" -o "qwen3/$f.tmp"
    mv "qwen3/$f.tmp" "qwen3/$f"
  fi
done
if [[ ! -s qwen3-sha256.txt ]]; then sha256sum qwen3/* > qwen3-sha256.txt; fi
sha256sum -c qwen3-sha256.txt
bash run-local.sh "$py" qwen3 "$rev" qwen3-exp all
