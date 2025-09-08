#!/bin/bash
# Automated Email Response System Launcher

set -e

SCRIPT_DIR="/Users/nguythe/AiCan_2.0"
LOG_DIR="$SCRIPT_DIR/logs"
CONFIG_DIR="$SCRIPT_DIR/config"

# Create necessary directories
mkdir -p "$LOG_DIR" "$CONFIG_DIR" "$SCRIPT_DIR/data/email_drafts"

echo "🚀 Starting Automated Email Response System"
echo "=" * 50

# Check if configuration exists
if [ ! -f "$CONFIG_DIR/email_automation.json" ]; then
    echo "⚙️  Setting up email automation for the first time..."
    python3 "$SCRIPT_DIR/automated_email_setup.py"
fi

# Test connections
echo "🔍 Testing email connections..."
python3 "$SCRIPT_DIR/automated_email_processor.py" --setup-test

# Ask user preference
echo ""
echo "Choose automation mode:"
echo "1. Continuous monitoring (runs in background)"
echo "2. Single run (check once and exit)"
echo "3. Start continuous monitoring in background"

read -p "Enter choice (1-3): " choice

case $choice in
    1)
        echo "🔄 Starting continuous monitoring..."
        python3 "$SCRIPT_DIR/automated_email_processor.py" --start-automation
        ;;
    2)
        echo "📧 Running single email check..."
        python3 "$SCRIPT_DIR/automated_email_processor.py" --run-once
        echo "✅ Check complete. Drafts saved to: $SCRIPT_DIR/data/email_drafts/"
        ;;
    3)
        echo "🔄 Starting background monitoring..."
        nohup python3 "$SCRIPT_DIR/automated_email_processor.py" --start-automation > "$LOG_DIR/email_automation.log" 2>&1 &
        echo "✅ Background automation started. Check logs: tail -f $LOG_DIR/email_automation.log"
        ;;
    *)
        echo "Invalid choice. Exiting."
        exit 1
        ;;
esac

echo ""
echo "📁 Draft responses are saved to: $SCRIPT_DIR/data/email_drafts/"
echo "📋 View logs: tail -f $LOG_DIR/email_automation.log"
echo "🔧 Edit config: $CONFIG_DIR/email_automation.json"
