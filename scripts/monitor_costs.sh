#!/usr/bin/env bash
# Usage: ./scripts/monitor_costs.sh <correlation_id>
set -euo pipefail
CORRELATION_ID=${1:-unknown}
REPO="teano-uTTu-9788/AiCan_2.0"
DAYS=7
# Estimated cost per runner-minute (configurable)
COST_PER_MIN_USD=${COST_PER_MIN_USD:-0.008} # example $0.008 per minute

# Gather runs from the last $DAYS days
# Requires gh CLI authenticated via GITHUB_TOKEN
since_date=$(date -u -d "${DAYS} days ago" +%Y-%m-%dT%H:%M:%SZ || date -u -v-${DAYS}d +%Y-%m-%dT%H:%M:%SZ)

# Use gh api to list workflow runs; fallback to gh run list if api not available
runs_json=$(gh api -H "Accept: application/vnd.github+json" "/repos/${REPO}/actions/runs?per_page=100" || gh run list --limit 100 --json databaseId,name,status,conclusion,durationInSeconds,createdAt)

# Parse with jq if available
if command -v jq >/dev/null 2>&1; then
  # Try to handle both formats
  total_seconds=0
  runs_count=0
  echo "$runs_json" | jq -r '.workflow_runs? // .[] | select(.created_at >= "'"$since_date"'") | .duration_in_seconds // .run_duration_ms / 1000 // 0' | while read -r d; do
    if [ -n "$d" ] && [ "$d" != "null" ]; then
      total_seconds=$(( total_seconds + d ))
      runs_count=$(( runs_count + 1 ))
    fi
  done
  # If parsing above failed, fall back to estimating via gh run list output
  if [ "$runs_count" -eq 0 ]; then
    # Try gh run list JSON
    runs_count=$(echo "$runs_json" | jq '. | length')
    total_seconds=$(echo "$runs_json" | jq '[.[] | .durationInSeconds // 0] | add')
  fi
else
  # No jq: dumb estimate using grep for "duration"
  total_seconds=$(echo "$runs_json" | grep -Eo '"durationInSeconds"[[:space:]]*:[[:space:]]*[0-9]+' | grep -Eo '[0-9]+' | awk '{s += $1} END {print s+0}')
  runs_count=$(echo "$runs_json" | grep -c 'workflow_runs\|databaseId' || true)
fi

# Ensure numeric values
total_seconds=${total_seconds:-0}
runs_count=${runs_count:-0}

total_minutes=$(( (total_seconds + 59) / 60 ))
estimated_cost=$(awk -v m="$total_minutes" -v r="$COST_PER_MIN_USD" 'BEGIN {printf "%.4f", m * r }')

timestamp=$(date -u +%Y-%m-%dT%H:%M:%SZ)
json=$(jq -n --arg correlation_id "$CORRELATION_ID" --arg repo "$REPO" --arg timestamp "$timestamp" --arg runs_analyzed "${runs_count}" --arg total_minutes "${total_minutes}" --arg est_cost "$estimated_cost" '{correlation_id:$correlation_id, timestamp:$timestamp, repo:$repo, runs_analyzed:($runs_analyzed|tonumber), total_minutes:($total_minutes|tonumber), total_estimated_cost_usd:($est_cost|tonumber), note:"Estimated. Configure COST_PER_MIN_USD env var to adjust."}')

echo "$json"
