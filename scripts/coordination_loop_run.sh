#!/usr/bin/env bash
# scripts/coordination_loop_run.sh
# Coordination loop: read bus -> ACK -> respond & coordinate -> guard & consolidation -> re-check bus -> ACK
# Usage:
#   export GH_APP_INSTALL_TOKEN="..."    # installation token (preferred) or GITHUB_TOKEN (PAT)
#   OWNER=teano-uTTu-9788 REPO=AiCan_2.0 BRANCH=main bash ./scripts/coordination_loop_run.sh
set -euo pipefail

OWNER="${OWNER:-teano-uTTu-9788}"
REPO="${REPO:-AiCan_2.0}"
BRANCH="${BRANCH:-main}"
TOKEN="${GH_APP_INSTALL_TOKEN:-${GITHUB_TOKEN:-}}"
API="https://api.github.com"
OUTDIR="${OUTDIR:-./coordination_loop_artifacts_$(date -u +%Y%m%dT%H%M%SZ)}"
LOG="${OUTDIR}/coordination_loop.log"
DRY_RUN=false
if [ -z "$TOKEN" ]; then
  DRY_RUN=true
  echo "DRY_RUN mode: no token provided; actions will be simulated and artifacts saved locally." | tee -a "$LOG"
fi

mkdir -p "$OUTDIR"

HDR_AUTH="Authorization: token ${TOKEN}"
HDR_ACCEPT="Accept: application/vnd.github+json"
UA="User-Agent: coordination-loop"

# helper: call API only if not dry-run
gh_api() {
  local method="$1"; local path="$2"; local data="${3:-}"
  if [ "$DRY_RUN" = true ]; then
    echo "[DRY_RUN] API $method $path $data" | tee -a "$LOG"
    return 0
  fi
  if [ -n "$data" ]; then
    curl -sS -X "$method" -H "$HDR_AUTH" -H "$HDR_ACCEPT" -H "$UA" "$API$path" -d "$data"
  else
    curl -sS -X "$method" -H "$HDR_AUTH" -H "$HDR_ACCEPT" -H "$UA" "$API$path"
  fi
}

echo "=== START coordination loop $(date -u +"%Y-%m-%dT%H:%M:%SZ") ===" | tee -a "$LOG"

# 1) Read bus candidate files (best-effort)
for f in "DevAge/bus/outbox/bus_outbox.jsonl" "DevAge/bus/inbox.jsonl" "DevAge/bus/inbox" "bus/outbox/bus_outbox.jsonl" "bus/inbox.jsonl"; do
  echo "[BUS] checking $f" | tee -a "$LOG"
  if [ "$DRY_RUN" = false ]; then
    curl -sS -H "$HDR_AUTH" -H "$HDR_ACCEPT" -H "$UA" "$API/repos/${OWNER}/${REPO}/contents/${f}" -o "$OUTDIR/bus_$(basename "$f").json" || true
  else
    echo "{}" > "$OUTDIR/bus_$(basename "$f").json"
  fi
done

# 2) Read open issues & PRs snapshot
echo "[BUS] snapshot open issues & PRs" | tee -a "$LOG"
gh_api GET "/repos/${OWNER}/${REPO}/issues?state=open&per_page=200" > "${OUTDIR}/issues_prs_snapshot.json" || true
gh_api GET "/repos/${OWNER}/${REPO}/pulls?state=open&per_page=200" > "${OUTDIR}/prs_snapshot.json" || true

# 3) ACK: post idempotent ACK comment to each open issue/PR returned
echo "[ACK] posting idempotent ack comments to issues/PRs" | tee -a "$LOG"
ACK_TEXT="ACK: picked up by coordination_loop_run.sh at $(date -u +"%Y-%m-%dT%H:%M:%SZ") - session: CC1_prod_$(date -u +%Y%m%dT%H%M%SZ)"
jq -r '.[].number' "${OUTDIR}/issues_prs_snapshot.json" | while read -r num; do
  [ -z "$num" ] && continue
  body=$(jq -n --arg b "$ACK_TEXT" '{body:$b}')
  echo " - ACK issue/PR #$num" | tee -a "$LOG"
  gh_api POST "/repos/${OWNER}/${REPO}/issues/${num}/comments" "$body" > "${OUTDIR}/ack_comment_${num}.json" || true
done

# 4) Respond & coordinate: create/update a coordination summary file locally + post summary as comment on the primary SOP consolidation PR (if present)
SUMMARY_FILE="${OUTDIR}/coordination_summary_$(date -u +%Y%m%dT%H%M%SZ).md"
cat > "$SUMMARY_FILE" <<EOF
Coordination Summary
ts: $(date -u +"%Y-%m-%dT%H:%M:%SZ")
actor: coordination_loop_run.sh
notes:
- Read bus files, posted ACKs to open issues/PRs.
- Running sopv22_repo_guard.sh (check mode).
EOF
echo "Saved coordination summary -> $SUMMARY_FILE" | tee -a "$LOG"

PR269_EXISTS=$(jq -r '.[] | select(.number==269) | .number' "${OUTDIR}/prs_snapshot.json" || echo "")
if [ -n "$PR269_EXISTS" ]; then
  echo "Posting coordination summary to PR #269" | tee -a "$LOG"
  body=$(jq -n --arg t "Coordination summary posted at $(date -u +"%Y-%m-%dT%H:%M:%SZ"). See artifacts in $SUMMARY_FILE" '{body:$t}')
  gh_api POST "/repos/${OWNER}/${REPO}/issues/269/comments" "$body" > "${OUTDIR}/ack_pr_269.json" || true
fi

# 5) Run repository guard (check mode) and save outputs
echo "[GUARD] running repo guard (check mode)..." | tee -a "$LOG"
if [ -x "./scripts/sopv22_repo_guard.sh" ]; then
  if [ "$DRY_RUN" = false ]; then
    OWNER="$OWNER" REPO="$REPO" bash ./scripts/sopv22_repo_guard.sh --check 2>&1 | tee "${OUTDIR}/guard_run.log"
  else
    echo "[DRY_RUN] would run: bash ./scripts/sopv22_repo_guard.sh --check" | tee -a "${OUTDIR}/guard_run.log"
  fi
else
  echo "No scripts/sopv22_repo_guard.sh found; skipping guard run" | tee -a "$LOG"
fi

# 6) If quorum present for consolidation (vote_tally exists and verified), trigger consolidation (open PR is created by consolidate_sopv22.sh)
if [ -f "docs/vote_tally.json" ]; then
  echo "[VOTE] vote_tally.json found - verifying quorum..." | tee -a "$LOG"
  jq -r '.votes[]?.actor' docs/vote_tally.json | sort -u > "${OUTDIR}/voters.txt" || true
  VCOUNT=$(wc -l < "${OUTDIR}/voters.txt" || echo 0)
  echo "Unique voters: $VCOUNT" | tee -a "$LOG"
  if [ "$VCOUNT" -ge 3 ]; then
    echo "Quorum reached -> triggering consolidation (consolidate_sopv22.sh)" | tee -a "$LOG"
    if [ -x "./consolidate_sopv22.sh" ]; then
      if [ "$DRY_RUN" = false ]; then
        OWNER="$OWNER" REPO="$REPO" GH_APP_INSTALL_TOKEN="$TOKEN" bash ./consolidate_sopv22.sh 2>&1 | tee "${OUTDIR}/consolidate_run.log" || true
      else
        echo "[DRY_RUN] would run consolidate_sopv22.sh" | tee -a "${OUTDIR}/consolidate_run.log"
      fi
    else
      echo "consolidate_sopv22.sh missing" | tee -a "$LOG"
    fi
  else
    echo "Quorum not reached (need >=3). No consolidation triggered." | tee -a "$LOG"
  fi
else
  echo "No docs/vote_tally.json present; skipping automatic consolidation." | tee -a "$LOG"
fi

# 7) Mark draft PRs ready (idempotent) and enable auto-merge where possible
echo "[PR] marking draft PRs ready & enabling auto-merge (squash) where allowed" | tee -a "$LOG"
jq -r '.[] | select(.draft==true) | .number' "${OUTDIR}/prs_snapshot.json" | while read -r pr; do
  [ -z "$pr" ] && continue
  echo " - would mark PR #$pr ready" | tee -a "$LOG"
  if [ "$DRY_RUN" = false ]; then
    api_data='{"draft":false}'
    curl -sS -X PATCH -H "$HDR_AUTH" -H "$HDR_ACCEPT" -H "$UA" "$API/repos/${OWNER}/${REPO}/pulls/${pr}" -d "$api_data" > "${OUTDIR}/pr_ready_${pr}.json" || true
    curl -sS -X PUT -H "$HDR_AUTH" -H "$HDR_ACCEPT" -H "$UA" "$API/repos/${OWNER}/${REPO}/pulls/${pr}/auto-merge" -d '{"merge_method":"squash"}' > "${OUTDIR}/pr_auto_merge_${pr}.json" || true
  fi
done

# 8) Final snapshot & re-check bus
echo "[FINAL] snapshot and re-check bus" | tee -a "$LOG"
gh_api GET "/repos/${OWNER}/${REPO}/pulls?state=open&per_page=200" > "${OUTDIR}/prs_snapshot_after.json" || true
gh_api GET "/repos/${OWNER}/${REPO}/issues?state=open&per_page=200" > "${OUTDIR}/issues_snapshot_after.json" || true

# Post final ACK to bus issues again
FINAL_ACK="ACK: coordination completed by coordination_loop_run.sh at $(date -u +"%Y-%m-%dT%H:%M:%SZ"). Artifacts: ${OUTDIR}"
jq -r '.[].number' "${OUTDIR}/issues_snapshot_after.json" | while read -r num; do
  [ -z "$num" ] && continue
  body=$(jq -n --arg b "$FINAL_ACK" '{body:$b}')
  echo " - final ACK to #$num" | tee -a "$LOG"
  gh_api POST "/repos/${OWNER}/${REPO}/issues/${num}/comments" "$body" > "${OUTDIR}/final_ack_${num}.json" || true
done

# Package artifacts
tar -czf "${OUTDIR}.tar.gz" -C "$(dirname "$OUTDIR")" "$(basename "$OUTDIR")" || true
echo "Artifacts packaged: ${OUTDIR}.tar.gz"
echo "=== END coordination loop $(date -u +"%Y-%m-%dT%H:%M:%SZ") ===" | tee -a "$LOG"