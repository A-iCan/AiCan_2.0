#!/usr/bin/env bash
set -euo pipefail

# CloudEvents wrapper for S² Platform
# Converts CloudEvents to S² flow triggers

cloudevent_json="${1:?CloudEvents JSON required}"

# Validate CloudEvents structure
if ! echo "$cloudevent_json" | jq -e '.id and .type and .source and .data' >/dev/null 2>&1; then
    echo "ERROR: Invalid CloudEvents format. Required: id, type, source, data" >&2
    exit 1
fi

# Extract S² relevant data
flow_id=$(echo "$cloudevent_json" | jq -r '.id')
event_type=$(echo "$cloudevent_json" | jq -r '.type')
prompt_data=$(echo "$cloudevent_json" | jq -r '.data.prompt_text // .data')

echo "🔔 Processing CloudEvents trigger:"
echo "   ID: $flow_id"
echo "   Type: $event_type"
echo "   Data: ${prompt_data:0:100}..."

# Convert to S² webhook call
token=$(cat ~/.aican/relay/.token 2>/dev/null || echo "missing-token")

curl -X POST http://localhost:5678/api/v1/flows/start \
    -H "X-AICAN-TOKEN: $token" \
    -H "Content-Type: application/json" \
    -d "{\"prompt_text\":\"$prompt_data\",\"app_name\":\"cloudevents-$flow_id\"}" \
    || {
    echo "ERROR: Failed to trigger S² flow from CloudEvents" >&2
    exit 2
}
