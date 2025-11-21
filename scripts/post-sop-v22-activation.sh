#!/usr/bin/env bash
# Post SOP v22 activation coordination message to the bus
# This script creates a coordination message announcing the activation of SOP v22

set -euo pipefail

# Configuration
BUS_FILE="${BUS_FILE:-DevAge/bus/message_bus.jsonl}"
CORRELATION_ID="${CORRELATION_ID:-sop-v22-p0-activation}"

# Ensure bus directory exists
mkdir -p "$(dirname "$BUS_FILE")"

# Create timestamp
TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# Create coordination message
COORDINATION_MESSAGE=$(cat <<EOF
{
  "from": "GH",
  "to": "ALL",
  "type": "COORDINATION",
  "sop": "v22.0",
  "priority": "P0",
  "correlation_id": "$CORRELATION_ID",
  "ts": "$TIMESTAMP",
  "stream": "coordination",
  "payload": {
    "directive": "SOP v22 Protocol Activated",
    "initiatives": [
      {
        "track": 1,
        "name": "Master Orchestrator Activation",
        "lead": "CC",
        "framework": "LangGraph",
        "timeline": "Week 2",
        "status": "initiated"
      },
      {
        "track": 2,
        "name": "Google Search Tool Remediation",
        "lead": "CU",
        "objective": "Fix FailedParseError",
        "timeline": "Week 1",
        "status": "initiated"
      }
    ],
    "documentation": {
      "protocol": "docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md",
      "initiatives": "docs/SOP_V22_P0_INITIATIVES.md",
      "compatibility": "docs/SOP_V22_COMPATIBILITY_MAP.md",
      "activation_guide": "docs/SOP_V22_ACTIVATION_GUIDE.md"
    },
    "quality_gates": {
      "p0_security": "enforced",
      "p1_performance": "enforced",
      "p2_quality": "enforced"
    },
    "next_steps": [
      "Create GitHub issue for P0 initiatives tracking",
      "Begin Track 2: Google Search Tool RCA (Week 1)",
      "Begin Track 1: Master Orchestrator setup (Week 2)",
      "Set up Student Pack observability platform",
      "Configure secrets management (Doppler or equivalent)"
    ]
  }
}
EOF
)

# Validate JSON before appending
if ! echo "$COORDINATION_MESSAGE" | jq empty 2>/dev/null; then
  echo "ERROR: Invalid JSON in coordination message"
  exit 1
fi

# Atomically append to bus (SOP v14 compliant)
# Using advisory file locking for atomic writes
{
  flock -x 200
  echo "$COORDINATION_MESSAGE" >> "$BUS_FILE"
} 200>"$BUS_FILE.lock"

echo "✅ SOP v22 activation coordination message posted to bus"
echo "   Correlation ID: $CORRELATION_ID"
echo "   Timestamp: $TIMESTAMP"
echo "   Bus file: $BUS_FILE"
echo ""
echo "Message content:"
echo "$COORDINATION_MESSAGE" | jq .
