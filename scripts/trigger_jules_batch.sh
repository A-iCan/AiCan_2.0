#!/bin/bash
# Trigger Jules MergeProof workflow via repository dispatch
# Usage: ./trigger_jules_batch.sh [source_name]

set -e

REPO="teano-uTTu-9788/AiCan_2.0"
EVENT_TYPE="jules-backlog-run"
SOURCE="${1:-manual}"

# Check for GitHub token
if [ -z "$GITHUB_TOKEN" ]; then
  echo "❌ Error: GITHUB_TOKEN environment variable not set"
  echo "Set it with: export GITHUB_TOKEN=your_token_here"
  exit 1
fi

# Check backlog exists
if [ ! -f "automation/hypotheses/queue.jsonl" ]; then
  echo "❌ Error: Backlog file not found: automation/hypotheses/queue.jsonl"
  exit 1
fi

# Count hypotheses
HYPOTHESIS_COUNT=$(wc -l < automation/hypotheses/queue.jsonl)
echo "📊 Backlog contains ${HYPOTHESIS_COUNT} hypotheses"

if [ "$HYPOTHESIS_COUNT" -eq 0 ]; then
  echo "⚠️  Backlog is empty, nothing to trigger"
  exit 0
fi

# Trigger repository dispatch
echo "🚀 Triggering Jules MergeProof workflow..."
echo "   Repository: ${REPO}"
echo "   Event type: ${EVENT_TYPE}"
echo "   Source: ${SOURCE}"

RESPONSE=$(curl -s -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  "https://api.github.com/repos/${REPO}/dispatches" \
  -d "{\"event_type\":\"${EVENT_TYPE}\",\"client_payload\":{\"source\":\"${SOURCE}\",\"hypothesis_count\":${HYPOTHESIS_COUNT}}}")

# Check if response is empty (success) or contains error
if [ -z "$RESPONSE" ]; then
  echo "✅ Repository dispatch event sent successfully"
  echo ""
  echo "Monitor the workflow at:"
  echo "https://github.com/${REPO}/actions/workflows/jules-mergeproof.yml"
else
  echo "❌ Error response:"
  echo "$RESPONSE"
  exit 1
fi
