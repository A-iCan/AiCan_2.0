#!/usr/bin/env bash
set -euo pipefail

PANE="${PANE:-P1}"
PROJ_ROOT="${PROJ_ROOT:-/Users/nguythe/DevAge}"

echo "[$PANE] Orienting session..."
cd "$PROJ_ROOT"

export PYTHONPATH="$PROJ_ROOT/s23g"
echo "[$PANE] PROJ_ROOT=$PROJ_ROOT"
echo "[$PANE] PYTHONPATH=$PYTHONPATH"

RECEIPT="$PROJ_ROOT/SESSION_${PANE}.json"
python3 -c "
import json, os, platform
data = {
  'pane': os.getenv('PANE', 'P1'),
  'proj_root': os.getenv('PROJ_ROOT', '/Users/nguythe/DevAge'),
  'pythonpath': os.getenv('PYTHONPATH', ''),
  'cwd': os.getcwd(),
  'shell': os.getenv('SHELL', ''),
  'hostname': platform.node()
}
with open('$RECEIPT', 'w') as f:
    json.dump(data, f, indent=2)
print(f\"[$PANE] Receipt → $RECEIPT\")
"
