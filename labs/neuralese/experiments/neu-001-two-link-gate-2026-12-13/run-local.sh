#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
py=${1:?Supply Python in the previously pinned CPU environment}
model=${2:?Supply verified local model directory}
rev=${3:?Supply exact model revision}
work=${4:?Supply output directory}
start=${5:-all}
mkdir -p "$work"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
"$py" -B -m unittest -v test_series test_oracle
if [[ "$start" == all ]]; then
  "$py" -B series.py gate --model "$model" --revision "$rev" --out "$work/gate.json"
elif [[ "$start" != resume ]]; then
  exit 64
fi
if "$py" - "$work/gate.json" "$rev" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r["stage"]=="gate" and r["model"]==sys.argv[2] and r["n"]==32 and len(r["rows"])==96
raise SystemExit(0 if r["summary"]["table"]["correct"]>=r["gate"] else 1)
PY
then
  for stage in transfer steps; do
    "$py" -B series.py "$stage" --model "$model" --revision "$rev" --out "$work/$stage.json"
  done
else
  echo 'Gate did not pass; stop before transfer or hidden-step claims.'
fi
