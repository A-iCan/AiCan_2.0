#!/usr/bin/env bash
# === Async Audit + UI-Responsive Integration for Claude Code CLI ===
# Based on User's RCA: Background execution, heartbeat monitoring, no UI blocking
# Protocol: H₀M with S²3G-ACKv1, Async delegation pattern

set -euo pipefail

ROOT="$HOME/DevAge"
TOOLS="$ROOT/s23g/tools"
OUTDIR="$ROOT/s23g/outcome_locks"
COORD="$ROOT/s23g/coordination"
SYNC_LOCK="$OUTDIR/AUDIT_TRIGGER.lock"
HEARTBEAT="$OUTDIR/AUDIT_HEARTBEAT.json"
AUDIT_SCRIPT="$TOOLS/hardened_sync_audit.sh"

mkdir -p "$TOOLS" "$OUTDIR"

echo "═══════════════════════════════════════════════════════════════"
echo "🚀 Async Audit Launcher (UI-Responsive Pattern)"
echo "═══════════════════════════════════════════════════════════════"

# Check if audit already running
if [ -f "$SYNC_LOCK" ]; then
  existing_pid=$(jq -r '.pid // "unknown"' "$SYNC_LOCK" 2>/dev/null || echo "unknown")
  if [ "$existing_pid" != "unknown" ] && kill -0 "$existing_pid" 2>/dev/null; then
    echo "⚠️  Audit already running (PID: $existing_pid)"
    echo "   Monitor: tail -f $HEARTBEAT"
    exit 0
  else
    echo "🧹 Cleaning stale lock file"
    rm -f "$SYNC_LOCK"
  fi
fi

# Mark start with PID tracking
cat > "$SYNC_LOCK" <<JSON
{
  "triggered_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "pid": "$$",
  "status": "STARTING",
  "heartbeat_file": "$HEARTBEAT"
}
JSON

# Initialize heartbeat
cat > "$HEARTBEAT" <<JSON
{
  "status": "INITIALIZING",
  "progress": 0,
  "files_scanned": 0,
  "files_total": 0,
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON

# Run audit in background with output logging
echo "📦 Initiating background audit..."
(
  # Audit execution in subshell
  start_time=$(date +%s)

  # Update heartbeat: RUNNING
  cat > "$HEARTBEAT" <<JSON
{
  "status": "RUNNING",
  "progress": 0,
  "start_time": "$start_time",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON

  # Execute audit (captures exit code)
  if "$AUDIT_SCRIPT" > "$OUTDIR/audit_out_$(date +%s).log" 2>&1; then
    exit_code=0
    final_status="SUCCESS"
  else
    exit_code=$?
    final_status="FAILED"
  fi

  end_time=$(date +%s)
  duration=$((end_time - start_time))

  # Final heartbeat update
  cat > "$HEARTBEAT" <<JSON
{
  "status": "$final_status",
  "exit_code": $exit_code,
  "duration_seconds": $duration,
  "completed_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "outcome_lock": "$(ls -t "$OUTDIR"/HARDENED_SYNC_*.json 2>/dev/null | head -1 || echo 'none')"
}
JSON

  # Cleanup lock
  rm -f "$SYNC_LOCK"

  exit $exit_code
) &

audit_pid=$!

# Update lock with actual background PID
cat > "$SYNC_LOCK" <<JSON
{
  "triggered_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "pid": $audit_pid,
  "status": "RUNNING",
  "heartbeat_file": "$HEARTBEAT",
  "log_file": "$OUTDIR/audit_out_$(date +%s).log"
}
JSON

echo "✅ Audit launched in background (PID: $audit_pid)"
echo ""
echo "📊 Monitor progress:"
echo "   watch -n 2 'cat $HEARTBEAT | jq .'"
echo ""
echo "📜 View logs:"
echo "   tail -f $OUTDIR/audit_out_*.log"
echo ""
echo "💬 UI remains responsive - continue working!"
echo "═══════════════════════════════════════════════════════════════"
