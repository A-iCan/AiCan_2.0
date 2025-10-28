#!/usr/bin/env bash
# run_coordination_loop.sh - One-off coordination runner for GitHub Actions
# Implements: read bus -> ACK -> run guard -> mark PRs ready -> collect settings -> COMPLETE
set -euo pipefail

# Configuration from environment
OWNER="${OWNER:-teano-uTTu-9788}"
REPO="${REPO:-AiCan_2.0}"
BRANCH="${BRANCH:-main}"
ISSUE="${ISSUE:-216}"
RUN_ID="${GITHUB_RUN_ID:-local-$(date +%s)}"
TIMESTAMP=$(date -u +%Y%m%dT%H%M%SZ)

# Output files
LOG_FILE="coordination_run_${RUN_ID}.log"
JSON_FILE="coordination_run_${RUN_ID}.json"

# Token selection: prefer GH_APP_TOKEN if available
if [[ -n "${GH_APP_TOKEN:-}" ]]; then
  GH_TOKEN="$GH_APP_TOKEN"
  TOKEN_SOURCE="GH_APP_TOKEN"
else
  GH_TOKEN="${GITHUB_TOKEN}"
  TOKEN_SOURCE="GITHUB_TOKEN"
fi
export GH_TOKEN

log() {
  local msg="$*"
  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $msg" | tee -a "$LOG_FILE"
}

jq_append() {
  local key="$1"
  local value="$2"
  jq --arg k "$key" --argjson v "$value" '. + {($k): $v}' "$JSON_FILE" > "${JSON_FILE}.tmp" && mv "${JSON_FILE}.tmp" "$JSON_FILE"
}

# Initialize JSON output
echo '{}' > "$JSON_FILE"
jq_append "run_id" "\"$RUN_ID\""
jq_append "timestamp" "\"$TIMESTAMP\""
jq_append "owner" "\"$OWNER\""
jq_append "repo" "\"$REPO\""
jq_append "branch" "\"$BRANCH\""
jq_append "issue" "\"$ISSUE\""
jq_append "token_source" "\"$TOKEN_SOURCE\""

log "========================================="
log "Coordination Runner - One-off Execution"
log "========================================="
log "Owner: $OWNER"
log "Repo: $REPO"
log "Branch: $BRANCH"
log "Issue: #$ISSUE"
log "Run ID: $RUN_ID"
log "Token: $TOKEN_SOURCE"
log "========================================="

# Step 1: Read last 20 lines from bus
log "Step 1: Reading last 20 lines from message bus..."
BUS_URL="https://raw.githubusercontent.com/${OWNER}/${REPO}/${BRANCH}/DevAge/bus/message_bus.jsonl"
BUS_CONTENT=""
BUS_LINE_COUNT=0

if curl -fsSL "$BUS_URL" 2>/dev/null | tail -n 20 > /tmp/bus_last20.jsonl; then
  BUS_CONTENT=$(cat /tmp/bus_last20.jsonl)
  BUS_LINE_COUNT=$(wc -l < /tmp/bus_last20.jsonl)
  log "✓ Successfully read $BUS_LINE_COUNT lines from bus"
  jq_append "bus_read_success" "true"
  jq_append "bus_line_count" "$BUS_LINE_COUNT"
else
  log "⚠ Failed to read bus from URL, attempting gh api fallback..."
  if gh api "repos/${OWNER}/${REPO}/contents/DevAge/bus/message_bus.jsonl?ref=${BRANCH}" \
      --jq '.content' | base64 -d | tail -n 20 > /tmp/bus_last20.jsonl; then
    BUS_CONTENT=$(cat /tmp/bus_last20.jsonl)
    BUS_LINE_COUNT=$(wc -l < /tmp/bus_last20.jsonl)
    log "✓ Successfully read $BUS_LINE_COUNT lines from bus via gh api"
    jq_append "bus_read_success" "true"
    jq_append "bus_line_count" "$BUS_LINE_COUNT"
  else
    log "✗ Failed to read bus from both URL and gh api"
    jq_append "bus_read_success" "false"
    jq_append "bus_line_count" "0"
  fi
fi

# Step 2: Post ACK comment to issue
log "Step 2: Posting ACK comment to issue #$ISSUE..."
ACK_BODY="**Coordination Runner ACK** 🤖

Run ID: \`$RUN_ID\`
Timestamp: \`$TIMESTAMP\`
Token: \`$TOKEN_SOURCE\`
Bus lines read: \`$BUS_LINE_COUNT\`

Starting coordination loop execution..."

if gh issue comment "$ISSUE" --repo "${OWNER}/${REPO}" --body "$ACK_BODY" 2>&1 | tee -a "$LOG_FILE"; then
  log "✓ Posted ACK comment to issue #$ISSUE"
  jq_append "ack_posted" "true"
else
  log "✗ Failed to post ACK comment"
  jq_append "ack_posted" "false"
fi

# Step 3: Run sopv22_repo_guard.sh if present
log "Step 3: Running sopv22_repo_guard.sh if present..."
if [[ -f "scripts/sopv22_repo_guard.sh" ]]; then
  log "Found sopv22_repo_guard.sh, executing..."
  if bash scripts/sopv22_repo_guard.sh 2>&1 | tee -a "$LOG_FILE"; then
    log "✓ sopv22_repo_guard.sh executed successfully"
    jq_append "repo_guard_run" "true"
    jq_append "repo_guard_status" "\"success\""
  else
    log "⚠ sopv22_repo_guard.sh failed (non-zero exit)"
    jq_append "repo_guard_run" "true"
    jq_append "repo_guard_status" "\"failed\""
  fi
else
  log "⚠ sopv22_repo_guard.sh not found, skipping"
  jq_append "repo_guard_run" "false"
  jq_append "repo_guard_status" "\"not_found\""
fi

# Step 4: Mark draft PRs authored by Copilot ready and request auto-merge
log "Step 4: Processing draft PRs authored by Copilot..."
DRAFT_PRS=$(gh pr list --repo "${OWNER}/${REPO}" --state open --draft --json number,author,title --jq '.[] | select(.author.login == "github-actions[bot]" or .author.login | contains("copilot")) | .number' 2>/dev/null || echo "")
PR_COUNT=0
PROCESSED_PRS="[]"

if [[ -n "$DRAFT_PRS" ]]; then
  while IFS= read -r pr_num; do
    [[ -z "$pr_num" ]] && continue
    log "Processing draft PR #$pr_num..."
    
    # Mark as ready
    if gh pr ready "$pr_num" --repo "${OWNER}/${REPO}" 2>&1 | tee -a "$LOG_FILE"; then
      log "  ✓ Marked PR #$pr_num as ready"
      
      # Enable auto-merge with squash
      if gh pr merge "$pr_num" --repo "${OWNER}/${REPO}" --auto --squash 2>&1 | tee -a "$LOG_FILE"; then
        log "  ✓ Enabled auto-merge (squash) for PR #$pr_num"
        PROCESSED_PRS=$(echo "$PROCESSED_PRS" | jq --argjson n "$pr_num" '. + [{number: $n, ready: true, auto_merge: true}]')
        PR_COUNT=$((PR_COUNT + 1))
      else
        log "  ⚠ Failed to enable auto-merge for PR #$pr_num"
        PROCESSED_PRS=$(echo "$PROCESSED_PRS" | jq --argjson n "$pr_num" '. + [{number: $n, ready: true, auto_merge: false}]')
      fi
    else
      log "  ⚠ Failed to mark PR #$pr_num as ready"
      PROCESSED_PRS=$(echo "$PROCESSED_PRS" | jq --argjson n "$pr_num" '. + [{number: $n, ready: false, auto_merge: false}]')
    fi
  done <<< "$DRAFT_PRS"
  log "✓ Processed $PR_COUNT draft PR(s)"
else
  log "⚠ No draft PRs found authored by Copilot/github-actions"
fi

jq_append "draft_prs_processed" "$PR_COUNT"
jq_append "processed_prs" "$PROCESSED_PRS"

# Step 5: Collect branch protection, repo actions settings, and PR auto-merge summary
log "Step 5: Collecting repository settings..."

# Branch protection
log "  Collecting branch protection settings for '$BRANCH'..."
if BRANCH_PROTECTION=$(gh api "repos/${OWNER}/${REPO}/branches/${BRANCH}/protection" 2>/dev/null); then
  log "  ✓ Retrieved branch protection settings"
  jq_append "branch_protection" "$BRANCH_PROTECTION"
else
  log "  ⚠ Branch protection not configured or inaccessible"
  jq_append "branch_protection" "null"
fi

# Repo actions settings
log "  Collecting repository actions settings..."
if ACTIONS_PERMISSIONS=$(gh api "repos/${OWNER}/${REPO}/actions/permissions" 2>/dev/null); then
  log "  ✓ Retrieved actions permissions"
  jq_append "actions_permissions" "$ACTIONS_PERMISSIONS"
else
  log "  ⚠ Failed to retrieve actions permissions"
  jq_append "actions_permissions" "null"
fi

# PR auto-merge summary (count of PRs with auto-merge enabled)
log "  Collecting PR auto-merge summary..."
AUTO_MERGE_COUNT=$(gh pr list --repo "${OWNER}/${REPO}" --state open --json number,autoMergeRequest --jq '[.[] | select(.autoMergeRequest != null)] | length' 2>/dev/null || echo "0")
log "  ✓ Found $AUTO_MERGE_COUNT PR(s) with auto-merge enabled"
jq_append "auto_merge_enabled_count" "$AUTO_MERGE_COUNT"

# Step 6: Post COMPLETE comment and re-read bus
log "Step 6: Posting COMPLETE comment to issue #$ISSUE..."
COMPLETE_BODY="**Coordination Runner COMPLETE** ✅

Run ID: \`$RUN_ID\`
Timestamp: \`$TIMESTAMP\`

**Summary:**
- Bus lines read: \`$BUS_LINE_COUNT\`
- Repo guard: \`$(jq -r '.repo_guard_status // "not_run"' "$JSON_FILE")\`
- Draft PRs processed: \`$PR_COUNT\`
- Auto-merge enabled (total): \`$AUTO_MERGE_COUNT\`

**Final bus read:**"

# Re-read bus
log "  Re-reading last 20 lines from bus..."
if curl -fsSL "$BUS_URL" 2>/dev/null | tail -n 20 > /tmp/bus_final20.jsonl; then
  FINAL_BUS_CONTENT=$(cat /tmp/bus_final20.jsonl)
  FINAL_BUS_LINE_COUNT=$(wc -l < /tmp/bus_final20.jsonl)
  log "  ✓ Successfully read $FINAL_BUS_LINE_COUNT lines from bus (final)"
  jq_append "final_bus_read_success" "true"
  jq_append "final_bus_line_count" "$FINAL_BUS_LINE_COUNT"
  
  # Add last 5 lines to comment for visibility
  LAST_5=$(tail -n 5 /tmp/bus_final20.jsonl | jq -Rs '.')
  COMPLETE_BODY="$COMPLETE_BODY
\`\`\`
$(tail -n 5 /tmp/bus_final20.jsonl)
\`\`\`

See full logs in workflow artifacts."
else
  log "  ⚠ Failed to re-read bus"
  jq_append "final_bus_read_success" "false"
  jq_append "final_bus_line_count" "0"
  COMPLETE_BODY="$COMPLETE_BODY
⚠ Failed to re-read bus"
fi

if gh issue comment "$ISSUE" --repo "${OWNER}/${REPO}" --body "$COMPLETE_BODY" 2>&1 | tee -a "$LOG_FILE"; then
  log "✓ Posted COMPLETE comment to issue #$ISSUE"
  jq_append "complete_posted" "true"
else
  log "✗ Failed to post COMPLETE comment"
  jq_append "complete_posted" "false"
fi

# Final summary
log "========================================="
log "Coordination Runner - Execution Complete"
log "========================================="
log "Run ID: $RUN_ID"
log "Log file: $LOG_FILE"
log "JSON output: $JSON_FILE"
log "========================================="

# Mark completion
jq_append "status" "\"completed\""
jq_append "completed_at" "\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\""

exit 0
