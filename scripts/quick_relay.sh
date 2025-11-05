#!/usr/bin/env bash
# Quick One-Shot: ACK → EXECUTE → STATUS
# Minimal script for immediate execution
# Usage: ./quick_relay.sh "Your task description" "echo hello"

set -euo pipefail

TASK="${1:-Test coordination cycle}"
CMDS="${2:-echo 'Hello from zero-relay coordination'}"

export OWNER="${OWNER:-teano-uTTu-9788}"
export REPO="${REPO:-AiCan_2.0}"
export ISSUE="${ISSUE:-216}"
export BRANCH="${BRANCH:-main}"
export WORKFLOW_COORD="${WORKFLOW_COORD:-coordination-dispatch.yml}"
export CORRELATION_ID="cg-$(date -u +%Y%m%dT%H%M%SZ)-$RANDOM"

echo "🚀 Quick Relay: $TASK"

# ACK
gh api -X POST -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/issues/$ISSUE/comments" \
  -f body="\`\`\`bus
{\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"from\":\"chatgpt_creative_lead\",\"to\":[\"master_orchestrator\",\"all_agents\"],\"priority\":\"P1\",\"sop\":\"v24.1\",\"type\":\"ACK\",\"correlation_id\":\"$CORRELATION_ID\",\"intent\":{\"action\":\"begin_execution_cycle\",\"protocol\":\"communicate-coordinate-collaborate\"},\"verification\":{\"mvg_timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"freshness_seconds\":0}}
\`\`\`"

# EXECUTE via repository_dispatch
gh api -X POST -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/dispatches" \
  -f event_type="cg-relay" \
  -f client_payload="$(jq -n --arg cid "$CORRELATION_ID" '{correlation_id:$cid,directive:"run_coordinator",source:"cg"}')"

# EXECUTE via workflow_dispatch
gh workflow run "$WORKFLOW_COORD" --ref "$BRANCH" \
  -f correlation_id="$CORRELATION_ID" \
  -f mode="standard"

# STATUS
gh api -X POST -H "Accept: application/vnd.github+json" \
  "/repos/$OWNER/$REPO/issues/$ISSUE/comments" \
  -f body="\`\`\`bus
{\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"from\":\"chatgpt_creative_lead\",\"to\":[\"master_orchestrator\",\"all_agents\"],\"priority\":\"P1\",\"sop\":\"v24.1\",\"type\":\"STATUS\",\"correlation_id\":\"$CORRELATION_ID\",\"status\":{\"coordination_dispatch\":\"triggered\"},\"verification\":{\"mvg_timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"freshness_seconds\":0}}
\`\`\`"

echo "✅ Complete! Correlation ID: $CORRELATION_ID"
echo "🔍 Monitor: gh run watch"
