"""
Agent Deployment Script for AiCan 2.0

This script instantiates, initializes, and registers all agents with the orchestrator,
then starts the orchestrator to allow agents to work autonomously on their tasks.
"""

import asyncio
import logging
from aican.orchestrator.core import create_orchestrator

import subprocess
import sys
import os

# Import all agent classes here
from aican.agents.execution_agent import ExecutionAgent
from aican.agents.production_code_agent import ProductionCodeAgent
from aican.agents.production_code_improver import ProductionCodeImprover
from aican.agents.production_security_fixer import ProductionSecurityFixer
from aican.agents.autonomous_code_improver import AutonomousCodeImpr
from aican.agents.production_improver import ProductionImprover
from aican.agents.notion_agent import NotionAgent  # Notion integration agent

# Claude agent script paths
CLAUDE_AGENTS = [
    {
        "name": "claude-primary",
        "path": "deployments/multi_claude_13528774/claude-primary/claude-primary_agent.py",
        "port": 8001
    },
    {
        "name": "claude-security",
        "path": "deployments/multi_claude_13528774/claude-security/claude-security_agent.py",
        "port": 8002
    },
    {
        "name": "claude-testing",
        "path": "deployments/multi_claude_13528774/claude-testing/claude-testing_agent.py",
        "port": 8003
    },
    {
        "name": "claude-documentation",
        "path": "deployments/multi_claude_13528774/claude-documentation/claude-documentation_agent.py",
        "port": 8004
    },
    {
        "name": "claude-data",
        "path": "deployments/multi_claude_13528774/claude-data/claude-data_agent.py",
        "port": 8005
    },
]

# Add more agent imports as needed

async def main():
    logging.basicConfig(level=logging.INFO)
    Tu = create_orchestrator()

    # Start Claude agents as subprocesses (FastAPI/uvicorn)
    claude_processes = []
    for agent in CLAUDE_AGENTS:
        abs_path = os.path.abspath(agent["path"])
        print(f"Launching Claude agent: {agent['name']} on port {agent['port']}...")
        proc = await asyncio.create_subprocess_exec(
            sys.executable, abs_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        claude_processes.append(proc)

    # Instantiate core Python agents
    agents = [
        ExecutionAgent("execution_agent"),
        ProductionCodeAgent("production_code_agent"),
        ProductionCodeImprover("production_code_improver"),
        ProductionSecurityFixer("production_security_fixer"),
        AutonomousCodeImpr("autonomous_code_improver"),
        ProductionImprover("production_improver"),
        NotionAgent("notion_agent"),
    ]

    # Register and initialize agents (do not register TuAgentSupervisor here)
    for agent in agents:
        Tu.register_agent(agent.agent_id, agent)
        await agent.initialize()
        print(f"Initialized and registered agent: {agent.agent_id}")

    # Initialize Tu orchestrator
    await Tu.initialize()
    print("Tu orchestrator initialized.")

    # Example: Dispatch a sample task to each agent (customize as needed)
    for agent in agents:
        task = {"task_id": f"task_{agent.agent_id}", "payload": {"example": True}}
        result = await agent.process_task(task)
        print(f"Agent {agent.agent_id} processed task: {result}")

    # Optionally, run orchestrator workflows or event loop here
    # await Tu.execute({...})

    # Optionally, wait for Claude agent processes to finish (or keep running)
    # for proc in claude_processes:
    #     proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
