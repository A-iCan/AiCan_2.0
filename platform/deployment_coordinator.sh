#!/bin/bash
# AiCan Fly First Purchase System - Deployment Coordinator
# Multi-terminal coordination with tmux

set -e

echo "🚀 AICAN FLY FIRST PURCHASE DEPLOYMENT COORDINATOR"
echo "=================================================="

# Kill any existing sessions
tmux kill-session -t aican-deploy 2>/dev/null || true

# Create new tmux session
tmux new-session -d -s aican-deploy -n main

# Window 1: Power Platform (already running on port 3004)
tmux send-keys -t aican-deploy:main 'echo "✅ Power Platform running on port 3004"' Enter
tmux send-keys -t aican-deploy:main 'curl -s http://localhost:3004/health || echo "⚠️ Power Platform needs verification"' Enter

# Window 2: AiCan Fly Development Server
tmux new-window -t aican-deploy -n fly-dev
tmux send-keys -t aican-deploy:fly-dev 'cd /Users/nguythe/AiCan_2.0/apps/aican-fly' Enter
tmux send-keys -t aican-deploy:fly-dev 'export DUFFEL_ENV=test' Enter
tmux send-keys -t aican-deploy:fly-dev 'export STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY:-sk_test_placeholder}' Enter
tmux send-keys -t aican-deploy:fly-dev 'npm run dev' Enter

# Window 3: S2 Agent Coordination
tmux new-window -t aican-deploy -n s2-agents
tmux send-keys -t aican-deploy:s2-agents 'cd /Users/nguythe/AiCan_2.0/platform' Enter
tmux send-keys -t aican-deploy:s2-agents 'echo "🤖 Starting S2 Agent Coordination..."' Enter

# Window 4: Autonomous Agents
tmux new-window -t aican-deploy -n auto-agents
tmux send-keys -t aican-deploy:auto-agents 'cd /Users/nguythe/AiCan_2.0/platform' Enter
tmux send-keys -t aican-deploy:auto-agents 'echo "🔄 Checking autonomous agent scripts..."' Enter
tmux send-keys -t aican-deploy:auto-agents 'ls -la scripts/*autonomous* 2>/dev/null || echo "⚠️ Autonomous agent scripts need setup"' Enter

# Window 5: Monitoring & Deployment
tmux new-window -t aican-deploy -n monitor
tmux send-keys -t aican-deploy:monitor 'cd /Users/nguythe/AiCan_2.0/apps/aican-fly' Enter
tmux send-keys -t aican-deploy:monitor 'echo "📊 Deployment Monitoring Active"' Enter
tmux send-keys -t aican-deploy:monitor 'echo "Ready for Vercel production deployment"' Enter

# Switch to main window
tmux select-window -t aican-deploy:main

echo "✅ Tmux session 'aican-deploy' created with 5 coordinated terminals"
echo "🔧 Access with: tmux attach-session -t aican-deploy"
echo ""
echo "📋 Windows:"
echo "  0: main      - Power Platform monitoring"
echo "  1: fly-dev   - AiCan Fly development server"
echo "  2: s2-agents - S2 agent coordination"
echo "  3: auto-agents - Autonomous agent management"
echo "  4: monitor   - Deployment monitoring"
echo ""
echo "🚀 Ready for coordinated first purchase deployment!"
