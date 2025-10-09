#!/usr/bin/env bash
# Hardwire CC↔CD Coordination Infrastructure
# Maintains <60s bidirectional feedback loop with fail-safe watchdog
set -euo pipefail

COORD_DIR="$HOME/DevAge/s23g/coordination"
AGENT_REGISTRY="$HOME/DevAge/s23g/agent_registry_live.json"
BROADCAST_SCRIPT="$HOME/DevAge/s23g/monitoring/broadcast_agent_registry.js"
HEARTBEAT_INTERVAL=30
ACK_TIMEOUT=120
LOOP_DELAY=10

log() {
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] [CC_HARDWIRE] $*"
}

verify_agents() {
    local cc_bridge_pid=$(pgrep -f "cc_coord_poller.sh" | head -1)
    local cd_active=false

    if [[ -n "$cc_bridge_pid" ]]; then
        log "✅ CC Bridge active (PID: $cc_bridge_pid)"
    else
        log "⚠️  CC Bridge not found - coordination poller may be down"
    fi

    # Check for recent CD activity (any CD_TO_CC file in last 5 minutes)
    if find "$COORD_DIR" -name "CD_TO_CC_*.json" -mmin -5 | grep -q .; then
        log "✅ CD active (recent coordination files detected)"
        cd_active=true
    else
        log "⚠️  No recent CD activity detected"
    fi

    echo "$cd_active"
}

four_step_handshake() {
    local task_id="$1"
    local action="$2"
    local priority="${3:-P2_MEDIUM}"

    local timestamp=$(date -u +%Y%m%dT%H%M%S)
    local send_file="$COORD_DIR/CC_TO_CD_${action}_${timestamp}.json"
    local ack_file="$COORD_DIR/CD_TO_CC_ACK_${action}_${timestamp}.json"
    local confirm_file="$COORD_DIR/CC_TO_CD_CONFIRM_ACK_${timestamp}.json"

    # Step 1: SEND
    cat > "$send_file" <<EOF
{
  "schema": "v2",
  "task_id": "$task_id",
  "type": "TASK",
  "action": "$action",
  "priority": "$priority",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "from": "CC_EXECUTOR",
  "to": "CD_EXECUTIVE",
  "payload": {
    "hardwire_protocol": "active",
    "ack_required": true,
    "timeout_seconds": $ACK_TIMEOUT
  }
}
EOF
    log "Step 1/4: SENT $send_file"

    # Step 2: WAIT for ACK
    local start_time=$(date +%s)
    local timeout_time=$((start_time + ACK_TIMEOUT))

    while [[ $(date +%s) -lt $timeout_time ]]; do
        if [[ -f "$ack_file" ]]; then
            log "Step 2/4: ACK RECEIVED $ack_file"

            # Step 3: Verify ACK content
            if grep -q "\"status\".*\"received\"" "$ack_file" 2>/dev/null; then
                # Step 4: CONFIRM
                cat > "$confirm_file" <<EOF
{
  "schema": "v2",
  "type": "CONFIRM",
  "action": "ACK_CONFIRMED",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "from": "CC_EXECUTOR",
  "to": "CD_EXECUTIVE",
  "confirmed": true,
  "loop_closed": true
}
EOF
                log "Step 4/4: CONFIRM SENT - Loop closed ✅"
                return 0
            fi
        fi
        sleep 2
    done

    # Timeout - escalate
    log "❌ ACK TIMEOUT after ${ACK_TIMEOUT}s - Re-pinging CD"
    return 1
}

broadcast_agent_registry() {
    if [[ -f "$AGENT_REGISTRY" && -f "$BROADCAST_SCRIPT" ]]; then
        node "$BROADCAST_SCRIPT" "$AGENT_REGISTRY" 2>/dev/null || log "⚠️  Broadcast script failed"
    else
        log "⚠️  Missing agent registry or broadcast script"
    fi
}

main_loop() {
    log "🚀 Hardwire coordination starting..."
    log "Configuration: ACK_TIMEOUT=${ACK_TIMEOUT}s, HEARTBEAT=${HEARTBEAT_INTERVAL}s"

    local last_broadcast=0
    local ping_count=0

    while true; do
        # Verify agents every iteration
        local cd_active=$(verify_agents)

        # Periodic heartbeat
        local now=$(date +%s)
        if [[ $((now - last_broadcast)) -ge $HEARTBEAT_INTERVAL ]]; then
            broadcast_agent_registry
            last_broadcast=$now
            log "📡 Broadcast cycle complete"
        fi

        # Periodic ping to CD (every 5 iterations = ~50s)
        if [[ $((ping_count % 5)) -eq 0 ]]; then
            if [[ "$cd_active" == "true" ]]; then
                four_step_handshake "ping_$now" "HEARTBEAT_PING" "P3_LOW" || {
                    log "⚠️  Handshake failed - will retry next cycle"
                }
            else
                log "⚠️  CD inactive - skipping ping"
            fi
        fi

        ((ping_count++))
        sleep $LOOP_DELAY
    done
}

# Trap signals for clean shutdown
trap 'log "Shutting down hardwire coordination"; exit 0' SIGINT SIGTERM

main_loop
