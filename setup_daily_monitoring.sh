#!/bin/bash

# Daily Health Monitoring Setup for OpenAI Integration
# Sets up automated daily checks and reports

echo "🔧 Setting up Daily Health Monitoring for OpenAI Integration"
echo "==========================================================="

# Create monitoring directory
MONITOR_DIR="/Users/nguythe/AiCan_2.0/monitoring"
mkdir -p "$MONITOR_DIR/daily_reports"
mkdir -p "$MONITOR_DIR/logs"

# Create the daily monitoring script
cat > "$MONITOR_DIR/daily_health_check.sh" << 'EOF'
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
EOF

chmod +x "$MONITOR_DIR/daily_health_check.sh"

# Create Python notification script
cat > "$MONITOR_DIR/send_health_summary.py" << 'EOF'
#!/usr/bin/env python3
"""Send daily health summary"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

def get_latest_health_report():
    """Get the most recent health report"""
    reports_dir = Path("/Users/nguythe/AiCan_2.0/health_reports")
    if not reports_dir.exists():
        return None
    
    latest_file = reports_dir / "latest_health_report.json"
    if latest_file.exists():
        with open(latest_file) as f:
            return json.load(f)
    return None

def get_test_results():
    """Get latest test results"""
    test_files = list(Path("/Users/nguythe/AiCan_2.0").glob("test_results_88_*.json"))
    if not test_files:
        return None
    
    latest_test = max(test_files, key=lambda p: p.stat().st_mtime)
    with open(latest_test) as f:
        return json.load(f)

def generate_summary():
    """Generate daily summary"""
    health = get_latest_health_report()
    tests = get_test_results()
    
    summary = {
        "date": datetime.now().isoformat(),
        "health_score": health.get("health_score", 0) if health else 0,
        "test_score": tests.get("percentage", 0) if tests else 0,
        "status": "operational" if (health and health.get("health_score", 0) > 80) else "degraded"
    }
    
    # Save summary
    summary_file = Path("/Users/nguythe/AiCan_2.0/monitoring/daily_reports") / f"summary_{datetime.now().strftime('%Y%m%d')}.json"
    with open(summary_file, "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"📊 Daily Summary - {datetime.now().strftime('%Y-%m-%d')}")
    print(f"Health Score: {summary['health_score']:.0f}%")
    print(f"Test Score: {summary['test_score']:.0f}%")
    print(f"Status: {summary['status'].upper()}")
    
    return summary

if __name__ == "__main__":
    generate_summary()
EOF

chmod +x "$MONITOR_DIR/send_health_summary.py"

# Add to crontab (daily at 2 AM)
CRON_CMD="0 2 * * * $MONITOR_DIR/daily_health_check.sh"
SUMMARY_CMD="0 8 * * * cd /Users/nguythe/AiCan_2.0 && python $MONITOR_DIR/send_health_summary.py"

# Check if cron jobs already exist
crontab -l 2>/dev/null | grep -q "daily_health_check.sh"
if [ $? -ne 0 ]; then
    (crontab -l 2>/dev/null; echo "$CRON_CMD") | crontab -
    echo "✅ Added daily health check to crontab (2 AM daily)"
else
    echo "⚠️ Daily health check already in crontab"
fi

crontab -l 2>/dev/null | grep -q "send_health_summary.py"
if [ $? -ne 0 ]; then
    (crontab -l 2>/dev/null; echo "$SUMMARY_CMD") | crontab -
    echo "✅ Added daily summary to crontab (8 AM daily)"
else
    echo "⚠️ Daily summary already in crontab"
fi

# Create manual run script
cat > "$MONITOR_DIR/run_now.sh" << 'EOF'
#!/bin/bash
echo "🏃 Running health check manually..."
/Users/nguythe/AiCan_2.0/monitoring/daily_health_check.sh
echo "📊 Generating summary..."
cd /Users/nguythe/AiCan_2.0 && python /Users/nguythe/AiCan_2.0/monitoring/send_health_summary.py
echo "✅ Manual check complete!"
EOF

chmod +x "$MONITOR_DIR/run_now.sh"

echo ""
echo "✅ Daily Monitoring Setup Complete!"
echo ""
echo "📅 Schedule:"
echo "  - Health check: Daily at 2:00 AM"
echo "  - Summary report: Daily at 8:00 AM"
echo ""
echo "📁 Monitoring Directory: $MONITOR_DIR"
echo ""
echo "🏃 Manual Commands:"
echo "  - Run now: $MONITOR_DIR/run_now.sh"
echo "  - View logs: ls -la $MONITOR_DIR/logs/"
echo "  - View reports: ls -la $MONITOR_DIR/daily_reports/"
echo ""
echo "📊 Current cron jobs:"
crontab -l 2>/dev/null | grep -E "(daily_health_check|send_health_summary)" || echo "  None configured"