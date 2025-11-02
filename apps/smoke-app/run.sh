#!/usr/bin/env bash
set -Eeuo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-python3}"

if [[ ! -x "$DIR/.venv/bin/python" ]]; then
  echo "Setting up virtual environment..."
  "$PY" -m venv "$DIR/.venv"
  "$DIR/.venv/bin/pip" -q install --upgrade pip
  "$DIR/.venv/bin/pip" -q install -r "$DIR/requirements.txt"
fi

echo "Starting AiCan Smoke Test API on port ${PORT:-8787}"
"$DIR/.venv/bin/python" -m uvicorn main:app --app-dir "$DIR" --host 127.0.0.1 --port "${PORT:-8787}"