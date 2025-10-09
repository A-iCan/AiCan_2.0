#!/usr/bin/env bash
set -euo pipefail

# Trinity Rollback Script
# Emergency rollback if deployment fails
# User Mandate: "make sure to increase monitoring when deploying new system!"

echo "🚨 TRINITY ROLLBACK INITIATED"
echo "="$(printf '=%.0s' {1..69})

SOCK_PATH="$HOME/.tmux/aican_trinity.sock"
SESSION="AICAN_TRINITY"

# Step 1: Kill Trinity tmux session
echo "Step 1: Terminating Trinity tmux session..."
if tmux -S "$SOCK_PATH" has-session -t "$SESSION" 2>/dev/null; then
    tmux -S "$SOCK_PATH" kill-session -t "$SESSION"
    echo "✅ Trinity session terminated"
else
    echo "ℹ️  Trinity session not found (may already be stopped)"
fi

# Step 2: Kill any orphaned processes
echo "Step 2: Cleaning up orphaned processes..."
pkill -f "p1_wrapper.sh" 2>/dev/null || true
pkill -f "p2_wrapper.sh" 2>/dev/null || true
pkill -f "p3_wrapper.sh" 2>/dev/null || true
pkill -f "ccli" 2>/dev/null || true
echo "✅ Orphaned processes cleaned"

# Step 3: Archive Trinity coordination files
echo "Step 3: Archiving Trinity coordination files..."
DEV="$HOME/DevAge"
COORD="$DEV/s23g/coordination"
ARCHIVE_DIR="$DEV/s23g/archives/trinity_rollback_$(date -u +%Y%m%d_%H%M%S)"
mkdir -p "$ARCHIVE_DIR"

# Move Trinity-related coordination files to archive
mv "$COORD"/P1_BOOTSTRAP*.json "$ARCHIVE_DIR/" 2>/dev/null || true
mv "$COORD"/P2_BOOTSTRAP*.json "$ARCHIVE_DIR/" 2>/dev/null || true
mv "$COORD"/P3_BOOTSTRAP*.json "$ARCHIVE_DIR/" 2>/dev/null || true
mv "$COORD"/P*_REGISTER*.txt "$ARCHIVE_DIR/" 2>/dev/null || true
mv "$COORD"/P*_ONLINE*.json "$ARCHIVE_DIR/" 2>/dev/null || true
echo "✅ Coordination files archived to: $ARCHIVE_DIR"

# Step 4: Create rollback report
echo "Step 4: Creating rollback report..."
OUTCOMES="$DEV/s23g/outcomes"
REPORT="$OUTCOMES/TRINITY_ROLLBACK_REPORT_$(date -u +%Y%m%dT%H%M%S).json"

cat > "$REPORT" <<EOF
{
  "experiment_id": "TRINITY_ROLLBACK_$(date +%s)",
  "protocol": "Emergency Rollback",
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "action": "Trinity deployment rolled back",
  "reason": "Manual rollback or monitoring alert",
  "steps_completed": [
    "Terminated Trinity tmux session",
    "Cleaned orphaned processes",
    "Archived coordination files",
    "Created rollback report"
  ],
  "archive_location": "$ARCHIVE_DIR",
  "system_state": "Rolled back to pre-Trinity configuration",
  "next_steps": [
    "Review monitoring reports in s23g/outcomes/",
    "Analyze failure root cause",
    "Fix issues before re-deployment",
    "Coordinate with CD before next attempt"
  ]
}
EOF

echo "✅ Rollback report: $(basename "$REPORT")"

# Step 5: Verify rollback
echo "Step 5: Verifying rollback..."
if tmux -S "$SOCK_PATH" has-session -t "$SESSION" 2>/dev/null; then
    echo "⚠️  WARNING: Trinity session still exists"
    exit 1
fi

if pgrep -f "p1_wrapper.sh" >/dev/null 2>&1; then
    echo "⚠️  WARNING: p1_wrapper processes still running"
    exit 1
fi

echo "✅ Rollback verification passed"

echo ""
echo "="$(printf '=%.0s' {1..69})
echo "✅ TRINITY ROLLBACK COMPLETE"
echo ""
echo "📄 Rollback report: $REPORT"
echo "📁 Archived files: $ARCHIVE_DIR"
echo ""
echo "Next steps:"
echo "  1. Review monitoring reports: ls -lt $OUTCOMES/TRINITY_*.json"
echo "  2. Analyze failure root cause"
echo "  3. Coordinate with CD before re-deployment"
echo ""
