#!/usr/bin/env bash
# Burst Task Launcher - Execute multiple agent tasks with ACK → EXECUTE → STATUS
# Consumes remaining subscription capacity with full bus discipline
# SOP v24.1 compliant

set -euo pipefail

# ==== Configuration ====
export OWNER="${OWNER:-teano-uTTu-9788}"
export REPO="${REPO:-AiCan_2.0}"
export ISSUE="${ISSUE:-216}"
export WORKFLOW_AGENT="${WORKFLOW_AGENT:-agent-executor.yml}"
export BRANCH="${BRANCH:-main}"

# Input file with tasks (one JSON object per line)
TASKS_FILE="${1:-tasks.txt}"

if [ ! -f "$TASKS_FILE" ]; then
  echo "❌ Error: Tasks file not found: $TASKS_FILE"
  echo ""
  echo "Usage: $0 <tasks_file>"
  echo ""
  echo "Tasks file format (one JSON per line):"
  echo '  {"task_description":"Refactor: extract utils","bash_commands":"python scripts/refactor.py"}'
  echo '  {"task_description":"Test: add integration tests","bash_commands":"pytest tests/integration/"}'
  echo ""
  exit 1
fi

# Validate GitHub CLI is authenticated
if ! gh auth status >/dev/null 2>&1; then
  echo "❌ GitHub CLI not authenticated. Run: gh auth login"
  exit 1
fi

echo "🚀 Burst Task Launcher"
echo "   Owner/Repo: $OWNER/$REPO"
echo "   Tasks file: $TASKS_FILE"
echo "   Issue: #$ISSUE"
echo ""

# Count tasks
TASK_COUNT=$(wc -l < "$TASKS_FILE")
echo "📋 Found $TASK_COUNT tasks to execute"
echo ""

# Confirm execution
read -p "⚠️  This will trigger $TASK_COUNT workflow runs. Continue? [y/N] " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
  echo "❌ Aborted by user"
  exit 1
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Starting burst execution..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Process each task
i=0
SUCCESSFUL=0
FAILED=0

while IFS= read -r line; do
  i=$((i+1))
  
  # Parse task JSON
  TASK_DESC=$(echo "$line" | jq -r '.task_description // "No description"')
  BASH_CMDS=$(echo "$line" | jq -r '.bash_commands // "echo No commands"')
  ISSUE_NUM=$(echo "$line" | jq -r '.issue_number // env.ISSUE')
  
  # Generate correlation ID
  CID="cg-jules-$(date -u +%Y%m%dT%H%M%SZ)-$i"
  
  echo "[$i/$TASK_COUNT] $TASK_DESC"
  echo "   Correlation ID: $CID"
  
  # Step 1: ACK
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
  "correlation_id": "$CID",
  "intent": {
    "action": "agent_executor",
    "task": "$TASK_DESC"
  },
  "verification": {
    "mvg_timestamp": "$ACK_TIMESTAMP",
    "freshness_seconds": 0
  }
}
\`\`\`
EOF
)
  
  if gh api -X POST -H "Accept: application/vnd.github+json" \
    "/repos/$OWNER/$REPO/issues/$ISSUE_NUM/comments" \
    -f body="$ACK_BODY" >/dev/null 2>&1; then
    echo "   ✅ ACK posted"
  else
    echo "   ❌ ACK failed"
    FAILED=$((FAILED+1))
    continue
  fi
  
  # Step 2: EXECUTE via workflow_dispatch
  if gh workflow run "$WORKFLOW_AGENT" --ref "$BRANCH" \
    -f correlation_id="$CID" \
    -f task_description="$TASK_DESC" \
    -f bash_commands="$BASH_CMDS" \
    -f issue_number="$ISSUE_NUM" >/dev/null 2>&1; then
    echo "   ✅ Workflow dispatched"
  else
    echo "   ❌ Workflow dispatch failed"
    FAILED=$((FAILED+1))
    continue
  fi
  
  # Step 3: STATUS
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
  "correlation_id": "$CID",
  "status": {
    "agent_executor": "queued",
    "workflow_run_id": "pending"
  },
  "verification": {
    "mvg_timestamp": "$STATUS_TIMESTAMP",
    "freshness_seconds": 0
  }
}
\`\`\`
EOF
)
  
  if gh api -X POST -H "Accept: application/vnd.github+json" \
    "/repos/$OWNER/$REPO/issues/$ISSUE_NUM/comments" \
    -f body="$STATUS_BODY" >/dev/null 2>&1; then
    echo "   ✅ STATUS posted"
    SUCCESSFUL=$((SUCCESSFUL+1))
  else
    echo "   ⚠️  STATUS post failed (workflow still queued)"
    SUCCESSFUL=$((SUCCESSFUL+1))  # Count as success since workflow was dispatched
  fi
  
  echo ""
  
  # Small delay to avoid rate limiting
  sleep 1
done < "$TASKS_FILE"

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Burst execution complete"
echo ""
echo "📊 Results:"
echo "   Total tasks: $TASK_COUNT"
echo "   Successful: $SUCCESSFUL"
echo "   Failed: $FAILED"
echo ""
echo "🔍 Monitor execution:"
echo "   gh run list --limit 20"
echo "   gh run watch"
echo ""
echo "📋 View bus messages:"
echo "   https://github.com/$OWNER/$REPO/issues/$ISSUE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
