#!/usr/bin/env bash
# Coordination loop for repo-backed message bus (DevAge/bus/message_bus.jsonl)
# Implements: read-last-20 -> ACK -> respond/coordinate -> collaborate -> read-last-20 -> DONE
#
# Usage:
#   # Dry-run (no commits/pushes, prints actions)
#   ./DevAge/bus/coordination_loop.sh
#
#   # Execute mode (will attempt commits/pushes and run gh commands)
#   GITHUB_TOKEN="..." RELAY_HMAC_SECRET="..." BRANCH="test/agent-com" AGENT_ID="CG" ./DevAge/bus/coordination_loop.sh --execute
#
# Requirements: jq, openssl. gh is required for --execute gh ops.
set -euo pipefail

BUS_LOCAL="DevAge/bus/message_bus.jsonl"
BUS_RAW_URL="https://raw.githubusercontent.com/teano-uTTu-9788/AiCan_2.0/main/DevAge/bus/message_bus.jsonl"
OUTDIR="/tmp/coord_loop_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUTDIR"

EXECUTE=false
SOURCE="auto"
BRANCH="${BRANCH:-test/agent-com}"
AGENT_ID="${AGENT_ID:-agent-coord}"
RELAY_HMAC_SECRET="${RELAY_HMAC_SECRET:-}"
GITHUB_TOKEN="${GITHUB_TOKEN:-}"

usage(){ cat <<EOF
Usage: $0 [--execute] [--source url|local]
  --execute        : perform commits/push and run gh operations (requires GITHUB_TOKEN)
  --source         : 'url' (remote raw) or 'local' (local file). Default: try local, fallback to url.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --execute) EXECUTE=true; shift ;; 
    --source) SOURCE="$2"; shift 2 ;; 
    -h|--help) usage; exit 0 ;; 
    *) echo "Unknown arg: $1"; usage; exit 1 ;; 
  esac
done

log(){ printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"); }

fetch_bus() {
  local src="$1" out="$2"
  if [[ "$src" == "local" ]]; then
    if [[ -f "$BUS_LOCAL" ]]; then tail -n 200 "$BUS_LOCAL" > "$out"; return 0; else return 1; fi
  fi
  if [[ "$src" == "url" ]]; then
    curl -sSfL "$BUS_RAW_URL" -o "$out" || return 1
  else
    if [[ -f "$BUS_LOCAL" ]]; then tail -n 200 "$BUS_LOCAL" > "$out" && return 0; else curl -sSfL "$BUS_RAW_URL" -o "$out" || return 1; fi
  fi
}

verify_signature_line() {
  local line="$1" secret="$2" sig payload expected
  sig=$(jq -r '.signature // empty' <<<"$line" 2>/dev/null || echo "")
  if [[ -z "$sig" ]]; then echo "MISSING_SIGNATURE"; return 0; fi
  payload=$(jq 'del(.signature,.algo)' <<<"$line" 2>/dev/null || echo "")
  expected=$(printf '%s' "$payload" | openssl dgst -sha256 -hmac "$secret" -binary | base64)
  [[ "$expected" == "$sig" ]] && echo "OK" || echo "BAD"
}

append_bus_line() {
  local line="$1" msg="$2"
  echo "$line" >> "$BUS_LOCAL" || { log "Failed to append to $BUS_LOCAL"; return 1; }
  if $EXECUTE; then
    if git rev-parse --verify "$BRANCH" >/dev/null 2>&1; then
      git add "$BUS_LOCAL"
      git commit -m "$msg" || log "git commit: no changes"
      git push origin "$BRANCH" || log "git push failed"
    else
      log "Branch $BRANCH not present locally; skipping push"
    fi
  else
    log "Dry-run: not committing/pushing"
  fi
}

# ---- BEFORE TASK ----
log "Coordination loop: read bus (before task)"
BUS_PRE="$OUTDIR/bus_pre.jsonl"
if ! fetch_bus "$SOURCE" "$BUS_PRE"; then
  log "WARN: Could not fetch bus; continuing with empty snapshot"
  : > "$BUS_PRE"
fi

log "Last 20 bus lines (most recent last):"
tail -n 20 "$BUS_PRE" | nl -ba | tee "$OUTDIR/bus_pre_tail.txt"

if [[ -n "$RELAY_HMAC_SECRET" ]]; then
  log "Verifying signatures (if present)..."
tail -n 20 "$BUS_PRE" | nl -ba | while read -r n line; do
    [[ -z "${line// /}" ]] && continue
    res=$(verify_signature_line "$line" "$RELAY_HMAC_SECRET")
    printf 'LINE %s: %s\n' "$n" "$res"
done | tee "$OUTDIR/bus_pre_signature_checks.txt"
else
  log "No RELAY_HMAC_SECRET set; skipping signature verification."
fi

# ACK event
ACK_TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
ACK_OBJ=$(jq -n --arg ts "$ACK_TS" --arg sender "$AGENT_ID" --arg type "ACK" --arg note "Read-last-20-ACK" '{ts:$ts,sender_id:$sender,type:$type,note:$note}')
if [[ -n "$RELAY_HMAC_SECRET" ]]; then
  SIG=$(printf '%s' "$ACK_OBJ" | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -binary | base64)
  ACK_LINE=$(jq -c --arg s "$SIG" '. + {signature:$s,algo:"sha256"}' <<<"$ACK_OBJ")
else
  ACK_LINE=$(jq -c '.' <<<"$ACK_OBJ")
fi

log "Appending ACK to bus (dry-run unless --execute)"
append_bus_line "$ACK_LINE" "coord: ACK read-last-20 by $AGENT_ID"

# ---- RESPOND & COORDINATE ----
log "Parsing incoming commands (.cmd or payload.cmd)"
COMMANDS="$OUTDIR/parsed_commands.txt"
: > "$COMMANDS"
tail -n 200 "$BUS_PRE" | while read -r _ line; do
  [[ -z "${line// /}" ]] && continue
  cmd=$(jq -r '.cmd // .payload.cmd // empty' <<<"$line" 2>/dev/null || echo "")
  if [[ -n "$cmd" ]]; then
    echo "$line" >> "$COMMANDS"
  fi
done

if [[ -s "$COMMANDS" ]]; then
  log "Commands found; listing up to 200 chars each:"
  while IFS= read -r l; do echo "$l" | sed -n '1,1p'; done < "$COMMANDS"
else
  log "No commands found"
fi

# Execute recognized commands if --execute
while IFS= read -r raw; do
  [[ -z "$raw" ]] && continue
  cmd=$(jq -r '.cmd // .payload.cmd // empty' <<<"$raw" 2>/dev/null || echo "")
  case "$cmd" in
    merge-pr)
      pr=$(jq -r '.pr // .payload.pr // empty' <<<"$raw" 2>/dev/null || echo "")
      if [[ -z "$pr" ]]; then log "merge-pr missing pr number"; continue; fi
      log "Planned: merge PR #$pr (squash). EXECUTE=$EXECUTE"
      if $EXECUTE && [[ -n "$GITHUB_TOKEN" ]]; then gh pr merge "$pr" --squash -R "teano-uTTu-9788/AiCan_2.0" || log "gh pr merge failed for $pr"; fi
      ;;
    run-guard)
      mode=$(jq -r '.mode // "check"' <<<"$raw" 2>/dev/null || echo "check")
      log "Planned: run sopv22_repo_guard.sh --$mode"
      if $EXECUTE && [[ -f "./scripts/sopv22_repo_guard.sh" ]]; then OWNER="teano-uTTu-9788" REPO="AiCan_2.0" BRANCH="main" ./scripts/sopv22_repo_guard.sh --"$mode" | tee "$OUTDIR/guard_$(date -u +%s)_$mode.log"; fi
      ;;
    verify-hmac)
      log "Planned: run local HMAC verifier"
      if $EXECUTE && [[ -f "DevAge/bus/verify_signature.sh" ]] && [[ -n "$RELAY_HMAC_SECRET" ]]; then RELAY_HMAC_SECRET="$RELAY_HMAC_SECRET" DevAge/bus/verify_signature.sh 200 | tee "$OUTDIR/local_verify_run.log"; fi
      ;;
    *) [[ -n "$cmd" ]] && log "Unrecognized cmd '$cmd'";;
  esac
 done < "$COMMANDS"

# Collaboration: comment on any PRs mentioned
COLLAB="$OUTDIR/collab_actions.txt"; : > "$COLLAB"
tail -n 200 "$BUS_PRE" | while read -r _ line; do
  pr=$(jq -r '.pr // .payload.pr // empty' <<<"$line" 2>/dev/null || echo "")
  if [[ -n "$pr" ]]; then
    msg="Automated coord: saw command for PR $pr from bus (agent $AGENT_ID)."
    echo "PR $pr -> $msg" >> "$COLLAB"
    if $EXECUTE && [[ -n "$GITHUB_TOKEN" ]]; then gh pr comment "$pr" -b "$msg" -R "teano-uTTu-9788/AiCan_2.0" || log "gh pr comment failed for $pr"; fi
  fi
done

if [[ -s "$COLLAB" ]]; then log "Collaboration actions: $COLLAB"; cat "$COLLAB"; else log "No collaboration actions"; fi

# ---- AFTER TASK ----
log "Coordination loop: read bus (after task)"
BUS_POST="$OUTDIR/bus_post.jsonl"
if ! fetch_bus "$SOURCE" "$BUS_POST"; then log "WARN: Could not fetch bus after task"; : > "$BUS_POST"; fi
log "Last 20 bus lines after actions:"; tail -n 20 "$BUS_POST" | nl -ba | tee "$OUTDIR/bus_post_tail.txt"

# DONE event
DONE_TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
DONE_OBJ=$(jq -n --arg ts "$DONE_TS" --arg sender "$AGENT_ID" --arg type "DONE" --arg note "Coordination-loop-complete" '{ts:$ts,sender_id:$sender,type:$type,note:$note}')
if [[ -n "$RELAY_HMAC_SECRET" ]]; then
  DSIG=$(printf '%s' "$DONE_OBJ" | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -binary | base64)
  DONE_LINE=$(jq -c --arg s "$DSIG" '. + {signature:$s,algo:"sha256"}' <<<"$DONE_OBJ")
else
  DONE_LINE=$(jq -c '.' <<<"$DONE_OBJ")
fi
append_bus_line "$DONE_LINE" "coord: DONE by $AGENT_ID"

log "Coordination loop complete. Artifacts: $OUTDIR"
# Exit non-zero if local verifier found issues
if [[ -f "$OUTDIR/local_verify_run.log" ]] && grep -qE "BAD SIGNATURE|MISSING signature|FAILED" "$OUTDIR/local_verify_run.log" 2>/dev/null; then
  log "Local verifier detected issues"
  exit 3
fi
exit 0
