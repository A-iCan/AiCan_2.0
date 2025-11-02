#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
#!/usr/bin/env bash
set -Eeuo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-python3}"
if [[ ! -x "$DIR/.venv/bin/python" ]]; then
  "$PY" -m venv "$DIR/.venv"
  "$DIR/.venv/bin/pip" -q install --upgrade pip
  "$DIR/.venv/bin/pip" -q install -r "$DIR/requirements.txt"
fi
"$DIR/.venv/bin/python" -m uvicorn main:app --app-dir "$DIR" --host 127.0.0.1 --port "\${PORT:-8787}"
