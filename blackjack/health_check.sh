#!/usr/bin/env bash
#
# Blackjack Health Check Script
#
# Purpose: Verify Blackjack application is operational
# Usage: ./health_check.sh
#
# Exit codes:
#   0 - All systems operational
#   1 - Critical failure detected
#   2 - Warning state (degraded but functional)
#
# Framework: AiCan Dev Scientific Method
# Authority: Standard Operating Procedure v24.1

set -euo pipefail

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Change to project root
cd "$PROJECT_ROOT"

echo "========================================================================"
echo "BLACKJACK HEALTH CHECK"
echo "========================================================================"
echo "Checking system health..."
echo ""

# Exit codes
EXIT_OK=0
EXIT_CRITICAL=1
EXIT_WARNING=2

# Health status
HEALTH_STATUS="HEALTHY"
EXIT_CODE=$EXIT_OK

# Check 1: Database exists
echo "[Check 1] Database existence"
if [ -f "automation/deployment/phase1a_state.db" ]; then
    echo "  ✅ PASS: Database exists"
else
    echo "  ❌ FAIL: Database not found"
    HEALTH_STATUS="CRITICAL"
    EXIT_CODE=$EXIT_CRITICAL
fi

# Check 2: Database tables
echo ""
echo "[Check 2] Database tables"
TABLES=$(sqlite3 automation/deployment/phase1a_state.db "SELECT name FROM sqlite_master WHERE type='table';" 2>/dev/null || echo "")
if echo "$TABLES" | grep -q "feature_flags"; then
    echo "  ✅ PASS: feature_flags table exists"
else
    echo "  ❌ FAIL: feature_flags table missing"
    HEALTH_STATUS="CRITICAL"
    EXIT_CODE=$EXIT_CRITICAL
fi

if echo "$TABLES" | grep -q "monitoring_metrics"; then
    echo "  ✅ PASS: monitoring_metrics table exists"
else
    echo "  ❌ FAIL: monitoring_metrics table missing"
    HEALTH_STATUS="CRITICAL"
    EXIT_CODE=$EXIT_CRITICAL
fi

if echo "$TABLES" | grep -q "rollback_events"; then
    echo "  ✅ PASS: rollback_events table exists"
else
    echo "  ❌ FAIL: rollback_events table missing"
    HEALTH_STATUS="CRITICAL"
    EXIT_CODE=$EXIT_CRITICAL
fi

# Check 3: Feature flag state
echo ""
echo "[Check 3] Feature flag configuration"
FLAG_STATE=$(sqlite3 automation/deployment/phase1a_state.db "SELECT enabled FROM feature_flags WHERE name='mvp_hyp_hit_14_enabled' ORDER BY changed_at DESC LIMIT 1;" 2>/dev/null || echo "")
if [ -n "$FLAG_STATE" ]; then
    if [ "$FLAG_STATE" = "1" ]; then
        echo "  ✅ PASS: Feature flag configured (ENABLED)"
    else
        echo "  ✅ PASS: Feature flag configured (DISABLED)"
    fi
else
    echo "  ⚠️  WARNING: No feature flag configuration found (will use default)"
    if [ "$HEALTH_STATUS" != "CRITICAL" ]; then
        HEALTH_STATUS="WARNING"
        EXIT_CODE=$EXIT_WARNING
    fi
fi

# Check 4: Python imports
echo ""
echo "[Check 4] Python module imports"
IMPORT_TEST=$(python3 -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
try:
    from blackjack.core.game_engine import BlackjackGame
    from phase1a_mvp_deployment import Phase1aMVPDeployment
    print('OK')
except Exception as e:
    print(f'ERROR: {e}')
" 2>&1)

if [ "$IMPORT_TEST" = "OK" ]; then
    echo "  ✅ PASS: All Python modules import successfully"
else
    echo "  ❌ FAIL: Python import error: $IMPORT_TEST"
    HEALTH_STATUS="CRITICAL"
    EXIT_CODE=$EXIT_CRITICAL
fi

# Check 5: Quick functional test (10 hands)
echo ""
echo "[Check 5] Functional test (10 hands)"
FUNC_TEST=$(python3 -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
try:
    from blackjack.core.game_engine import BlackjackGame
    game = BlackjackGame(num_decks=1, feature_flag_db_path='automation/deployment/phase1a_state.db')
    stats = game.play_session(num_hands=10, seed=42)
    if stats['hands_played'] == 10:
        print('OK')
    else:
        print(f'ERROR: Expected 10 hands, got {stats[\"hands_played\"]}')
except Exception as e:
    print(f'ERROR: {e}')
" 2>&1)

if [ "$FUNC_TEST" = "OK" ]; then
    echo "  ✅ PASS: Game engine functional (10 hands played successfully)"
else
    echo "  ❌ FAIL: Functional test failed: $FUNC_TEST"
    HEALTH_STATUS="CRITICAL"
    EXIT_CODE=$EXIT_CRITICAL
fi

# Check 6: Monitoring metrics
echo ""
echo "[Check 6] Monitoring system"
METRIC_COUNT=$(sqlite3 automation/deployment/phase1a_state.db "SELECT COUNT(*) FROM monitoring_metrics;" 2>/dev/null || echo "0")
if [ "$METRIC_COUNT" -gt 0 ]; then
    echo "  ✅ PASS: Monitoring system has $METRIC_COUNT recorded metrics"
else
    echo "  ℹ️  INFO: No monitoring metrics yet (system is new)"
fi

# Check 7: Rollback system
echo ""
echo "[Check 7] Rollback system"
ROLLBACK_COUNT=$(sqlite3 automation/deployment/phase1a_state.db "SELECT COUNT(*) FROM rollback_events;" 2>/dev/null || echo "0")
if [ "$ROLLBACK_COUNT" -eq 0 ]; then
    echo "  ✅ PASS: No rollbacks triggered (system stable)"
else
    echo "  ⚠️  WARNING: $ROLLBACK_COUNT rollback event(s) recorded"
    echo "    Check 'SELECT * FROM rollback_events' for details"
    if [ "$HEALTH_STATUS" != "CRITICAL" ]; then
        HEALTH_STATUS="WARNING"
        EXIT_CODE=$EXIT_WARNING
    fi
fi

# Final summary
echo ""
echo "========================================================================"
if [ "$HEALTH_STATUS" = "HEALTHY" ]; then
    echo "✅ SYSTEM STATUS: HEALTHY"
    echo "All checks passed - Blackjack application is fully operational"
elif [ "$HEALTH_STATUS" = "WARNING" ]; then
    echo "⚠️  SYSTEM STATUS: WARNING"
    echo "System is functional but degraded - check warnings above"
else
    echo "❌ SYSTEM STATUS: CRITICAL"
    echo "System is not operational - check failures above"
fi
echo "========================================================================"

exit $EXIT_CODE
