#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")"/.. && pwd)"
LOG="$HOME/.devage/logs"
mkdir -p "$LOG"

source "$ROOT/lib/health.sh"
source "$ROOT/lib/notion.sh" 2>/dev/null || true

loop_seconds="${LOOP_SECONDS:-60}"
spool="${HALU_SPOOL_DIR:-$HOME/.devage/spool}"
mkdir -p "$spool"

echo "[INFO] DevAge supervisor starting… loop=${loop_seconds}s spool=$spool"

while true; do
  ts="$(date -Iseconds)"
  
  # 1) Golden-signal gate
  if check_service_health; then
    echo "$ts [OK] health" | tee -a "$LOG/supervisor.log"
  else
    echo "$ts [FAIL] health" | tee -a "$LOG/supervisor.log"
    [[ -n "${NOTION_API_KEY:-}" ]] && notion_log "Health gate failed" "Golden-signal gate failed at $ts" || true
  fi
  
  # 2) Hallucination flagging (files dropped as JSONL into $spool)
  for f in "$spool"/*.jsonl; do
    [[ -e "$f" ]] || continue
    echo "[INFO] scanning $f"
    
    while IFS= read -r line; do
      out="$(printf '%s\n' "$line" | "$ROOT/devage/hallu_score.py")"
      echo "$out" >> "$LOG/hallucinations.jsonl"
      
      if jq -e '.hallucination==true' >/dev/null 2>&1 <<<"$out"; then
        echo "[WARN] hallucination flagged"
        if [[ -n "${NOTION_API_KEY:-}" ]]; then
          title="Hallucination flagged $(date +%H:%M:%S)"
          body="$(jq -r '.response' <<<"$out")"
          notion_log "$title" "$body" || true
        fi
      fi
    done < "$f"
    
    mv "$f" "$f.handled"
  done
  
  sleep "$loop_seconds"
done