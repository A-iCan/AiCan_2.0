#!/usr/bin/env bash
# Coordination poller for CC — run in background
# Polls for CD→CC coordination files and processes them using dispatch table

COORD_DIR="$HOME/DevAge/s23g/coordination"
URGENT_DIR="$COORD_DIR/urgent"
PROCESSED_DIR="$COORD_DIR/processed"
HANDLER="$HOME/DevAge/s23g/tools/cc_handle_coord.py"

# Ensure directories exist
mkdir -p "$URGENT_DIR" "$PROCESSED_DIR"

# Logging
LOG_FILE="$HOME/DevAge/s23g/logs/cc_coord_poller.log"

log() {
    echo "[$(date -u +"%Y-%m-%dT%H:%M:%SZ")] $*" | tee -a "$LOG_FILE"
}

# Main polling loop
poll_loop() {
    log "🚀 CC Coordination Poller started"
    log "Polling: $COORD_DIR (2s interval)"
    log "Urgent: $URGENT_DIR (priority processing)"
    log "Handler: $HANDLER"

    while true; do
        # Check urgent files first (P0_CRITICAL, P1_HIGH)
        for f in $(ls -1t "$URGENT_DIR"/CD_TO_CC*.json 2>/dev/null); do
            log "⚡ Processing URGENT: $(basename "$f")"
            python3 "$HANDLER" "$f" 2>&1 | tee -a "$LOG_FILE"

            # Mark as read (for cleanup agent coordination)
            touch "${f}.read"
            log "👁️  Marked as read: $(basename "$f").read"

            # Archive processed file (don't delete - evidence trail)
            mv "$f" "$PROCESSED_DIR/$(basename "$f").processed"
            log "✅ Urgent file processed and archived"
        done

        # Then regular files
        for f in $(ls -1t "$COORD_DIR"/CD_TO_CC*.json 2>/dev/null | head -10); do
            # Skip if in urgent/ or processed/
            if [[ "$f" == *"/urgent/"* ]] || [[ "$f" == *"/processed/"* ]]; then
                continue
            fi

            log "📥 Processing: $(basename "$f")"
            python3 "$HANDLER" "$f" 2>&1 | tee -a "$LOG_FILE"

            # Mark as read (for cleanup agent coordination)
            touch "${f}.read"
            log "👁️  Marked as read: $(basename "$f").read"

            # Archive processed file
            mv "$f" "$PROCESSED_DIR/$(basename "$f").processed"
            log "✅ File processed and archived"
        done

        sleep 2
    done
}

# Run poller in background with PID tracking
if [[ "$1" == "start" ]]; then
    # Check if already running
    if [[ -f "$HOME/DevAge/s23g/pids/cc_coord_poller.pid" ]]; then
        OLD_PID=$(cat "$HOME/DevAge/s23g/pids/cc_coord_poller.pid")
        if ps -p "$OLD_PID" > /dev/null 2>&1; then
            log "⚠️  Poller already running (PID: $OLD_PID)"
            exit 1
        fi
    fi

    # Start poller in background
    poll_loop &
    POLLER_PID=$!
    echo "$POLLER_PID" > "$HOME/DevAge/s23g/pids/cc_coord_poller.pid"
    log "✅ Poller started (PID: $POLLER_PID)"

elif [[ "$1" == "stop" ]]; then
    if [[ -f "$HOME/DevAge/s23g/pids/cc_coord_poller.pid" ]]; then
        PID=$(cat "$HOME/DevAge/s23g/pids/cc_coord_poller.pid")
        kill "$PID" 2>/dev/null
        rm "$HOME/DevAge/s23g/pids/cc_coord_poller.pid"
        log "🛑 Poller stopped (PID: $PID)"
    else
        log "⚠️  No poller PID file found"
    fi

elif [[ "$1" == "status" ]]; then
    if [[ -f "$HOME/DevAge/s23g/pids/cc_coord_poller.pid" ]]; then
        PID=$(cat "$HOME/DevAge/s23g/pids/cc_coord_poller.pid")
        if ps -p "$PID" > /dev/null 2>&1; then
            log "✅ Poller running (PID: $PID)"
        else
            log "❌ Poller not running (stale PID: $PID)"
        fi
    else
        log "❌ Poller not running (no PID file)"
    fi
else
    echo "Usage: $0 {start|stop|status}"
    exit 1
fi
