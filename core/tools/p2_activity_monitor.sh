#!/usr/bin/env bash
# P2 Activity Monitor - Central visibility for all CD/CC operations

set -euo pipefail

LOG_FILE="$HOME/DevAge/s23g/logs/p2_activity_$(date +%Y%m%d).log"
COORD_DIR="$HOME/DevAge/s23g/coordination"

echo "🖥️  P2 Activity Monitor Started - $(date)" | tee -a "$LOG_FILE"
echo "Monitoring: Coordination files, Agent activity, Background tasks" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Watch coordination directory for new files
fswatch -0 "$COORD_DIR" | while read -d "" file; do
    if [[ "$file" == *.json ]]; then
        echo "[$(date '+%H:%M:%S')] 📄 $(basename "$file")" | tee -a "$LOG_FILE"
        
        # Extract key info
        if command -v jq >/dev/null 2>&1; then
            jq -r '.from_agent + " → " + .to_agent + ": " + .executive_summary.issue // .coordination_type' "$file" 2>/dev/null | tee -a "$LOG_FILE" || true
        fi
        echo "" | tee -a "$LOG_FILE"
    fi
done
