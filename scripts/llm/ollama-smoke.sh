#!/usr/bin/env bash
set -euo pipefail
if ! command -v ollama >/dev/null 2>&1; then
  echo "Install Ollama: brew install --cask ollama"; exit 1
fi
open -a Ollama >/dev/null 2>&1 || true
sleep 2
MODEL="${OLLAMA_MODEL:-llama3}"
ollama pull "$MODEL" >/dev/null || true
curl -sS http://127.0.0.1:11434/api/generate \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"prompt\":\"Say hello from Llama.\",\"stream\":false}" \
| /usr/bin/python3 - <<'PY'
import sys,json; print(json.load(sys.stdin).get("response","(no response)"))
PY
