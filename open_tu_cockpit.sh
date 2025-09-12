#!/bin/bash
# Tu Cockpit Stable Launcher
# Uses Python implementation instead of crash-prone AppleScript

echo "🚀 Launching Tu Cockpit (Stable Python Implementation)..."

# Kill any lingering osascript processes first
killall osascript 2>/dev/null

# Launch using stable Python implementation
python3 /Users/nguythe/AiCan_2.0/tu_cockpit_stable.py

echo "✅ Tu Cockpit launched with crash prevention active"