#!/bin/bash
# Jules Fan-Out Dispatcher - 21 Phase 3 Tasks
# Correlation: cursor-2-fanout-1762264656
# SOP v23.0 Compliance

API_KEY="AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
REPO_URL="https://github.com/teano-uTTu-9788/AiCan_2.0"
BASE_BRANCH="main"
TASKS_FILE="automation_backlog.json"

echo "=== JULES FAN-OUT DISPATCHER ==="
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Repo: $REPO_URL"
echo "Branch: $BASE_BRANCH"
echo ""

# Read tasks from backlog
mapfile -t TASKS < <(jq -r '.[]' "$TASKS_FILE")
TOTAL_TASKS=${#TASKS[@]}

echo "Total tasks: $TOTAL_TASKS"
echo ""

# Dispatch each task
SESSION_IDS=()
for i in "${!TASKS[@]}"; do
  TASK_NUM=$((i + 1))
  TASK_DESC="${TASKS[$i]}"
  
  echo "[$TASK_NUM/$TOTAL_TASKS] Dispatching: ${TASK_DESC:0:80}..."
  
  # Create Jules session
  RESPONSE=$(curl -s -X POST \
    "https://jules.googleapis.com/v1alpha/sessions" \
    -H "X-Goog-Api-Key: $API_KEY" \
    -H "Content-Type: application/json" \
    -d "{
      \"github\": {
        \"repositoryUrl\": \"$REPO_URL\",
        \"baseBranch\": \"$BASE_BRANCH\"
      },
      \"userMessage\": \"Phase 3 Task ${TASK_NUM}: ${TASK_DESC}\"
    }")
  
  # Extract session ID
  SESSION_ID=$(echo "$RESPONSE" | jq -r '.name // empty' | sed 's/sessions\///')
  
  if [ -n "$SESSION_ID" ]; then
    echo "  ✅ Session created: $SESSION_ID"
    SESSION_IDS+=("$SESSION_ID")
  else
    echo "  ❌ Failed to create session"
    echo "  Response: $RESPONSE" | head -c 200
  fi
  
  # Small delay to avoid rate limiting
  sleep 0.5
done

echo ""
echo "=== DISPATCH COMPLETE ==="
echo "Sessions created: ${#SESSION_IDS[@]}/$TOTAL_TASKS"
echo ""
echo "Session IDs:"
printf '%s\n' "${SESSION_IDS[@]}"
echo ""
echo "Save to file..."
printf '%s\n' "${SESSION_IDS[@]}" > jules_session_ids.txt
echo "✅ Saved to jules_session_ids.txt"
