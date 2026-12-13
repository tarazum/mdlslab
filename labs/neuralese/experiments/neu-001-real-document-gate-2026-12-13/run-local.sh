#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source pins.env
sha256sum -c dataset-sha256.txt
printf '%s  %s\n' "$MODEL_SHA256" "$MODEL_FILE" | sha256sum -c
python -B -m unittest -v test_real
export LOCAL_LLAMA_KEY
LOCAL_LLAMA_KEY=$(python -c 'import secrets;print(secrets.token_hex(24))')
keyfile=$(mktemp)
chmod 600 "$keyfile"
printf '%s\n' "$LOCAL_LLAMA_KEY" > "$keyfile"
port=$(python - <<'PY'
import socket
with socket.socket() as s:
    s.bind(("127.0.0.1",0));print(s.getsockname()[1])
PY
)
server="bin/llama-$LLAMA_TAG/llama-server"
"$server" --model "$MODEL_FILE" --alias qwen3-4b-instruct-2507-q4km --host 127.0.0.1 --port "$port" \
    --api-key-file "$keyfile" --threads 6 --threads-batch 6 --ctx-size 8192 --parallel 1 --n-gpu-layers 0 > server.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -f "$keyfile"' EXIT
for i in $(seq 1 100); do
    kill -0 "$pid"
    if curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null 2>&1; then break; fi
    sleep 1
done
curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null
python -B real.py --endpoint "http://127.0.0.1:$port" --model qwen3-4b-instruct-2507-q4km
