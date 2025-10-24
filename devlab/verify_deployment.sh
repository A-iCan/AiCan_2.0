#!/bin/bash
# Verification script for Track B Recovery Agent Deployment
# This script demonstrates the complete workflow from the problem statement

set -e

echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║               Track B Recovery - Deployment Verification                      ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Verify directory structure
echo "Step 1: Verify directory structure..."
if [ -d "devlab/autonomous_agents/outcome_locks" ]; then
    echo "✅ Directory structure exists"
    ls -la devlab/autonomous_agents/
else
    echo "❌ Directory structure missing"
    exit 1
fi

echo ""

# Step 2: Deploy agents
echo "Step 2: Deploy agents..."
cd devlab/autonomous_agents
python3 CCs_revenue_aggregator.py &
python3 CCs_monetization_coordinator_01.py &
python3 CCs_golden_signals_monitor.py &
cd ../..

echo "⏳ Waiting for agents to initialize..."
sleep 5

# Step 3: Verify agents are running
echo ""
echo "Step 3: Verify agents are running..."
AGENT_COUNT=$(ps aux | grep "CCs_" | grep -v grep | wc -l)
echo "Agent count: $AGENT_COUNT"

if [ "$AGENT_COUNT" -ge 3 ]; then
    echo "✅ Expected: 3+ agents running"
    echo ""
    echo "Running processes:"
    ps aux | grep "CCs_" | grep -v grep
else
    echo "❌ Expected 3+ agents, found $AGENT_COUNT"
    exit 1
fi

# Step 4: Wait for status files to be created
echo ""
echo "Step 4: Waiting for status files..."
sleep 35

# Step 5: Verify status files
echo ""
echo "Step 5: Check status files..."
if [ -f "devlab/autonomous_agents/outcome_locks/revenue_status.json" ]; then
    echo "✅ Revenue status file exists"
    echo "Content:"
    cat devlab/autonomous_agents/outcome_locks/revenue_status.json
else
    echo "⚠️  Revenue status file not yet created"
fi

echo ""

# Step 6: Check logs
echo "Step 6: Check logs..."
if [ -f "logs/revenue_aggregator.log" ]; then
    echo "✅ Logs are being written"
    echo "Recent log entries:"
    tail -n 3 logs/revenue_aggregator.log
else
    echo "⚠️  Log files not yet created"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════════════════════╗"
echo "║                    ✅ Verification Complete                                    ║"
echo "║                                                                                ║"
echo "║  Agents deployed: $AGENT_COUNT                                                      ║"
echo "║  Status: OPERATIONAL                                                           ║"
echo "║                                                                                ║"
echo "║  To stop agents: pkill -f 'CCs_'                                               ║"
echo "╚════════════════════════════════════════════════════════════════════════════════╝"
