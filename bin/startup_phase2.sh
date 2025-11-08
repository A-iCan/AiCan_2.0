#!/bin/bash
# Phase 2 Startup Script - Execute in terminal to begin task execution
#
# This script performs all required user actions to start Phase 2:
# 1. Authenticate Vercel CLI (if not authenticated)
# 2. Start SubAgent daemon (message bus polling loop)
# 3. Monitor Team Bus for SubAgent acknowledgments

set -e

echo ""
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║          AiCan 2.0 - Phase 2 Startup                              ║"
echo "║          All Core SubAgents Online + Task Execution                ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Check and authenticate Vercel CLI
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 1: Vercel CLI Authentication"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

VERCEL_AUTH=$(vercel whoami 2>&1 || echo "NOT_AUTHENTICATED")

if [[ "$VERCEL_AUTH" == "NOT_AUTHENTICATED" ]] || [[ "$VERCEL_AUTH" == *"No existing credentials"* ]]; then
    echo "⚠️  Vercel CLI not authenticated"
    echo ""
    echo "Required: Authenticate with Vercel Pro account (CU1's account)"
    echo "Command: vercel login"
    echo ""
    echo "When prompted:"
    echo "  - Select 'Continue with GitHub'"
    echo "  - Authorize the GitHub account"
    echo "  - Select the correct Vercel team/account"
    echo ""
    read -p "Ready to authenticate? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        vercel login
        echo "✅ Vercel authentication complete"
    else
        echo "⚠️  Skipping Vercel auth (required for production deployment)"
    fi
else
    echo "✅ Vercel already authenticated as: $VERCEL_AUTH"
fi

echo ""

# Step 2: Start SubAgent daemon
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 2: Starting SubAgent Daemon"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ ! -f "scripts/run_core_subagents.py" ]; then
    echo "❌ ERROR: SubAgent script not found at scripts/run_core_subagents.py"
    exit 1
fi

echo "Starting SubAgent message bus polling loop..."
echo "This daemon will:"
echo "  - Poll Team Bus #535 for task assignments"
echo "  - Route events to appropriate SubAgents"
echo "  - Execute Phase 2 tasks autonomously"
echo ""

# Run in background with nohup
nohup python3 scripts/run_core_subagents.py > /tmp/subagent_daemon.log 2>&1 &
DAEMON_PID=$!

echo "✅ SubAgent daemon started (PID: $DAEMON_PID)"
echo "   Log file: /tmp/subagent_daemon.log"
echo ""

# Step 3: Monitor status
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "STEP 3: Monitoring Team Bus for SubAgent Acknowledgments"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

echo "Monitoring Team Bus #535 for SubAgent acknowledgments..."
echo ""
echo "Expected events:"
echo "  1. SubAgent heartbeats (every 1 second per agent)"
echo "  2. Task acknowledgments (ACK messages from each SubAgent)"
echo "  3. Task progress updates (every 15 minutes)"
echo "  4. Completion reports (when tasks finish)"
echo ""

echo "View real-time progress:"
echo "  gh issue view 535 -R A-iCan/AiCan_2.0 --json comments | jq '.comments[-10:]'"
echo ""

echo "View SubAgent daemon log:"
echo "  tail -f /tmp/subagent_daemon.log"
echo ""

# Wait for first heartbeat
echo "Waiting for SubAgent heartbeats..."
sleep 3

if ps -p $DAEMON_PID > /dev/null 2>&1; then
    echo "✅ SubAgent daemon is running"
    echo ""
    echo "╔════════════════════════════════════════════════════════════════════╗"
    echo "║          Phase 2 Startup Complete!                                ║"
    echo "║                                                                    ║"
    echo "║  Status: SubAgents online, tasks executing autonomously            ║"
    echo "║  Monitor: Team Bus #535 for progress updates                       ║"
    echo "║  Log: /tmp/subagent_daemon.log                                     ║"
    echo "║                                                                    ║"
    echo "║  Next actions:                                                     ║"
    echo "║  - Monitor Team Bus for task completion (90-120 min)               ║"
    echo "║  - Authenticate Vercel when prompted (for production deployment)   ║"
    echo "║  - Review final status report when complete                        ║"
    echo "╚════════════════════════════════════════════════════════════════════╝"
    echo ""
else
    echo "❌ ERROR: SubAgent daemon failed to start"
    echo "Check log: tail /tmp/subagent_daemon.log"
    exit 1
fi

# Keep script running and tail logs if user wants
echo "Press Ctrl+C to exit monitoring, or let it run to watch logs..."
echo ""
tail -f /tmp/subagent_daemon.log
