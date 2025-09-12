#!/usr/bin/env bash
# Continuous Dynamic Profiles monitoring
set -euo pipefail

PROFILES_DIR="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
LOG_FILE="$HOME/AiCan_2.0/logs/profile-monitor.log"

# Check for iTerm2 errors in Console.app logs
ERRORS=$(log show --last 5m --predicate 'process == "iTerm2" AND composedMessage CONTAINS "Dynamic Profiles"' 2>/dev/null | wc -l)

if [ "$ERRORS" -gt 0 ]; then
    echo "[$(date -Iseconds)] WARNING: $ERRORS Dynamic Profile errors detected" >> "$LOG_FILE"
    # Auto-fix by running the troubleshooter
    "$HOME/AiCan_2.0/scripts/automation/fix-dynamic-profiles.sh" >> "$LOG_FILE" 2>&1
else
    echo "[$(date -Iseconds)] INFO: No Dynamic Profile errors detected" >> "$LOG_FILE"
fi
