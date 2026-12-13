#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-"$PWD/.run"}
mkdir -p "$work/model"
work=$(cd "$work" && pwd)
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 HF_HUB_DISABLE_TELEMETRY=1
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -x "$work/venv/bin/python" ]]; then python3 -m venv "$work/venv"; fi
py="$work/venv/bin/python"
"$py" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
"$py" -m pip install -r requirements.txt
"$py" -m pip check
"$py" -B -m unittest -v test_neu
rev=12fd25f77366fa6b3b4b768ec3050bf629380bac
(
  flock -n 9
  cd "$work"
  for f in config.json tokenizer.json tokenizer_config.json special_tokens_map.json model.safetensors; do
    if [[ ! -s "model/$f" ]]; then
      curl -fLsS --retry 2 --max-time 300 "https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/$rev/$f" -o "model/$f.tmp"
      mv "model/$f.tmp" "model/$f"
    fi
  done
  sha256sum -c "$OLDPWD/model-sha256.txt"
) 9>"$work/download.lock"
export HF_HUB_OFFLINE=1
for f in mcq copy; do
  for a in send text cache swap empty; do
    "$py" smoke.py "$a" --fixture "$f" --model "$work/model" --work "$work/$f"
    if [[ "$a" == text ]]; then
      mkdir -p "$work/$f/text-baseline-only"
      mv "$work/$f/packets/"*.txt "$work/$f/text-baseline-only/"
    fi
  done
  "$py" summarize.py "$work/$f" > "$work/$f-results.json"
done
