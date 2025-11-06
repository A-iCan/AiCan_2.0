#!/bin/bash
# Quick Start - Parallel Execution

echo "╔════════════════════════════════════════════════════════╗"
echo "║     Parallel Execution: Setup + Monetization          ║"
echo "╚════════════════════════════════════════════════════════╝"
echo

echo "This script will guide you through parallel execution."
echo

# Check if we're in a tmux/screen session
if [ -n "$TMUX" ] || [ -n "$STY" ]; then
    echo "✅ Detected terminal multiplexer"
    MULTIPLEXER=true
else
    echo "ℹ️  No terminal multiplexer detected"
    echo "   You can run both paths in separate terminal windows"
    MULTIPLEXER=false
fi

echo
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "PATH 1: Claude Desktop Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo
echo "Terminal 1 Command:"
echo "  cd /Users/nguythe/DevAge"
echo "  ./setup_claude_desktop_team_bus.sh"
echo

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "PATH 2: Monetization Sprint (Jules API Test)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo
echo "Terminal 2 Commands:"
echo "  1. Get Jules API key: https://jules.google.com/ → Settings → API keys"
echo "  2. cd /Users/nguythe/DevAge"
echo "  3. export JULES_API_KEY=\"your-key\""
echo "  4. bash scripts/test_jules_api_key.sh"
echo "  5. gh secret set JULES_API_KEY --body \"\$JULES_API_KEY\""
echo "  6. gh workflow run experiment_dispatch.yml"
echo

if [ "$MULTIPLEXER" = true ]; then
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Tmux/Screen Detected - Can Split Automatically"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo
    read -p "Split terminal and run both? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if [ -n "$TMUX" ]; then
            tmux split-window -h
            tmux send-keys -t 1 "cd /Users/nguythe/DevAge && ./setup_claude_desktop_team_bus.sh" C-m
            echo "✅ Launched setup in right pane"
            echo "   Continue with monetization in this pane"
        fi
    fi
fi

echo
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Ready for Parallel Execution"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo
echo "Full guide: PARALLEL_EXECUTION_GUIDE.md"
echo
