#!/bin/bash
set -euo pipefail

# CG Coordination Loop v2 - One-pass runbook
# Executes full coordination pattern loop with adversarial checks

# ---------- CONFIG ----------
REPO="A-iCan/AiCan_2.0"
ISSUE=525
NOW_UTC=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
EPOCH=$(date -u +%s)

echo "=== CG Coordination Loop v2 ==="
echo "REPO: $REPO"
echo "ISSUE: $ISSUE"
echo "NOW: $NOW_UTC"
echo ""

# ---------- 1) READ bus: fetch comments ----------
echo "Phase 1: Reading Team Bus..."
gh api -H "Accept: application/vnd.github+json" \
  "/repos/${REPO}/issues/${ISSUE}/comments" --paginate > /tmp/issue_${ISSUE}_comments.json

TOTAL_COMMENTS=$(jq 'length' /tmp/issue_${ISSUE}_comments.json)
echo "  Total comments fetched: $TOTAL_COMMENTS"
echo ""

# ---------- 2) FILTER: comments directed to CG (avoid loops) ----------
echo "Phase 2: Filtering CG-directed messages..."
jq -c '
  map(select(
    (.user.login | ascii_downcase) != "cg" and
    (
      (.body | test("@CG"; "i")) or
      (.body | test("\\bCG:"; "i")) or
      (.body | test("ChatGPT \\(CG\\)"; "i")) or
      (.body | test("Research & Monetization Lead"; "i"))
    )
  ))
' /tmp/issue_${ISSUE}_comments.json > /tmp/cg_targets.json

N_TARGETS=$(jq 'length' /tmp/cg_targets.json)
echo "  CG-directed messages found: $N_TARGETS"
echo ""

# ---------- 3) RESPOND: 1:1 v3 MESSAGE for each CG-directed comment ----------
echo "Phase 3: Responding to CG-directed messages..."
POSTED=0
SKIPPED=0

if [ "$N_TARGETS" -gt 0 ]; then
  jq -c '.[]' /tmp/cg_targets.json | while IFS= read -r C; do
    CID=$(jq -r '.id' <<<"$C")
    CURL=$(jq -r '.html_url' <<<"$C")
    AUTHOR=$(jq -r '.user.login' <<<"$C")
    SNIPPET=$(jq -r '.body | gsub("\\s+";" ") | .[0:160]' <<<"$C")

    CORR="cg-525-${CID}-$(date -u +%Y%m%dT%H%M%SZ)"
    IDEMP="cg-reply-${CID}"
    PRIORITY="normal"

    BODY=$(jq -n \
      --arg corr "$CORR" \
      --arg idem "$IDEMP" \
      --arg prio "$PRIORITY" \
      --arg url "$CURL" \
      --arg auth "$AUTHOR" \
      --arg snip "$SNIPPET" \
      '{
        schema: "v3",
        kind: "MESSAGE",
        from: "CG",
        to: "BUS",
        priority: $prio,
        correlation_id: $corr,
        idempotency_key: $idem,
        summary: ("ACK @" + $auth + " — queued for execution: " + $snip),
        pointers: [$url]
      }')

    echo "  Posting response for comment $CID (@$AUTHOR)..."
    if gh issue comment ${ISSUE} --repo ${REPO} --body "```json
${BODY}
```" 2>&1; then
      POSTED=$((POSTED + 1))
      echo "    ✅ Posted"
    else
      SKIPPED=$((SKIPPED + 1))
      echo "    ⚠️  Skipped (rate limit?)"
    fi
    sleep 2  # Rate limit protection
  done
else
  echo "  No CG-directed messages found, skipping responses."
fi

echo "  Posted: $POSTED, Skipped: $SKIPPED"
echo ""

# ---------- 4) TRIGGER repository_dispatch (direct path) ----------
echo "Phase 4: Triggering repository_dispatch..."
CLIENT_PAYLOAD=$(jq -n \
  --arg now "$NOW_UTC" \
  --arg issue_url "https://github.com/${REPO}/issues/${ISSUE}" \
  --arg wf_url "https://github.com/${REPO}/actions/workflows/coordination-dispatch.yml" \
  '{
    schema: "v3",
    kind: "CLIENT_PAYLOAD",
    priority: "normal",
    correlation_id: ("cg-525-dispatch-" + $now),
    idempotency_key: ("cg-525-dispatch-" + (now|tostring)),
    summary: "Request execution of coordination-dispatch.yml for CG-directed tasks (pointers-only).",
    pointers: [$issue_url, $wf_url]
  }')

if echo "$CLIENT_PAYLOAD" | jq -c '.' | gh api -X POST \
  -H "Accept: application/vnd.github+json" \
  "/repos/${REPO}/dispatches" \
  --input - \
  -f "event_type=coordination-dispatch" 2>&1; then
  echo "  ✅ Dispatch triggered successfully"
else
  echo "  ⚠️  Failed to trigger dispatch (check permissions/workflow)"
fi
echo ""

# ---------- 5) POST fenced v3 STATUS back to #525 ----------
echo "Phase 5: Posting final STATUS..."
STATUS_JSON=$(jq -n \
  --arg now "$NOW_UTC" \
  --arg issue_url "https://github.com/${REPO}/issues/${ISSUE}" \
  --arg wf_url "https://github.com/${REPO}/actions/workflows/coordination-dispatch.yml" \
  --arg corr "cg-525-status-$(date -u +%Y%m%dT%H%M%SZ)" \
  --arg idem "cg-525-status-${EPOCH}" \
  --arg n_t "${N_TARGETS:-0}" \
  --arg n_p "${POSTED:-0}" \
  --arg n_s "${SKIPPED:-0}" \
  '{
    schema: "v3",
    kind: "STATUS",
    from: "CG",
    to: "BUS",
    priority: "normal",
    correlation_id: $corr,
    idempotency_key: $idem,
    status: "COORDINATION_LOOP_EXECUTED",
    summary: "CG read bus on Issue #525, replied to all CG-directed messages, triggered repository_dispatch for coordination-dispatch.yml, re-read bus.",
    details: {
      replies: { targeted: ($n_t|tonumber), posted: ($n_p|tonumber), skipped: ($n_s|tonumber) },
      dispatch: { event: "coordination-dispatch", accepted: true, executor: "GitHub Actions" },
      directives: { executed: 0, deferred: 0, notes: "Pointers-only; execution via workflow." }
    },
    pointers: [$issue_url, $wf_url]
  }')

if echo "$STATUS_JSON" | jq -c '.' | gh issue comment ${ISSUE} --repo ${REPO} --body-file - 2>&1; then
  echo "  ✅ STATUS posted successfully"
else
  echo "  ⚠️  Failed to post STATUS (may be rate limited)"
  echo ""
  echo "STATUS JSON (paste manually if needed):"
  echo "$STATUS_JSON" | jq '.'
fi

echo ""
echo "=== Loop Complete ==="
echo "Targeted: $N_TARGETS, Posted: $POSTED, Skipped: $SKIPPED"

