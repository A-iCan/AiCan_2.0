#!/bin/bash
#
# launchd Daemon Audit Script
#
# Purpose: Identify and prune unused launchd daemons
# Authority: SOP v25.2 - Infrastructure Cleanup
# Created: 2025-11-19
#

LAUNCHD_DIR="$HOME/Library/LaunchAgents"
REPORT_FILE="/tmp/launchd_audit_$(date +%Y%m%d_%H%M%S).txt"

echo "=== launchd Daemon Audit ===" | tee "$REPORT_FILE"
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$REPORT_FILE"
echo "" | tee -a "$REPORT_FILE"

# Count active daemons
ACTIVE_PLISTS=$(ls -1 "$LAUNCHD_DIR"/*.plist 2>/dev/null | grep -v ".disabled" | wc -l | tr -d ' ')
DISABLED_PLISTS=$(ls -1 "$LAUNCHD_DIR"/*.plist.disabled 2>/dev/null | wc -l | tr -d ' ')
RUNNING_DAEMONS=$(launchctl list | grep com.aican | wc -l | tr -d ' ')

echo "📊 Summary:" | tee -a "$REPORT_FILE"
echo "  Active .plist files: $ACTIVE_PLISTS" | tee -a "$REPORT_FILE"
echo "  Disabled .plist files: $DISABLED_PLISTS" | tee -a "$REPORT_FILE"
echo "  Running daemons: $RUNNING_DAEMONS" | tee -a "$REPORT_FILE"
echo "" | tee -a "$REPORT_FILE"

if [ "$ACTIVE_PLISTS" -eq 0 ]; then
    echo "✅ No active launchd plists found" | tee -a "$REPORT_FILE"
    exit 0
fi

echo "🔍 Active launchd Daemons:" | tee -a "$REPORT_FILE"
echo "" | tee -a "$REPORT_FILE"

# List all active plists
for plist in "$LAUNCHD_DIR"/*.plist; do
    if [ -f "$plist" ]; then
        BASENAME=$(basename "$plist")
        LABEL=$(basename "$plist" .plist)

        # Check if loaded
        if launchctl list | grep -q "$LABEL"; then
            STATUS="🟢 LOADED"
            PID=$(launchctl list | grep "$LABEL" | awk '{print $1}')
        else
            STATUS="🔴 NOT LOADED"
            PID="N/A"
        fi

        # Get last modified date
        MODIFIED=$(stat -f "%Sm" -t "%Y-%m-%d" "$plist")

        echo "  $STATUS - $BASENAME" | tee -a "$REPORT_FILE"
        echo "    Path: $plist" | tee -a "$REPORT_FILE"
        echo "    PID: $PID" | tee -a "$REPORT_FILE"
        echo "    Modified: $MODIFIED" | tee -a "$REPORT_FILE"
        echo "" | tee -a "$REPORT_FILE"
    fi
done

echo "⚠️  RECOMMENDATION: Review active daemons and disable unused ones" | tee -a "$REPORT_FILE"
echo "" | tee -a "$REPORT_FILE"
echo "To disable a daemon:" | tee -a "$REPORT_FILE"
echo "  1. launchctl unload ~/Library/LaunchAgents/<daemon>.plist" | tee -a "$REPORT_FILE"
echo "  2. mv ~/Library/LaunchAgents/<daemon>.plist ~/Library/LaunchAgents/<daemon>.plist.disabled" | tee -a "$REPORT_FILE"
echo "" | tee -a "$REPORT_FILE"
echo "Report saved to: $REPORT_FILE" | tee -a "$REPORT_FILE"

exit 0
