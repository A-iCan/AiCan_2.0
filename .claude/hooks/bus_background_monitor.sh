#!/usr/bin/env bash
# Bus Background Monitor - Passive monitoring (PostToolUse hook)
# Runs after each tool execution to update Team Bus coordination status
# Per SOP v22.2.3 - H0M Protocol (Human-Orchestrated)

set -euo pipefail

MONITOR_NAME="Bus Background Monitor"
REGISTRY_FILE="/tmp/team_bus_agent_registry.json"

# Only run if background monitoring is enabled (non-blocking)
if [[ "${BUS_MONITOR_ENABLED:-false}" != "true" ]]; then
  exit 0  # Silently exit if not enabled
fi

echo "[$(date -u +%H:%M:%SZ)] $MONITOR_NAME: Posting heartbeat..." >&2

# Create registry if it doesn't exist
if [[ ! -f "$REGISTRY_FILE" ]]; then
  mkdir -p "$(dirname "$REGISTRY_FILE")"
  cat > "$REGISTRY_FILE" <<'JSON'
{
  "timestamp": "2025-11-03T00:34:00Z",
  "agents": {},
  "monitoring": {
    "active": true,
    "mode": "background_passive"
  }
}
JSON
fi

# Try to post heartbeat to Team Bus (non-blocking)
{
  gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 --body "🫀 Agent heartbeat: $(whoami) $(date -u +%Y-%m-%dT%H:%M:%SZ)" 2>/dev/null || true
} &

exit 0  # Always succeed (non-blocking)
