#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ../neuralese-real/pins.env
printf '%s  %s\n' "$LLAMA_SHA256" "../neuralese-real/$LLAMA_ASSET" | sha256sum -c
echo 'd784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43  model.gguf' | sha256sum -c
python -B q9.py test
export LOCAL_LLAMA_KEY
LOCAL_LLAMA_KEY=$(python -c 'import secrets;print(secrets.token_hex(24))')
keyfile=$(mktemp); printf '%s\n' "$LOCAL_LLAMA_KEY" > "$keyfile"
port=$(python -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
../neuralese-real/bin/llama-b13171/llama-server --model model.gguf --alias qwen35-9b-q4km --host 127.0.0.1 --port "$port" --api-key-file "$keyfile" --threads 6 --threads-batch 6 --ctx-size 2048 --parallel 1 --n-gpu-layers 0 --reasoning off --chat-template-kwargs '{"enable_thinking":false}' > server.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -f "$keyfile"' EXIT
for i in $(seq 1 100); do
 kill -0 "$pid"
 if curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null 2>&1; then break; fi
 sleep 1
done
curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null
display_rss() { grep -E '^(VmRSS|VmHWM):' "/proc/$pid/status"; }
display_rss > resources.txt
timeout 1080 python -B q9.py run "http://127.0.0.1:$port"
display_rss >> resources.txt
python -B q9.py report > results.json
