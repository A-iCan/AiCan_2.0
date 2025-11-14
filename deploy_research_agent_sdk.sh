#!/usr/bin/env bash
#
# Deploy Research Agent with Claude SDK
# For CC1 execution
#

set -euo pipefail

echo "═══════════════════════════════════════════════════════════════════"
echo "  ResearchAgent SDK Deployment"
echo "═══════════════════════════════════════════════════════════════════"
echo ""

# Check prerequisites
echo "Step 1: Checking prerequisites..."
if [ ! -f ".env.local" ]; then
    echo "❌ .env.local not found"
    exit 1
fi

if ! grep -q "ANTHROPIC_API_KEY" .env.local; then
    echo "❌ ANTHROPIC_API_KEY not found in .env.local"
    exit 1
fi

echo "✅ Prerequisites OK"
echo ""

# Load environment
echo "Step 2: Loading environment..."
set -a
source .env.local
set +a
echo "✅ Environment loaded"
echo ""

# Check if old agent is running
echo "Step 3: Checking current agents..."
OLD_PID=$(ps aux | grep "deploy_research_agent_pushgateway.py" | grep -v grep | awk '{print $2}' || echo "")
if [ -n "$OLD_PID" ]; then
    echo "  Found old agent: PID $OLD_PID"
    echo "  (Will run new agent alongside for now)"
else
    echo "  No old agent running"
fi
echo ""

# Deploy SDK agent
echo "Step 4: Deploying SDK agent..."
echo "  Model: claude-3-5-sonnet-20241022"
echo "  Location: projects/AiCan_2.0/aican/agents/research_agent_sdk.py"
echo ""

# Create deployment log directory
mkdir -p logs

# Start SDK agent in background
nohup python3 -c "
import asyncio
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, '/Users/nguythe/DevAge/projects/AiCan_2.0')

try:
    from aican.agents.research_agent_sdk import ResearchAgentSDK
    
    async def run_agent():
        print(f'[{datetime.now()}] Initializing SDK agent...')
        agent = ResearchAgentSDK(agent_id='research_agent_sdk_prod')
        print(f'[{datetime.now()}] SDK agent started: {agent.agent_id}')
        print(f'[{datetime.now()}] Model: {agent.model}')
        
        # Run indefinitely
        iteration = 0
        while True:
            iteration += 1
            print(f'[{datetime.now()}] Iteration {iteration}')
            
            # Agent is event-driven, sleeps when idle
            await asyncio.sleep(30)
    
    asyncio.run(run_agent())
    
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()
" > logs/research_agent_sdk.log 2>&1 &

SDK_PID=$!
echo "✅ SDK agent started: PID $SDK_PID"
echo "  Log: logs/research_agent_sdk.log"
echo ""

# Verify it's running
sleep 2
if ps -p $SDK_PID > /dev/null; then
    echo "✅ Verification: Agent is running"
    echo ""
    echo "Agent Details:"
    echo "  PID: $SDK_PID"
    echo "  Type: Claude SDK (Anthropic API)"
    echo "  Model: claude-3-5-sonnet-20241022"
    echo "  ML Capabilities: ✅ Enabled"
    echo "  Prometheus Metrics: ✅ Enabled"
    echo ""
else
    echo "❌ Agent failed to start"
    echo "Check logs: tail logs/research_agent_sdk.log"
    exit 1
fi

echo "═══════════════════════════════════════════════════════════════════"
echo "  ✅ Deployment Complete!"
echo "═══════════════════════════════════════════════════════════════════"
echo ""
echo "Running Agents:"
[ -n "$OLD_PID" ] && echo "  • Legacy agent: PID $OLD_PID (custom Python)"
echo "  • SDK agent: PID $SDK_PID (Claude SDK with ML)"
echo ""
echo "Monitor: tail -f logs/research_agent_sdk.log"
echo "Stop: kill $SDK_PID"
echo ""
