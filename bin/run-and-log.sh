#!/usr/bin/env bash
set -euo pipefail

# Verifiable Execution Engine - SOP v18
# Executes commands and generates Verifiable Action Records (VARs)

# Configuration
AGENT_ID="${AGENT_ID:-UNKNOWN}"
CORRELATION_ID="${CORRELATION_ID:-none}"
VAR_BUS="/home/runner/work/AiCan_2.0/AiCan_2.0/DevAge/bus/var_bus.jsonl"

# Ensure bus directory exists
mkdir -p "$(dirname "$VAR_BUS")"

# Capture command
if [ $# -eq 0 ]; then
  echo "Usage: run-and-log.sh <command> [args...]" >&2
  exit 1
fi

COMMAND="$*"

# Capture start timestamp
START_TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Create temporary files for stdout and stderr
STDOUT_FILE=$(mktemp)
STDERR_FILE=$(mktemp)

# Execute command and capture output
set +e
eval "$COMMAND" > "$STDOUT_FILE" 2> "$STDERR_FILE"
EXIT_CODE=$?
set -e

# Capture end timestamp
END_TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# Generate Verifiable Action Record (VAR) using Python
VAR_JSON=$(COMMAND="$COMMAND" AGENT_ID="$AGENT_ID" CORRELATION_ID="$CORRELATION_ID" \
           START_TS="$START_TS" END_TS="$END_TS" EXIT_CODE="$EXIT_CODE" \
           STDOUT_FILE="$STDOUT_FILE" STDERR_FILE="$STDERR_FILE" \
           python3 <<'EOF'
import json
import os

# Read from environment
agent_id = os.environ["AGENT_ID"]
correlation_id = os.environ["CORRELATION_ID"]
command = os.environ["COMMAND"]
start_ts = os.environ["START_TS"]
end_ts = os.environ["END_TS"]
exit_code = int(os.environ["EXIT_CODE"])
stdout_file = os.environ["STDOUT_FILE"]
stderr_file = os.environ["STDERR_FILE"]

# Read output files
with open(stdout_file, "r") as f:
    stdout_content = f.read()[:10000]
with open(stderr_file, "r") as f:
    stderr_content = f.read()[:10000]

var = {
    "agent_id": agent_id,
    "correlation_id": correlation_id,
    "command": command,
    "start_ts": start_ts,
    "end_ts": end_ts,
    "exit_code": exit_code,
    "stdout": stdout_content,
    "stderr": stderr_content,
    "artifacts": []
}
print(json.dumps(var))
EOF
)

# Clean up temp files
rm -f "$STDOUT_FILE" "$STDERR_FILE"

# Atomically append to VAR bus (use flock for safety)
(
  flock -x 200
  echo "$VAR_JSON" >> "$VAR_BUS"
) 200>"$VAR_BUS.lock"

# Exit with original command's exit code
exit $EXIT_CODE
