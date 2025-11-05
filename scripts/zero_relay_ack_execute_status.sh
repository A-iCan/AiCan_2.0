#!/usr/bin/env bash
# Zero-Relay ACK → EXECUTE → STATUS Pattern
# Uses GitHub's native APIs: repository_dispatch, workflow_dispatch, issue comments
# SOP v24.1 compliant with correlation_id tracking

set -euo pipefail

# ==== 0) Configuration ====
export OWNER="${OWNER:-teano-uTTu-9788}"
export REPO="${REPO:-AiCan_2.0}"
export ISSUE="${ISSUE:-216}"
export BRANCH="${BRANCH:-main}"
export WORKFLOW_COORD="${WORKFLOW_COORD:-coordination-dispatch.yml}"
export WORKFLOW_AGENT="${WORKFLOW_AGENT:-agent-executor.yml}"
export EVENT_TYPE="${EVENT_TYPE:-cg-relay}"
export CORRELATION_ID="${CORRELATION_ID:-cg-$(date -u +%Y%m%dT%H%M%SZ)-$RANDOM}"

# Validate GitHub CLI is authenticated
if ! gh auth status >/dev/null 2>&1; then
  echo "❌ GitHub CLI not authenticated. Run: gh auth login"
  exit 1
fi

echo "🚀 Zero-Relay ACK → EXECUTE → STATUS"
echo "   Owner/Repo: $OWNER/$REPO"
echo "   Issue: #$ISSUE"
echo "   Correlation ID: $CORRELATION_ID"
echo ""

# ==== 1) ACK on the bus (Issue comment with fenced bus JSON) ====
echo "📝 Step 1/3: Posting ACK to bus (Issue #$ISSUE)..."

ACK_TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
ACK_BODY=$(cat <<EOF
\`\`\`bus
{
  "timestamp": "$ACK_TIMESTAMP",
  "from": "chatgpt_creative_lead",
  "to": ["master_orchestrator", "all_agents"],
  "priority": "P1",
  "sop": "v24.1",
  "type": "ACK",
  "correlation_id": "$CORRELATION_ID",
  "intent": {
    "action": "begin_execution_cycle",
    "protocol": "communicate-coordinate-collaborate"
  },
  "verification": {
    "mvg_timestamp": "$ACK_TIMESTAMP",
    "freshness_seconds": 0
  }
}
\`\`\`
EOF
)

gh api \
  -X POST \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/issues/$ISSUE/comments" \
  -f body="$ACK_BODY"

echo "✅ ACK posted to Issue #$ISSUE"

# ==== 2) EXECUTE (zero-relay via GitHub native APIs) ====
echo ""
echo "🔧 Step 2/3: Triggering workflows..."

# 2a) Repository-level dispatch to cg-relay listener
echo "   - Sending repository_dispatch (event: $EVENT_TYPE)..."
gh api \
  -X POST \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/dispatches" \
  -f event_type="$EVENT_TYPE" \
  -f client_payload="$(jq -n \
    --arg cid "$CORRELATION_ID" \
    '{
      correlation_id: $cid,
      directive: "run_coordinator",
      source: "cg",
      origin: "zero_relay_script",
      requester: "chatgpt_creative_lead",
      action: "coordination-loop",
      ts: (now | strftime("%Y-%m-%dT%H:%M:%SZ"))
    }')"

echo "   ✅ repository_dispatch sent"

# 2b) Kick the coordinator workflow directly via workflow_dispatch
echo "   - Triggering coordination-dispatch.yml directly..."
gh workflow run "$WORKFLOW_COORD" \
  --ref "$BRANCH" \
  -f correlation_id="$CORRELATION_ID" \
  -f mode="standard"

echo "   ✅ workflow_dispatch sent to $WORKFLOW_COORD"

# Optional: wait a few seconds for the workflow to start
sleep 3

# ==== 3) STATUS back to the bus (Issue comment) ====
echo ""
echo "📊 Step 3/3: Posting STATUS to bus..."

STATUS_TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
STATUS_BODY=$(cat <<EOF
\`\`\`bus
{
  "timestamp": "$STATUS_TIMESTAMP",
  "from": "chatgpt_creative_lead",
  "to": ["master_orchestrator", "all_agents"],
  "priority": "P1",
  "sop": "v24.1",
  "type": "STATUS",
  "correlation_id": "$CORRELATION_ID",
  "status": {
    "coordination_dispatch": "triggered",
    "repository_dispatch": "sent",
    "workflow_dispatch": "sent",
    "telemetry": "emitted"
  },
  "verification": {
    "mvg_timestamp": "$STATUS_TIMESTAMP",
    "freshness_seconds": 0
  }
}
\`\`\`
EOF
)

gh api \
  -X POST \
  -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/issues/$ISSUE/comments" \
  -f body="$STATUS_BODY"

echo "✅ STATUS posted to Issue #$ISSUE"

# ==== 4) Summary ====
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ACK → EXECUTE → STATUS cycle complete"
echo ""
echo "📋 Summary:"
echo "   Correlation ID: $CORRELATION_ID"
echo "   Bus messages: 2 (ACK + STATUS)"
echo "   Workflows triggered: 2 (repository_dispatch + workflow_dispatch)"
echo ""
echo "🔍 Monitor execution:"
echo "   - Actions: https://github.com/$OWNER/$REPO/actions"
echo "   - Bus: https://github.com/$OWNER/$REPO/issues/$ISSUE"
echo "   - Workflow: https://github.com/$OWNER/$REPO/actions/workflows/$WORKFLOW_COORD"
echo ""
echo "💡 Watch live: gh run watch"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
