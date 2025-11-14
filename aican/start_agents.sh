#!/bin/bash
# Production Agent Startup Script
# Starts all AiCan agents autonomously

set -e

echo "=================================="
echo "AiCan 2.0 Agent Startup"
echo "=================================="
echo ""

# Check environment
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "⚠️  Warning: ANTHROPIC_API_KEY not set"
    echo "   Agents will run in demo mode"
fi

# Navigate to project root
cd "$(dirname "$0")/.."

# Start agents
echo "🚀 Starting agents..."
python3 -c '
import sys
import os
import asyncio
sys.path.insert(0, os.getcwd())

from aican.agents.claude_sdk_agent import ClaudeSDKAgent, AgentRole
from aican.mlops.agent_deployer import MLOpsAgentDeployer, CoreSubagentDeployer, DeploymentConfig

async def start():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    deployer = MLOpsAgentDeployer("aican-production", enable_metrics=True)

    # Deploy core
    core = CoreSubagentDeployer(deployer)
    await core.deploy_core_subagents(api_key=api_key)

    # Deploy product agents
    for agent_id, name, caps in [
        ("email-processor", "Email Agent", ["email_processing"]),
        ("facebook-agent", "Facebook Agent", ["facebook_posting"]),
        ("instagram-agent", "Instagram Agent", ["instagram_posting"]),
        ("product-analytics", "Product Agent", ["product_metrics"])
    ]:
        agent = ClaudeSDKAgent(
            agent_id=agent_id,
            name=name,
            role=AgentRole.SPECIALIST,
            api_key=api_key,
            capabilities=caps
        )
        await deployer.deploy_agent(agent, DeploymentConfig(agent_id, agent_id))

    summary = await deployer.get_metrics_summary()
    print(f"✅ Deployed: {summary[\"healthy_deployments\"]}/{summary[\"total_deployments\"]} healthy")

asyncio.run(start())
'

echo ""
echo "✅ All agents started successfully"
echo "   Use 'python3 aican/check_agents.py' to monitor status"
