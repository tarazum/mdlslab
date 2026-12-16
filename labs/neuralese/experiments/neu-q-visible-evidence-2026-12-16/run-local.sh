#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
model_id=$1
case "$model_id" in
 qwen35-9b) file=../neuralese-q9/model.gguf; sha=d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43;;
 ministral3-3b) file=ministral.gguf; sha=9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8;;
 *) exit 2;;
esac
source ../neuralese-real/pins.env
printf '%s  %s\n' "$sha" "$file" "$LLAMA_SHA256" "../neuralese-real/$LLAMA_ASSET" | sha256sum -c
python -B check.py
export LOCAL_LLAMA_KEY
LOCAL_LLAMA_KEY=$(python -c 'import secrets;print(secrets.token_hex(24))')
keyfile=$(mktemp); printf '%s\n' "$LOCAL_LLAMA_KEY" > "$keyfile"
port=$(python -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
../neuralese-real/bin/llama-b13171/llama-server --model "$file" --alias "$model_id" --host 127.0.0.1 --port "$port" --api-key-file "$keyfile" --threads 6 --threads-batch 6 --ctx-size 2048 --parallel 1 --n-gpu-layers 0 --reasoning off --chat-template-kwargs '{"enable_thinking":false}' > "server-$model_id.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -f "$keyfile"' EXIT
for i in $(seq 1 90); do
 kill -0 "$pid"
 if curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null 2>&1; then break; fi
 sleep 1
done
curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null
timeout 850 python -B bench.py run "http://127.0.0.1:$port" "$model_id"
grep -E '^(VmRSS|VmHWM):' "/proc/$pid/status" > "resources-$model_id.txt"
