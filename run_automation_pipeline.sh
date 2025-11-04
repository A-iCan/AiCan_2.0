#!/bin/bash

# run_automation_pipeline.sh
#
# This script orchestrates the Jules autonomous agent to clear a backlog.
# It reads a JSON file of tasks and programmatically creates a new Jules
# session for each task, instructing it to automatically create a pull request.
#
# This requires `jq` to be installed in your CI environment.
# (e.g., `apt-get install jq`)

# --- CONFIGURATION ---

# 1. Get your API Key from https://jules.google.com/settings#api
#    Store this as a secure "Secret" in your CI/CD environment (e.g., GitHub Secrets).
JULES_API_KEY="${JULES_API_KEY}"

# 2. Get your Source Repo name via the Jules API `sources` endpoint.
#    It will look like 'sources/github/your-username/your-repo-name'
SOURCE_REPO_NAME="sources/github/teano-uTTu-9788/AiCan_2.0"

# 3. The backlog file generated in Phase 1.
BACKLOG_FILE="automation_backlog.json"

# --- EXECUTION ---

if [ -z "$JULES_API_KEY" ]; then
    echo "Error: JULES_API_KEY environment variable is not set."
    echo "Please get your API key from: https://jules.google.com/settings#api"
    echo "Then run: export JULES_API_KEY='your-api-key-here'"
    exit 1
fi

if [ ! -f "$BACKLOG_FILE" ]; then
    echo "Error: Backlog file not found at $BACKLOG_FILE"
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
    # This kicks off the asynchronous, autonomous work.
    response=$(curl -s -X POST "https://jules.googleapis.com/v1alpha/sessions" \
         -H "Content-Type: application/json" \
         -H "X-Goog-Api-Key: $JULES_API_KEY" \
         -d "$json_payload")

    session_name=$(echo "$response" | jq -r .name)

    if [ "$session_name" != "null" ] && [ -n "$session_name" ]; then
        echo "✅ Successfully created session: $session_name"
        echo "Jules is now working on this task asynchronously."
    else
        echo "❌ Error: Failed to create Jules session for task."
        echo "Response: $response"
    fi
    
    echo "--------------------------------"
    # Add a sleep to respect API rate limits if necessary
    sleep 5
done

echo ""
echo "All backlog tasks have been dispatched to Jules."
echo "Monitor https://jules.google.com for progress and review incoming Pull Requests."

