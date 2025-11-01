#!/bin/bash
"""
Schedule Google Drive Archival Backups
Sets up daily/weekly backup schedule via launchd (macOS) or cron (Linux)
"""

# Configuration
SCRIPT_PATH="/Users/nguythe/DevAge/bin/archive_to_gdrive.py"
PYTHON="/usr/bin/python3"
LOG_FILE="/Users/nguythe/DevAge/logs/gdrive_archival_cron.log"
SCHEDULE="daily"  # daily or weekly

echo "Scheduling Google Drive archival backups..."

# Check if script exists
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ Script not found: $SCRIPT_PATH"
    exit 1
fi

# Detect OS
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS - use launchd
    PLIST_PATH="$HOME/Library/LaunchAgents/com.aican.gdrive-archival.plist"

    echo "Setting up launchd service for macOS..."

    # Create plist file
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$PLIST_PATH" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aican.gdrive-archival</string>

    <key>ProgramArguments</key>
    <array>
        <string>PYTHON_PLACEHOLDER</string>
        <string>SCRIPT_PLACEHOLDER</string>
    </array>

    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>2</integer>
        <key>Minute</key>
        <integer>0</integer>
        <key>Weekday</key>
        <integer>0</integer>
    </dict>

    <key>StandardOutPath</key>
    <string>LOG_PLACEHOLDER</string>

    <key>StandardErrorPath</key>
    <string>LOG_PLACEHOLDER</string>

    <key>KeepAlive</key>
    <false/>

    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
PLIST

    # Replace placeholders
    sed -i '' "s|PYTHON_PLACEHOLDER|$PYTHON|g" "$PLIST_PATH"
    sed -i '' "s|SCRIPT_PLACEHOLDER|$SCRIPT_PATH|g" "$PLIST_PATH"
    sed -i '' "s|LOG_PLACEHOLDER|$LOG_FILE|g" "$PLIST_PATH"

    # Load service
    launchctl load "$PLIST_PATH"

    echo "✅ Scheduled backups for 2:00 AM UTC daily"
    echo "   Plist: $PLIST_PATH"
    echo "   Log: $LOG_FILE"
    echo ""
    echo "Status: $(launchctl list | grep gdrive-archival || echo 'Not loaded')"

else
    # Linux - use crontab
    CRON_SCHEDULE="0 2 * * * $PYTHON $SCRIPT_PATH >> $LOG_FILE 2>&1"

    # Check if already scheduled
    if crontab -l 2>/dev/null | grep -q "archive_to_gdrive.py"; then
        echo "ℹ️  Backup already scheduled in crontab"
    else
        # Add to crontab
        (crontab -l 2>/dev/null; echo "$CRON_SCHEDULE") | crontab -
        echo "✅ Scheduled daily backups at 2:00 AM UTC"
        echo "   Cron: $CRON_SCHEDULE"
    fi
fi

echo ""
echo "Scheduling complete!"
echo ""
echo "To test the archival (requires Google Drive setup):"
echo "  python3 $SCRIPT_PATH"
echo ""
echo "To disable backups:"
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "  launchctl unload $PLIST_PATH"
else
    echo "  crontab -e  # and remove the archive_to_gdrive.py line"
fi
