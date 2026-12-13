#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=${1:?Usage: bash run.sh NEW_OR_EXISTING_WORK_DIR}
mkdir -p "$work"
work=$(cd "$work" && pwd)
if [[ ! -x "$work/venv/bin/python" ]]; then python3 -m venv "$work/venv"; fi
py="$work/venv/bin/python"
"$py" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
"$py" -m pip install -r requirements.txt
"$py" -m pip check
get_model() (
  name=$1; rev=$2; dir=$3; manifest=$4
  cd "$work"
  flock 9
  mkdir -p "$dir"
  for f in config.json tokenizer.json tokenizer_config.json special_tokens_map.json model.safetensors; do
    if [[ ! -s "$dir/$f" ]]; then
      curl -fsSL --retry 2 --max-time 300 "https://huggingface.co/HuggingFaceTB/$name/resolve/$rev/$f" -o "$dir/$f.tmp"
      mv "$dir/$f.tmp" "$dir/$f"
    fi
  done
  sha256sum -c "$OLDPWD/$manifest"
) 9>"$work/download.lock"
get_model SmolLM2-135M 93efa2f097d58c2a74874c7e644dbc9b0cee75a2 writer-model writer-sha256.txt
get_model SmolLM2-135M-Instruct 12fd25f77366fa6b3b4b768ec3050bf629380bac model bridge-sha256.txt
bash run-local.sh "$py" "$work/writer-model" "$work/model" "$work/measurement"
