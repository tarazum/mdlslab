#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-"$PWD/.run"}
mkdir -p "$work"
work=$(cd "$work" && pwd)
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 JAX_PLATFORMS=cpu
export HF_HUB_DISABLE_TELEMETRY=1 PYTHONDONTWRITEBYTECODE=1
[[ -x "$work/venv/bin/python" ]] || python3 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.9.1+cpu'
"$py" -m pip install -r requirements.txt
"$py" -m pip check
"$py" -m unittest -v test_bench
download() {
  local name=$1 model=$2 revision=$3
  local d="$work/${name}-model"
  mkdir -p "$d"
  for f in config.json model.safetensors; do
    if [[ ! -s "$d/$f" ]]; then
      curl --fail --silent --show-error --location --retry 2 --max-time 480 \
        "https://huggingface.co/$model/resolve/$revision/$f" -o "$d/$f.tmp"
      mv "$d/$f.tmp" "$d/$f"
    fi
  done
}
cv=5cb6b99d5bc3d8c2817dd54045e683835aba4746
tv=1d952420fba87f3c6dee4f240de0f1a0fbc790e3
download chronos amazon/chronos-3-mini "$cv"
download timesfm google/timesfm-2.5-200m-pytorch "$tv"
export HF_HUB_OFFLINE=1
for arm in naive regression regression-event chronos chronos-event timesfm timesfm-event; do
  case "$arm" in
    chronos*) args=(--snapshot "$work/chronos-model"); export MODEL_REVISION=$cv ;;
    timesfm*) args=(--snapshot "$work/timesfm-model"); export MODEL_REVISION=$tv ;;
    *) args=(); unset MODEL_REVISION ;;
  esac
  "$py" bench.py "$arm" "${args[@]}" > "$work/$arm.json.tmp"
  mv "$work/$arm.json.tmp" "$work/$arm.json"
done
"$py" summarize.py "$work"
