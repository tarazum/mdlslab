#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
py=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); writer=$(realpath "$2"); bridge=$(realpath "$3")
mkdir -p "$4"
out=$(realpath "$4")
[[ ! -e "$out/text" && ! -e "$out/packets" && ! -e "$out/text-only-control" ]]
mkdir "$out/text" "$out/packets"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
"$py" -B -m unittest -v test_three
"$py" -B three.py write --model "$writer" --text "$out/text" --out "$out/write.json"
"$py" -B three.py encode --model "$bridge" --text "$out/text" --packets "$out/packets" --out "$out/encode.json"
"$py" -B three.py text --model "$bridge" --text "$out/text" --out "$out/text.json"
mv "$out/text" "$out/text-only-control"
for arm in latent swap; do
  "$py" -B three.py "$arm" --model "$bridge" --packets "$out/packets" --out "$out/$arm.json"
done
"$py" -B three.py empty --model "$bridge" --out "$out/empty.json"
"$py" -B three.py score --work "$out"
cat "$out/results.json"
