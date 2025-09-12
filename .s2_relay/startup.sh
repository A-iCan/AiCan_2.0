#!/usr/bin/env bash
# S² Relay Service Startup Script
set -Eeuo pipefail

RELAY_DIR="/Users/nguythe/AiCan_2.0/.s2_relay"
export AICAN_RELAY_TOKEN="super-secret-token"
export REPO_ROOT="/Users/nguythe/AiCan_2.0"

cd "$RELAY_DIR"
source "$RELAY_DIR/venv/bin/activate"
exec python -m uvicorn relay:app --host 127.0.0.1 --port 5678