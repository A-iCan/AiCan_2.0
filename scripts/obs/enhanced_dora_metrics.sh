#!/usr/bin/env bash
set -Eeuo pipefail

# Enhanced DORA Metrics v6.1 - Adding Lead Time and MTTR calculation
# Based on scientific analysis from automation assessment

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${REPO_ROOT:-$(cd "$SCRIPT_DIR/../.." && pwd)}"
source "$REPO_ROOT/scripts/lib/log.sh" 2>/dev/null || true

STATE_DB="$REPO_ROOT/state/db/s2_flows.db"

if [[ ! -f "$STATE_DB" ]]; then
    echo "⚠️ State database not found: $STATE_DB"
    echo "Run flows to generate data for DORA metrics"
    exit 1
fi

echo "=== Enhanced DORA Metrics Report v6.1 ==="
echo "Generated: $(date)"
echo "Database: $STATE_DB"
echo

# Basic Flow Counts
TOTAL=$(sqlite3 "$STATE_DB" "SELECT COUNT(*) FROM flows;" 2>/dev/null || echo "0")
COMPLETE=$(sqlite3 "$STATE_DB" "SELECT COUNT(*) FROM flows WHERE status='COMPLETE';" 2>/dev/null || echo "0")
FAILED=$(sqlite3 "$STATE_DB" "SELECT COUNT(*) FROM flows WHERE status='FAILED';" 2>/dev/null || echo "0")
RUNNING=$(sqlite3 "$STATE_DB" "SELECT COUNT(*) FROM flows WHERE status='RUNNING';" 2>/dev/null || echo "0")

echo "📊 Flow Summary:"
echo "  Total flows: $TOTAL"
echo "  Completed: $COMPLETE"
echo "  Failed: $FAILED"
echo "  Currently running: $RUNNING"
echo

# Deployment Frequency (existing from original DORA script)
DEPLOYMENTS_7D=$(sqlite3 "$STATE_DB" "
SELECT COUNT(*) FROM flows 
WHERE status='COMPLETE' 
  AND started_at > datetime('now', '-7 days')
;" 2>/dev/null || echo "0")

echo "🚀 1. Deployment Frequency (7 days):"
echo "  Completed deployments: $DEPLOYMENTS_7D"
if [[ $DEPLOYMENTS_7D -gt 0 ]]; then
    FREQ_PER_DAY=$(echo "scale=2; $DEPLOYMENTS_7D / 7" | bc -l 2>/dev/null || echo "0.0")
    echo "  Average per day: $FREQ_PER_DAY"
    if (( $(echo "$FREQ_PER_DAY >= 1" | bc -l) )); then
        echo "  Rating: ⭐ Elite (Daily+)"
    elif (( $(echo "$FREQ_PER_DAY >= 0.14" | bc -l) )); then
        echo "  Rating: ✅ High (Weekly)"
    else
        echo "  Rating: ⚠️ Medium/Low"
    fi
else
    echo "  Rating: 📊 No data"
fi
echo

# Lead Time for Changes (NEW in v6.1)
echo "⏱️ 2. Lead Time for Changes:"
AVG_LEAD_TIME=$(sqlite3 "$STATE_DB" "
SELECT AVG(
    (julianday(H2.ts) - julianday(H1.ts)) * 24 * 60 * 60
) as avg_seconds
FROM flows F
JOIN history H1 ON F.id = H1.flow_id AND H1.step = 'T1_INIT'
JOIN history H2 ON F.id = H2.flow_id AND H2.step = 'T1_FINISH'
WHERE F.status = 'COMPLETE'
  AND H1.ts IS NOT NULL AND H2.ts IS NOT NULL;
" 2>/dev/null || echo "")

if [[ -n "$AVG_LEAD_TIME" && "$AVG_LEAD_TIME" != "NULL" && "$AVG_LEAD_TIME" != "" ]]; then
    LEAD_TIME_INT=$(printf "%.0f" "$AVG_LEAD_TIME")
    LEAD_TIME_MIN=$(echo "scale=1; $AVG_LEAD_TIME / 60" | bc -l 2>/dev/null || echo "0")
    echo "  Average lead time: ${LEAD_TIME_MIN} minutes (${LEAD_TIME_INT}s)"
    
    if (( $(echo "$AVG_LEAD_TIME < 3600" | bc -l) )); then
        echo "  Rating: ⭐ Elite (<1 hour)"
    elif (( $(echo "$AVG_LEAD_TIME < 86400" | bc -l) )); then
        echo "  Rating: ✅ High (<1 day)"
    elif (( $(echo "$AVG_LEAD_TIME < 604800" | bc -l) )); then
        echo "  Rating: ⚠️ Medium (<1 week)"
    else
        echo "  Rating: 🐌 Low (>1 week)"
    fi
else
    echo "  Average lead time: No completed flows with timing data"
    echo "  Rating: 📊 No data"
fi
echo

# Mean Time to Recovery (NEW in v6.1) 
echo "🚑 3. Mean Time to Recovery:"
AVG_MTTR=$(sqlite3 "$STATE_DB" "
SELECT AVG(
    (julianday(H_RECOVER.ts) - julianday(H_FAIL.ts)) * 24 * 60 * 60
) as avg_seconds
FROM history H_FAIL
JOIN history H_RECOVER ON H_FAIL.flow_id = H_RECOVER.flow_id
WHERE H_FAIL.step = 'T1_TRAP' AND H_FAIL.status = 'FAILED'
  AND H_RECOVER.step = 'T1_FINISH' AND H_RECOVER.status = 'COMPLETE'
  AND H_RECOVER.ts > H_FAIL.ts;
" 2>/dev/null || echo "")

if [[ -n "$AVG_MTTR" && "$AVG_MTTR" != "NULL" && "$AVG_MTTR" != "" ]]; then
    MTTR_INT=$(printf "%.0f" "$AVG_MTTR")
    MTTR_MIN=$(echo "scale=1; $AVG_MTTR / 60" | bc -l 2>/dev/null || echo "0")
    echo "  Average recovery time: ${MTTR_MIN} minutes (${MTTR_INT}s)"
    
    if (( $(echo "$AVG_MTTR < 3600" | bc -l) )); then
        echo "  Rating: ⭐ Elite (<1 hour)"
    elif (( $(echo "$AVG_MTTR < 14400" | bc -l) )); then
        echo "  Rating: ✅ High (<4 hours)"
    elif (( $(echo "$AVG_MTTR < 86400" | bc -l) )); then
        echo "  Rating: ⚠️ Medium (<1 day)"
    else
        echo "  Rating: 🐌 Low (>1 day)"
    fi
else
    echo "  Average recovery time: No failure-recovery cycles detected"
    echo "  Rating: 📊 No data (or no failures recovered)"
fi
echo

# Change Failure Rate
echo "💥 4. Change Failure Rate:"
if [[ $TOTAL -gt 0 ]]; then
    FAILURE_RATE=$(echo "scale=2; $FAILED * 100 / $TOTAL" | bc -l 2>/dev/null || echo "0")
    echo "  Failure rate: ${FAILURE_RATE}% ($FAILED/$TOTAL)"
    
    if (( $(echo "$FAILURE_RATE <= 5" | bc -l) )); then
        echo "  Rating: ⭐ Elite (0-5%)"
    elif (( $(echo "$FAILURE_RATE <= 15" | bc -l) )); then
        echo "  Rating: ✅ High (5-15%)"
    elif (( $(echo "$FAILURE_RATE <= 30" | bc -l) )); then
        echo "  Rating: ⚠️ Medium (15-30%)"
    else
        echo "  Rating: 🔥 Low (>30%)"
    fi
else
    echo "  Failure rate: No flows to analyze"
    echo "  Rating: 📊 No data"
fi
echo

# Recent Flow Activity (for observability)
echo "📋 Recent Flow Activity (last 5):"
sqlite3 "$STATE_DB" "
SELECT 
    substr(id, 1, 12) as flow_id,
    status,
    current_step,
    substr(started_at, 1, 19) as started,
    substr(updated_at, 1, 19) as updated
FROM flows 
ORDER BY started_at DESC 
LIMIT 5;
" 2>/dev/null | while IFS='|' read -r flow_id status step started updated; do
    echo "  $flow_id | $status | $step | $started"
done || echo "  No flow data available"

echo
echo "=== DORA Assessment Summary ==="
echo "🎯 Based on Google DORA research benchmarks:"
echo "   Elite: Deploy daily+, Lead time <1h, MTTR <1h, Failure rate 0-5%"
echo "   High:  Deploy weekly+, Lead time <1d, MTTR <4h, Failure rate 5-15%"
echo "   Medium: Deploy monthly+, Lead time <1w, MTTR <1d, Failure rate 15-30%"
echo
echo "📊 For more detailed metrics, check:"
echo "   Flow database: $STATE_DB"
echo "   Prometheus metrics: http://localhost:5678/metrics"
echo "   System health: node cursor-aican-helper.js status"
# Industry-Standard DORA Terminology (v7.1 Enhancement)
print_dora_standards() {
    echo ""
    echo "📊 DORA Metrics - Industry Standard Definitions:"
    echo "   1. Deployment Frequency: How often flows are completed successfully"
    echo "   2. Lead Time for Changes: Time from flow start to completion"
    echo "   3. Change Failure Rate: Percentage of flows that fail or require fixes"
    echo "   4. Time to Restore Service: Mean time to resolve failed flows"
    echo ""
    echo "🎯 Current S² Platform Alignment:"
    echo "   - Flow Completion Rate → Deployment Frequency"
    echo "   - Flow Duration → Lead Time for Changes"
    echo "   - Flow Failure Rate → Change Failure Rate"
    echo "   - Flow Recovery Time → Time to Restore Service"
}

# Call the new function
print_dora_standards

# Google DORA Research Standard Terminology (v7.2 Enhancement)
print_google_dora_standards() {
    echo ""
    echo "📊 Google DORA Research - Standard Metric Definitions:"
    echo ""
    echo "1. Deployment Frequency"
    echo "   Definition: How often an organization successfully releases to production"
    echo "   S² Mapping: Number of completed flows per time period"
    echo ""
    echo "2. Lead Time for Changes" 
    echo "   Definition: The amount of time it takes a commit to get into production"
    echo "   S² Mapping: Time from flow initiation to completion"
    echo ""
    echo "3. Change Failure Rate"
    echo "   Definition: The percentage of deployments causing a failure in production"
    echo "   S² Mapping: Percentage of flows that fail or require remediation"
    echo ""
    echo "4. Time to Restore Service"
    echo "   Definition: How long it takes to recover from a failure in production"
    echo "   S² Mapping: Time to resolve failed flows and restore functionality"
    echo ""
    echo "🎯 S² DORA Performance Classification:"
    echo "   Elite:    DF > Daily, LT < 1 hour, CFR < 15%, MTTR < 1 hour"
    echo "   High:     DF Weekly-Monthly, LT 1 day-1 week, CFR 16-30%, MTTR < 1 day"
    echo "   Medium:   DF Monthly-Biannual, LT 1 week-1 month, CFR 16-30%, MTTR < 1 week"
    echo "   Low:      DF < Biannual, LT > 1 month, CFR > 30%, MTTR > 1 week"
}

# Call the enhanced standards function
print_google_dora_standards
