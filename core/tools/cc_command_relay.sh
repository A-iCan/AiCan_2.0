#!/usr/bin/env bash
# === CC Command Relay: Execute CD's orchestrated commands in P2 ===
#
# Architecture: CD writes command JSONs → CC executes in P2 → logs outcome
# This ensures CD never directly executes to P2 (app sandboxing constraints)

set -euo pipefail

ROOT="$HOME/DevAge"
COORD="$ROOT/s23g/coordination"
CMD_DIR="$COORD/commands"
LOG_DIR="$ROOT/s23g/logs/relay"
OUTCOME_DIR="$ROOT/s23g/outcome_locks"
HEARTBEAT="$OUTCOME_DIR/CC_COMMAND_RELAY_HEARTBEAT.json"

mkdir -p "$CMD_DIR" "$LOG_DIR" "$OUTCOME_DIR"

# Helper: execute command file
run_command_file() {
  cmdjson="$1"
  base=$(basename "$cmdjson" .json)
  logfile="$LOG_DIR/exec_${base}.log"
  outcome="$OUTCOME_DIR/outcome_${base}.json"

  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ➤ Processing: $cmdjson"

  # Parse command entry
  cmd=$(jq -r '.shell_command' "$cmdjson" 2>/dev/null || echo "")
  timestamp=$(jq -r '.timestamp' "$cmdjson" 2>/dev/null || date -u +%Y-%m-%dT%H:%M:%SZ)
  priority=$(jq -r '.priority // "NORMAL"' "$cmdjson" 2>/dev/null)

  if [ -z "$cmd" ]; then
    echo "❌ No shell_command in $cmdjson"
    return 1
  fi

  # Execute with timing
  start=$(date +%s%3N)
  {
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ➤ Executing: $cmd"
    eval "$cmd" 2>&1
  } | tee "$logfile"

  exitcode=${PIPESTATUS[0]}
  end=$(date +%s%3N)
  latency_ms=$((end - start))

  # Write outcome lock with Golden Signals
  jq -n \
    --arg eid "$base" \
    --arg ts "$timestamp" \
    --arg status "$([ $exitcode -eq 0 ] && echo 'PASS' || echo 'FAIL')" \
    --argjson exitcode "$exitcode" \
    --argjson latency "$latency_ms" \
    --arg priority "$priority" \
    '{
      experiment_id: $eid,
      timestamp: $ts,
      svc_decision: $status,
      exit_code: $exitcode,
      metrics: {
        latency_ms: $latency,
        error_rate: (if $exitcode == 0 then 0.0 else 1.0 end)
      },
      priority: $priority,
      log_file: "'$logfile'"
    }' > "$outcome"

  echo "✅ Outcome: $outcome (latency: ${latency_ms}ms, exit: $exitcode)"

  # Move processed command to archive
  mkdir -p "$CMD_DIR/.processed"
  mv "$cmdjson" "$CMD_DIR/.processed/"
}

# Update heartbeat
update_heartbeat() {
  jq -n \
    --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --argjson pid "$$" \
    --argjson cmds "$commands_processed" \
    '{
      agent: "CC_COMMAND_RELAY",
      status: "RUNNING",
      timestamp: $ts,
      pid: $pid,
      commands_processed: $cmds,
      location: "P2 (iTerm via CC in P1)"
    }' > "$HEARTBEAT"
}

# Main loop
commands_processed=0
echo "🚀 CC Command Relay active (PID: $$)"
echo "   Watching: $CMD_DIR"
echo "   Logs: $LOG_DIR"
echo "   Outcomes: $OUTCOME_DIR"

update_heartbeat

# Watch for existing commands first
for cmdjson in "$CMD_DIR"/*.json 2>/dev/null; do
  [ -e "$cmdjson" ] || continue
  run_command_file "$cmdjson"
  commands_processed=$((commands_processed + 1))
  update_heartbeat
done

# Watch for new commands (polling mode, no inotify dependency)
while true; do
  for cmdjson in "$CMD_DIR"/*.json 2>/dev/null; do
    [ -e "$cmdjson" ] || continue
    run_command_file "$cmdjson"
    commands_processed=$((commands_processed + 1))
    update_heartbeat
  done
  sleep 2  # Check every 2s
done
