#!/usr/bin/env bash
set -euo pipefail

echo "🎮 BLACKJACK MULTIPLAYER - QUICK START"
echo "======================================="
echo ""

PORT="${PORT:-5173}"

# Check Node.js
if ! command -v npm >/dev/null 2>&1; then
  echo "❌ Node.js not found!"
  echo "Please install Node.js LTS from: https://nodejs.org/"
  exit 1
fi

echo "✅ Node.js found: $(node --version)"
echo ""

# Install dependencies (if needed)
if [ ! -d "node_modules" ]; then
  echo "📦 Installing dependencies..."
  npm ci || npm install
  echo ""
fi

# Get local IP
echo "🔍 Detecting network address..."
MY_IP=""

# Try macOS
if command -v ipconfig >/dev/null 2>&1; then
  MY_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "")
fi

# Try Linux
if [ -z "$MY_IP" ] && command -v hostname >/dev/null 2>&1; then
  MY_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "")
fi

# Try Windows (Git Bash)
if [ -z "$MY_IP" ] && command -v ipconfig.exe >/dev/null 2>&1; then
  MY_IP=$(ipconfig.exe | grep "IPv4" | grep "192.168" | head -1 | awk '{print $NF}' | tr -d '\r' || echo "")
fi

echo ""
echo "🚀 STARTING BLACKJACK..."
echo "========================"
echo ""
echo "📱 ACCESS URLS:"
echo ""
echo "   Desktop:  http://localhost:$PORT"
if [ -n "$MY_IP" ]; then
  echo "   Phone:    http://$MY_IP:$PORT  (same Wi-Fi)"
else
  echo "   Phone:    http://YOUR_COMPUTER_IP:$PORT  (same Wi-Fi)"
  echo "             (Run: ipconfig getifaddr en0  OR  hostname -I)"
fi
echo ""
echo "🎯 TO USE ON PHONE:"
echo "   1. Make sure phone is on same Wi-Fi as this computer"
echo "   2. Open the Phone URL above in Safari/Chrome"
echo "   3. Add to Home Screen for app-like experience"
echo ""
echo "⚡ TO STOP: Press Ctrl+C"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start dev server
npm run dev -- --host --port "$PORT"

