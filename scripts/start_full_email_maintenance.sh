#!/bin/bash
# Start Full Email Maintenance System

echo "🤖 STARTING FULL EMAIL MAINTENANCE AGENT"
echo "========================================"

# Stop existing automation
if pgrep -f "automated_email_processor.py" > /dev/null; then
    echo "🛑 Stopping draft-only automation..."
    pkill -f "automated_email_processor.py"
    sleep 2
fi

# Start full maintenance agent
echo "🚀 Starting comprehensive email maintenance..."
echo "Features:"
echo "  ✅ Automatic email responses"
echo "  ✅ Smart email classification" 
echo "  ✅ Email organization & archiving"
echo "  ✅ Spam filtering & management"
echo "  ✅ Maintenance tasks"
echo ""

echo "Choose mode:"
echo "1. Run once (test mode)"
echo "2. Start continuous maintenance"
echo "3. Start in background"

read -p "Enter choice (1-3): " choice

case $choice in
    1)
        echo "🧪 Running test cycle..."
        python3 /Users/nguythe/AiCan_2.0/email_maintenance_agent.py --run-once
        ;;
    2)
        echo "🔄 Starting continuous maintenance..."
        python3 /Users/nguythe/AiCan_2.0/email_maintenance_agent.py --start-continuous
        ;;
    3)
        echo "🔄 Starting background maintenance..."
        nohup python3 /Users/nguythe/AiCan_2.0/email_maintenance_agent.py --start-continuous > /Users/nguythe/AiCan_2.0/logs/email_maintenance.log 2>&1 &
        echo "✅ Background maintenance started"
        echo "📋 View logs: tail -f /Users/nguythe/AiCan_2.0/logs/email_maintenance.log"
        ;;
    *)
        echo "Invalid choice"
        ;;
esac

echo ""
echo "📊 Email Maintenance Features:"
echo "• Auto-respond to account notifications"
echo "• Auto-respond to confirmations & receipts" 
echo "• Create drafts for business emails"
echo "• Manual approval for personal emails"
echo "• Archive old emails automatically"
echo "• Organize emails by sender & type"
echo ""
echo "📁 Sent emails logged to: /Users/nguythe/AiCan_2.0/data/email_sent/"
echo "🗂️  Archived emails: /Users/nguythe/AiCan_2.0/data/email_archive/"