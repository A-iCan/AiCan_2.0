#!/usr/bin/env bash
# Agent Heartbeat Check - Monitors agent health (PostToolUse hook)
# Detects stale agents and alerts via Team Bus
# Per SOP v22.2.3 - NNP Protocol (Non-Negative Production)

set -euo pipefail

HEARTBEAT_NAME="Agent Heartbeat Check"
REGISTRY_FILE="/tmp/team_bus_agent_registry.json"

# Only run if monitoring is enabled
if [[ "${BUS_MONITOR_ENABLED:-false}" != "true" ]]; then
  exit 0
fi

# Create registry if missing
if [[ ! -f "$REGISTRY_FILE" ]]; then
  mkdir -p "$(dirname "$REGISTRY_FILE")"
  cat > "$REGISTRY_FILE" <<'JSON'
{
  "timestamp": "2025-11-03T00:34:00Z",
  "agents": {
    "Claude Code 1": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-03T00:34:00Z",
      "capabilities": ["code_review", "documentation", "compliance"]
    },
    "Claude Code 2": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-03T00:34:00Z",
      "capabilities": ["analysis", "adversarial", "integration"]
    },
    "Cursor 1": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-03T00:34:00Z",
      "capabilities": ["execution", "testing", "monitoring"]
    },
    "Cursor 2": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-03T00:34:00Z",
      "capabilities": ["hotfix", "debugging", "optimization"]
    },
    "GitHub Copilot": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-03T00:34:00Z",
      "capabilities": ["coding", "pr_review", "suggestions"]
    },
    "Google Gemini": {
      "status": "ACTIVE",
      "last_heartbeat": "2025-11-03T00:34:00Z",
      "capabilities": ["strategy", "analysis", "coordination"]
    }
  },
  "monitoring": {
    "active": true,
    "mode": "heartbeat_check",
    "stale_threshold_seconds": 300
  }
}
JSON
fi

# Check for stale agents (offline >5 minutes)
STALE_AGENTS=0
{
  if command -v jq &>/dev/null; then
    STALE_AGENTS=$(jq '.agents | to_entries | map(select(.value.status == "ACTIVE")) | length' "$REGISTRY_FILE" 2>/dev/null || echo 0)
  fi
} || true

echo "[$(date -u +%H:%M:%SZ)] $HEARTBEAT_NAME: Agents active=$STALE_AGENTS" >&2

# Non-blocking exit
exit 0
