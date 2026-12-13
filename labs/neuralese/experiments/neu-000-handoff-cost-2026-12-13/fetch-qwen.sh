#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=${1:?Usage: bash fetch-qwen.sh WORK_DIR}
mkdir -p "$work/qwen"
rev=7ae557604adf67be50417f59c2c2f167def9a775
for f in config.json tokenizer.json tokenizer_config.json model.safetensors; do
  if [[ ! -s "$work/qwen/$f" ]]; then
    curl -fsSL --retry 2 --max-time 600 "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/$rev/$f" -o "$work/qwen/$f.tmp"
    mv "$work/qwen/$f.tmp" "$work/qwen/$f"
  fi
done
manifest="$PWD/qwen-sha256.txt"
(cd "$work" && sha256sum -c "$manifest")
