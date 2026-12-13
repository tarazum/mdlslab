#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=${1:-"$PWD/.run"}
mkdir -p "$work/jc" "$work/model" "$work/results"
work=$(cd "$work" && pwd)
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 HF_HUB_DISABLE_TELEMETRY=1
if [[ ! -x "$work/venv/bin/python" ]]; then python3 -m venv "$work/venv"; fi
py="$work/venv/bin/python"
"$py" -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.9.1+cpu'
"$py" -m pip install -r requirements.txt
"$py" -m pip check
download() {
  if [[ ! -s "$2" ]]; then
    curl --fail --silent --show-error --location --retry 2 --max-time 180 "$1" -o "$2.tmp"
    mv "$2.tmp" "$2"
  fi
}
for month in 20250{3,4,5,6,7,8,9}; do
  download "https://s3.amazonaws.com/tripdata/JC-$month-citibike-tripdata.csv.zip" "$work/jc/$month.zip"
done
rev=5cb6b99d5bc3d8c2817dd54045e683835aba4746
for f in config.json model.safetensors; do
  download "https://huggingface.co/amazon/chronos-3-mini/resolve/$rev/$f" "$work/model/$f"
done
export HF_HUB_OFFLINE=1
CITI_DATA="$work/jc" "$py" -B -m unittest -v test_citi
for arm in weekly regression regression-holiday chronos chronos-holiday; do
  "$py" citi.py "$arm" --data "$work/jc" --snapshot "$work/model" --output "$work/results/$arm.json"
done
"$py" summarize.py "$work/results"
