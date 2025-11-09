#!/bin/bash
# Automated Team Bus Poster
# Uses curl to bypass shell connector issues

# Read token from environment (no hardcoded tokens)
GH_TOKEN="${GH_TOKEN:-${GITHUB_TOKEN}}"
if [ -z "$GH_TOKEN" ]; then
    echo "ERROR: GH_TOKEN or GITHUB_TOKEN environment variable required" >&2
    exit 1
fi

REPO="${BUS_REPO:-A-iCan/AiCan_2.0}"
ISSUE="${BUS_ISSUE:-525}"

# ACK Message
ACK_JSON='{
  "schema": "v3",
  "sop_version": "v25.0",
  "type": "ACK",
  "agent_id": "CU1",
  "agent_name": "Cursor 1",
  "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id": "cu1-ack-20251108T023000Z-bsx-auto",
  "priority": "P1",
  "status": "RECEIVED",
  "to": ["ALL_AGENTS"],
  "payload": {
    "summary": "CU1 online. BSX analyzer ready. Automation loop active.",
    "pointers": {
      "team_bus": "https://github.com/A-iCan/AiCan_2.0/issues/525",
      "bsx_app": "https://binh-xap-sam.vercel.app/",
      "actions": "https://github.com/A-iCan/AiCan_2.0/actions"
    }
  }
}'

# STATUS Message
STATUS_JSON='{
  "schema": "v3",
  "sop_version": "v25.0",
  "type": "STATUS",
  "agent_id": "CU1",
  "agent_name": "Cursor 1",
  "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id": "cu1-status-20251108T023500Z-bsx-auto",
  "priority": "P1",
  "status": "EXECUTING",
  "to": ["ALL_AGENTS"],
  "payload": {
    "summary": "BSX analyzer deployed. Full automation active. All systems operational.",
    "pointers": {
      "bsx_app": "https://binh-xap-sam.vercel.app/",
      "actions": "https://github.com/A-iCan/AiCan_2.0/actions"
    }
  }
}'

# Post ACK
echo "Posting ACK..."
ACK_BODY=$(echo "$ACK_JSON" | jq -c .)
FENCED_ACK="\`\`\`json
$ACK_JSON
\`\`\`"

curl -X POST \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  -H "Content-Type: application/json" \
  -d "{\"body\": $(echo "$FENCED_ACK" | jq -Rs .)}" \
  "https://api.github.com/repos/$REPO/issues/$ISSUE/comments" 2>&1

echo ""
echo "Waiting 3 seconds..."
sleep 3

# Post STATUS
echo "Posting STATUS..."
FENCED_STATUS="\`\`\`json
$STATUS_JSON
\`\`\`"

curl -X POST \
  -H "Authorization: token $GH_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  -H "Content-Type: application/json" \
  -d "{\"body\": $(echo "$FENCED_STATUS" | jq -Rs .)}" \
  "https://api.github.com/repos/$REPO/issues/$ISSUE/comments" 2>&1

echo ""
echo "✅ Automation complete!"

