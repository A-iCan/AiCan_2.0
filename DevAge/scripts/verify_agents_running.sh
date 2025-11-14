#!/bin/bash
# Verify Agent Runtime State - Truthful Status Generation
# [A]iCan Dev Scientific Method - Zero Hallucination Protocol

set -euo pipefail

echo "============================================================"
echo "AGENT RUNTIME VERIFICATION"
echo "============================================================"
echo ""

# Check for running Python processes related to agents
PYTHON_AGENTS=$(ps aux | grep -E "(python.*agent|python.*aican|python.*deploy)" | grep -v grep || true)
PYTHON_COUNT=$(echo "$PYTHON_AGENTS" | wc -l | tr -d ' ')
if [ -z "$PYTHON_AGENTS" ] || [ "$PYTHON_COUNT" = "0" ]; then
    PYTHON_COUNT=0
fi

echo "Python Agent Processes: $PYTHON_COUNT"
if [ "$PYTHON_COUNT" -gt 0 ]; then
    echo "$PYTHON_AGENTS" | head -10
else
    echo "  ⚠️  NO AGENT PROCESSES RUNNING"
fi
echo ""

# Check for Node.js processes (API server)
NODE_AGENTS=$(ps aux | grep -E "(node.*api|node.*server)" | grep -v grep || true)
NODE_COUNT=$(echo "$NODE_AGENTS" | wc -l | tr -d ' ')
if [ -z "$NODE_AGENTS" ] || [ "$NODE_COUNT" = "0" ]; then
    NODE_COUNT=0
fi

echo "Node.js API Processes: $NODE_COUNT"
if [ "$NODE_COUNT" -gt 0 ]; then
    echo "$NODE_AGENTS" | head -5
else
    echo "  ⚠️  NO API PROCESSES RUNNING"
fi
echo ""

# Generate truthful status JSON
STATUS_JSON=$(cat <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "verification_method": "ps_aux",
  "python_agents": $PYTHON_COUNT,
  "node_agents": $NODE_COUNT,
  "total_agents": $((PYTHON_COUNT + NODE_COUNT)),
  "status": "$([ $((PYTHON_COUNT + NODE_COUNT)) -gt 0 ] && echo "OPERATIONAL" || echo "NON_OPERATIONAL")"
}
EOF
)

echo "$STATUS_JSON" | jq '.' > data/verified_runtime_status.json
echo "Status saved to: data/verified_runtime_status.json"
echo ""
echo "============================================================"
echo "VERIFICATION COMPLETE"
echo "============================================================"

