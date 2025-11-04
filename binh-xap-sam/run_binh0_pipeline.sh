#!/bin/bash

# Binh Xap Sam Phase 0 Jules API Dispatcher
# Dispatches 20 parallel validation tasks via Jules API

export JULES_API_KEY="${JULES_API_KEY}"

SOURCE_REPO_NAME="sources/github/teano-uTTu-9788/AiCan_2.0"
BACKLOG_FILE="automation_backlog.json"

echo "=== BINH XAP SAM PHASE 0 PARALLEL EXECUTION ==="
echo "Timestamp: $(date)"
echo "Tasks: 20 (game engine, optimization, testing, gates, analysis)"
echo ""

if [ -z "$JULES_API_KEY" ]; then
    echo "Error: JULES_API_KEY not set"
    exit 1
fi

if [ ! -f "$BACKLOG_FILE" ]; then
    echo "Error: $BACKLOG_FILE not found"
    exit 1
fi

echo "Starting automated backlog execution..."
echo "Reading tasks from $BACKLOG_FILE"
echo "Target repository: $SOURCE_REPO_NAME"
echo ""

# Loop through each task in the JSON array using `jq`
jq -r '.[]' "$BACKLOG_FILE" | while read -r task_prompt; do
    echo "--------------------------------"
    echo "Dispatching task to Jules:"
    echo "Task: $task_prompt"

    # Use `jq` to safely build the JSON payload
    json_payload=$(jq -n \
                    --arg prompt "$task_prompt" \
                    --arg source "main" \
                    --arg sourceName "$SOURCE_REPO_NAME" \
                    --arg automationMode "AUTO_CREATE_PR" \
                    '{
                        "prompt": $prompt,
                        "title": $prompt,
                        "sourceContext": {
                            "source": $sourceName,
                            "githubRepoContext": {
                                "startingBranch": $source
                            }
                        },
                        "automationMode": $automationMode
                    }')

    # Call the Jules API to create a new session
    response=$(curl -s -X POST "https://jules.googleapis.com/v1alpha/sessions" \
         -H "Content-Type: application/json" \
         -H "X-Goog-Api-Key: $JULES_API_KEY" \
         -d "$json_payload")

    session_name=$(echo "$response" | jq -r .name)

    if [ "$session_name" != "null" ] && [ -n "$session_name" ]; then
        echo "✅ Successfully created session: $session_name"
        echo "Jules is now working on this task asynchronously."
    else
        echo "❌ Failed to create session"
        echo "Response: $response"
    fi

    # Respect rate limits: 5-second delay between dispatches
    sleep 5

done

echo ""
echo "All backlog tasks have been dispatched to Jules."
echo "Monitor https://julius.google.com for progress and review incoming Pull Requests."
echo ""
echo "Estimated completion: 10-30 minutes"
