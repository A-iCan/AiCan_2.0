#!/usr/bin/env bash
set -euo pipefail

# Bus Rotation Script
# Authority: Standard Operating Procedure v24.1
# Purpose: Daily rotation of message bus with validation

BASE_DIR="${AICAN_BASE_DIR:-/Users/nguythe/DevAge}"
BUS_DIR="${BASE_DIR}/bus"
BUS_FILE="${BUS_DIR}/message_bus.jsonl"
DATE=$(date +%F)
ARCHIVE_DIR="${BUS_DIR}/archive"
QUARANTINE_DIR="${BUS_DIR}/quarantine"
LOG_DIR="${BASE_DIR}/logs"
RETENTION_DAYS=30
SOP_VERSION="v24.1"

# Ensure directories exist
mkdir -p "$ARCHIVE_DIR" "$QUARANTINE_DIR" "$LOG_DIR"

# Check if bus file exists
if [ ! -f "$BUS_FILE" ] || [ ! -s "$BUS_FILE" ]; then
    echo "[INFO] Bus file empty or missing. Skipping rotation."
    exit 0
fi

# Temporary files
TMP_DIR="${TMPDIR:-/tmp}"
TEMP_ROTATED=$(mktemp "${TMP_DIR}/message_bus_${DATE}.jsonl.XXXXXX")
TEMP_QUARANTINE=$(mktemp "${TMP_DIR}/bus_corrupt_${DATE}.jsonl.XXXXXX")

# Validation (if jq available)
VALID_COUNT=0
INVALID_COUNT=0

if command -v jq &> /dev/null; then
    while IFS= read -r line; do
        if echo "$line" | jq -e '. | type == "object"' >/dev/null 2>&1; then
            echo "$line" >> "$TEMP_ROTATED"
            ((VALID_COUNT++))
        else
            echo "$line" >> "$TEMP_QUARANTINE"
            ((INVALID_COUNT++))
        fi
    done < "$BUS_FILE"
else
    # No jq, copy all
    cp "$BUS_FILE" "$TEMP_ROTATED"
    VALID_COUNT=$(wc -l < "$BUS_FILE")
fi

# Atomic rotation
TIMESTAMP=$(date +%H%M%S)
FINAL_ROTATED="${ARCHIVE_DIR}/message_bus_${DATE}_${TIMESTAMP}.jsonl"
FINAL_QUARANTINE="${QUARANTINE_DIR}/bus_corrupt_${DATE}_${TIMESTAMP}.jsonl"

[ -s "$TEMP_ROTATED" ] && mv "$TEMP_ROTATED" "$FINAL_ROTATED"
[ -s "$TEMP_QUARANTINE" ] && mv "$TEMP_QUARANTINE" "$FINAL_QUARANTINE"

# Cleanup
rm -f "$TEMP_ROTATED" "$TEMP_QUARANTINE"

# Truncate current bus
: > "$BUS_FILE"
chmod 644 "$BUS_FILE"

# Retention policy
find "$ARCHIVE_DIR" -name "message_bus_*.jsonl" -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true

# Log rotation event
TS=$(date -u +%FT%TZ)
EVENT_ID="sys-bus-rotation-${TS}"

cat <<JSON >> "$BUS_FILE"
{"ts":"${TS}","from":"System","to":["ALL"],"type":"STATUS","priority":"P2","correlation_id":"${EVENT_ID}","sop_compliance":{"sop_version":"${SOP_VERSION}"},"body":{"message":"Bus rotated successfully","valid_lines":${VALID_COUNT},"invalid_lines":${INVALID_COUNT},"archive":"${FINAL_ROTATED}"}}
JSON

echo "[SUCCESS] Bus rotation complete. Valid: ${VALID_COUNT}, Invalid: ${INVALID_COUNT}."

