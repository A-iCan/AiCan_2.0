#!/usr/bin/env bash
# === Launch P2 Visual Monitor in New iTerm Window ===
# Run this from CC (P1) to open monitor in P2 (visible iTerm window)

MONITOR_SCRIPT="$HOME/DevAge/s23g/tools/p2_visual_monitor.py"

echo "🚀 Launching P2 Visual Monitor in new iTerm window..."

# Use AppleScript to create new iTerm window and run monitor
osascript <<EOF
tell application "iTerm"
    activate
    set newWindow to (create window with default profile)
    tell current session of newWindow
        write text "cd ~/DevAge && python3 '$MONITOR_SCRIPT'"
    end tell
end tell
EOF

if [ $? -eq 0 ]; then
    echo "✅ P2 Visual Monitor launched in new iTerm window"
    echo "   Monitor will display live coordination events"
    echo "   Press Ctrl+C in that window to stop monitoring"
else
    echo "❌ Failed to launch iTerm window"
    echo "   Make sure iTerm has automation permissions:"
    echo "   System Settings > Privacy & Security > Automation > iTerm"
fi
