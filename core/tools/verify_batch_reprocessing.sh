#!/bin/bash
# Batch Reprocessing Verification Script
# Created: 2025-10-06
# Purpose: Verify successful reprocessing of 6 CC batches

set -euo pipefail

OUTCOME_LOCKS_DIR="$HOME/DevAge/s23g/outcome_locks"
EXPECTED_LOCKS=18
RELAY_PID=34959

echo "=== BATCH REPROCESSING VERIFICATION ==="
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%S%z)"
echo ""

# Check relay is running
echo "1. Checking relay health..."
if ps -p "$RELAY_PID" > /dev/null 2>&1; then
    echo "   ✅ Relay running (PID $RELAY_PID)"
    ps -p "$RELAY_PID" -o pid,etime,%cpu,%mem,command | tail -1
else
    echo "   ❌ RELAY DOWN - Reprocessing cannot proceed"
    exit 1
fi
echo ""

# Count outcome locks generated
echo "2. Counting outcome locks..."
LOCK_COUNT=$(find "$OUTCOME_LOCKS_DIR" -name '*20251006*.json' -type f 2>/dev/null | wc -l | tr -d ' ')
echo "   Found: $LOCK_COUNT outcome locks"
echo "   Expected: $EXPECTED_LOCKS outcome locks"

if [ "$LOCK_COUNT" -ge "$EXPECTED_LOCKS" ]; then
    echo "   ✅ Outcome lock target met or exceeded"
else
    echo "   ⚠️  Only $LOCK_COUNT/$EXPECTED_LOCKS outcome locks generated"
fi
echo ""

# Verify specific critical outcome locks
echo "3. Checking critical outcome locks..."
CRITICAL_LOCKS=(
    "FIX_RELAY_COMPLETE_20251006.json"
    "ACTIVITY_LOGGER_DEPLOYED_20251006.json"
    "outcome_MONITORING_DEPLOYED_20251006.json"
    "outcome_RELAY_V2_SPEC_20251006.json"
)

CRITICAL_FOUND=0
for lock in "${CRITICAL_LOCKS[@]}"; do
    if [ -f "$OUTCOME_LOCKS_DIR/$lock" ]; then
        echo "   ✅ $lock"
        CRITICAL_FOUND=$((CRITICAL_FOUND + 1))
    else
        echo "   ❌ MISSING: $lock"
    fi
done
echo "   Critical locks found: $CRITICAL_FOUND/${#CRITICAL_LOCKS[@]}"
echo ""

# Check for error files
echo "4. Scanning for error indicators..."
ERROR_COUNT=$(find "$OUTCOME_LOCKS_DIR" -name '*ERROR*.json' -o -name '*FAILED*.json' 2>/dev/null | wc -l | tr -d ' ')
if [ "$ERROR_COUNT" -eq 0 ]; then
    echo "   ✅ No error files detected"
else
    echo "   ⚠️  Found $ERROR_COUNT error files"
    find "$OUTCOME_LOCKS_DIR" -name '*ERROR*.json' -o -name '*FAILED*.json' 2>/dev/null | head -5
fi
echo ""

# Final verdict
echo "=== FINAL VERDICT ==="
if [ "$LOCK_COUNT" -ge "$EXPECTED_LOCKS" ] && [ "$CRITICAL_FOUND" -eq "${#CRITICAL_LOCKS[@]}" ] && [ "$ERROR_COUNT" -eq 0 ]; then
    echo "✅ BATCH REPROCESSING SUCCESSFUL"
    echo "   - All outcome locks generated: $LOCK_COUNT/$EXPECTED_LOCKS"
    echo "   - All critical locks present: $CRITICAL_FOUND/${#CRITICAL_LOCKS[@]}"
    echo "   - No errors detected"
    echo "   - Relay still healthy"
    exit 0
else
    echo "⚠️  BATCH REPROCESSING INCOMPLETE"
    echo "   - Outcome locks: $LOCK_COUNT/$EXPECTED_LOCKS"
    echo "   - Critical locks: $CRITICAL_FOUND/${#CRITICAL_LOCKS[@]}"
    echo "   - Errors: $ERROR_COUNT"
    exit 1
fi
