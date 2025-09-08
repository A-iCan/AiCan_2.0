#!/bin/bash
# Quick Email Automation Status Check

echo "📧 EMAIL AUTOMATION STATUS"
echo "=========================="

# Check if automation is running
if pgrep -f "automated_email_processor.py" > /dev/null; then
    echo "✅ Automation: RUNNING"
    echo "📊 Process ID: $(pgrep -f automated_email_processor.py)"
else
    echo "❌ Automation: STOPPED"
fi

# Count drafts
DRAFT_COUNT=$(find /Users/nguythe/AiCan_2.0/data/email_drafts -name "*.json" 2>/dev/null | wc -l)
echo "📧 Total Drafts: $DRAFT_COUNT"

# Show recent activity
echo ""
echo "📋 Recent Activity (last 3 lines):"
tail -3 /Users/nguythe/AiCan_2.0/logs/email_automation.log 2>/dev/null || echo "No logs found"

echo ""
echo "⚡ Quick Commands:"
echo "Dashboard: python3 email_dashboard.py"
echo "View Drafts: python3 view_email_drafts.py --recent"
echo "Stop Automation: pkill -f automated_email_processor.py"
