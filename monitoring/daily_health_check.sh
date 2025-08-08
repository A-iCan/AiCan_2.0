#!/bin/bash

# Daily Health Check Script
DATE=$(date +%Y%m%d)
TIME=$(date +%H%M%S)
REPORT_FILE="/Users/nguythe/AiCan_2.0/monitoring/daily_reports/health_report_${DATE}_${TIME}.json"
LOG_FILE="/Users/nguythe/AiCan_2.0/monitoring/logs/daily_check_${DATE}.log"

echo "Running daily health check at $(date)" >> "$LOG_FILE"

# Run health check
cd /Users/nguythe/AiCan_2.0
python openai_integration_health_check.py --autofix >> "$LOG_FILE" 2>&1

# Check if monitoring is running
if ! pgrep -f "auto_capture_extension_output.py" > /dev/null; then
    echo "Restarting monitoring..." >> "$LOG_FILE"
    python auto_capture_extension_output.py &
fi

# Check if workflow is running
if ! pgrep -f "openai_aican_workflow_integration.py" > /dev/null; then
    echo "Restarting workflow integration..." >> "$LOG_FILE"
    python openai_aican_workflow_integration.py &
fi

# Run the 88-point test suite
echo "Running comprehensive test suite..." >> "$LOG_FILE"
python critical_integration_test_88.py 2>&1 | tail -5 >> "$LOG_FILE"

# Generate summary
echo "Daily check completed at $(date)" >> "$LOG_FILE"

# Send notification if there are issues
if grep -q "Failed" "$LOG_FILE"; then
    echo "⚠️ Issues detected in daily health check. Check $LOG_FILE for details."
fi
