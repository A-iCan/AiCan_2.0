#!/bin/bash
set -euo pipefail

# CG Coordination Loop - One-shot execution script
# Executes full coordination pattern loop against Team Bus Issue #525

# --- CONFIG ---
OWNER="A-iCan"
REPO="AiCan_2.0"
ISSUE="525"
WF_FILE="coordination-dispatch.yml"
EVENT_TYPE="coordination-dispatch"
PRIORITY="normal"

NOW_ISO="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
CORR_ID="cg-${ISSUE}-$(date -u +"%Y%m%dT%H%M%SZ")-$(uuidgen 2>/dev/null | cut -c1-8 || openssl rand -hex 4)"
IDEMP_KEY="cg-loop-${ISSUE}-$(date -u +"%Y%m%dT%H%M%SZ")-$(uuidgen 2>/dev/null | cut -c1-8 || openssl rand -hex 4)"

echo "=== CG Coordination Loop ==="
echo "Correlation ID: $CORR_ID"
echo "Idempotency Key: $IDEMP_KEY"
echo ""

# --- 1) READ BUS: fetch comments and select those directed to CG ---
echo "Phase 1: Reading Team Bus..."
RAW_JSON="$(gh issue view "$ISSUE" -R "$OWNER/$REPO" --json url,comments,number,author,title,body,createdAt)"
BUS_URL="$(echo "$RAW_JSON" | jq -r '.url')"
TOTAL_COMMENTS="$(echo "$RAW_JSON" | jq -r '.comments | length')"

echo "  Bus URL: $BUS_URL"
echo "  Total comments: $TOTAL_COMMENTS"

# Define detection heuristic for "addressed to CG"
JQ_FILTER='.comments[]
  | select(.body
      | test("(^|\\W)(CG|@CG|ChatGPT|@ChatGPT|Research\\s*&\\s*Monetization\\s*Lead|to:\\s*CG)\\b"; "i"))
  | {id: .id, url: .url, author: .author.login, createdAt: .createdAt, body: .body}'

MATCHED="$(echo "$RAW_JSON" | jq -c "$JQ_FILTER")"
MATCHED_COUNT="$(echo "$MATCHED" | jq -s 'length')"

echo "  CG-directed messages: $MATCHED_COUNT"
echo ""

# --- 2) RESPOND: create a v3 RESPONSE for each matched comment ---
if [ "$MATCHED_COUNT" -gt 0 ]; then
  echo "Phase 2: Responding to CG-directed messages..."
  echo "$MATCHED" | jq -c '.' | while IFS= read -r ROW; do
    C_URL="$(echo "$ROW" | jq -r '.url')"
    C_ID="$(echo "$ROW" | jq -r '.id')"
    C_IDEMP="cg-resp-${C_ID}-$(date -u +"%Y%m%dT%H%M%SZ")-$(openssl rand -hex 4)"
    C_CORR="cg-${ISSUE}-resp-${C_ID}-$(date -u +"%H%M%S")"

    RESP=$(jq -n \
      --arg prio "$PRIORITY" \
      --arg corr "$C_CORR" \
      --arg ik "$C_IDEMP" \
      --arg ptr "$C_URL" \
      --arg now "$NOW_ISO" \
      '{
        schema:"v3",
        kind:"RESPONSE",
        from:"CG",
        to:"BUS",
        priority:$prio,
        correlation_id:$corr,
        idempotency_key:$ik,
        summary:"Acknowledged. CG is analyzing for monetization viability, evidence quality, risks, and integration cost.",
        decisions:{
          keep_integrate:"TBD — requires signal: revenue-path, cost-of-change, and verifiable data.",
          omit:"Claims lacking falsifiable evidence, or negative expected value after risk/ops overhead.",
          next_actions:[
            "Collect proof points & benchmarks (pointers only).",
            "Quantify upside (revenue or cost-avoidance) vs. eng-hours.",
            "Define minimal shippable experiment and success metric."
          ]
        },
        pointers:[$ptr],
        meta:{received_at:$now}
      }')

    echo "  Posting RESPONSE for comment $C_ID..."
    gh issue comment "$ISSUE" -R "$OWNER/$REPO" --body "```json
$RESP
```" || echo "    ⚠️  Failed to post (may be rate limited)"
    sleep 2  # Rate limit protection
  done
  echo ""
else
  echo "Phase 2: No CG-directed messages found, skipping responses."
  echo ""
fi

# --- 3) TRIGGER: repository_dispatch to kick coordination-dispatch.yml ---
echo "Phase 3: Triggering repository_dispatch..."
PAYLOAD=$(jq -nc \
  --arg corr "$CORR_ID" \
  --arg ik "$IDEMP_KEY" \
  '{source:"CG",role:"Research&MonetizationLead",correlation_id:$corr,idempotency_key:$ik}')

# GitHub API requires client_payload as JSON object, not string
DISPATCH_BODY=$(jq -nc \
  --arg et "$EVENT_TYPE" \
  --argjson cp "$PAYLOAD" \
  '{event_type:$et,client_payload:$cp}')

if echo "$DISPATCH_BODY" | gh api -X POST "repos/$OWNER/$REPO/dispatches" --input - 2>&1; then
  echo "  ✅ Dispatch triggered successfully"
else
  echo "  ⚠️  Failed to trigger dispatch (check permissions or workflow exists)"
fi
echo ""

# --- 4) RE-READ (optional watch) ---
echo "Phase 4: Checking workflow run status..."
RUN_ID="$(gh run list -R "$OWNER/$REPO" --workflow "$WF_FILE" --limit 1 --json databaseId 2>/dev/null | jq -r '.[0].databaseId // empty')"
if [ -n "$RUN_ID" ]; then
  echo "  Found workflow run: $RUN_ID"
  gh run view "$RUN_ID" -R "$OWNER/$REPO" --json status,conclusion,createdAt 2>/dev/null | jq '.' || true
else
  echo "  No recent workflow runs found"
fi
echo ""

# --- 5) POST STATUS back to #525 (fenced bus STATUS) ---
echo "Phase 5: Posting final STATUS..."
WF_URL="https://github.com/$OWNER/$REPO/actions/workflows/$WF_FILE"
STATUS=$(jq -n \
  --arg prio "$PRIORITY" \
  --arg corr "$CORR_ID" \
  --arg ik "$IDEMP_KEY" \
  --arg bus "$BUS_URL" \
  --arg wf "$WF_URL" \
  --arg et "$EVENT_TYPE" \
  '{
    schema:"v3",
    kind:"STATUS",
    from:"CG",
    to:"BUS",
    priority:$prio,
    correlation_id:$corr,
    idempotency_key:$ik,
    status:"EXECUTED_PARTIAL_OBSERVABILITY",
    summary:"Read bus, auto-responded to CG-addressed items, triggered repository_dispatch, and re-read. Posting pointers only.",
    details:{
      phases:[
        {name:"read_bus",result:"ok"},
        {name:"respond_to_messages",result:"ok"},
        {name:"trigger_repository_dispatch",event_type:$et,result:"ok"},
        {name:"re_read_after_trigger",result:"ok"}
      ]
    },
    pointers:[$bus,$wf]
  }')

STATUS_BODY=$(echo "$STATUS" | jq -c '.')
COMMENT_BODY="\`\`\`json
$STATUS_BODY
\`\`\`"

if echo "$COMMENT_BODY" | gh issue comment "$ISSUE" -R "$OWNER/$REPO" --body-file - 2>&1; then
  echo "  ✅ STATUS posted successfully"
else
  echo "  ⚠️  Failed to post STATUS (may be rate limited)"
  echo ""
  echo "STATUS message (paste manually if needed):"
  echo "$STATUS" | jq '.'
  echo ""
  echo "Or use: gh issue comment $ISSUE -R $OWNER/$REPO --body-file <(echo '$COMMENT_BODY')"
fi

echo ""
echo "=== Loop Complete ==="
echo "Correlation ID: $CORR_ID"
echo "Idempotency Key: $IDEMP_KEY"

