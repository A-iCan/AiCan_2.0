"""
Agent Deployment Script for AiCan 2.0

This script instantiates, initializes, and registers all agents with the orchestrator,
then starts the orchestrator to allow agents to work autonomously on their tasks.
"""

import asyncio
import logging
from aican.orchestrator.core import create_orchestrator

# Import all agent classes here
from aican.agents.execution_agent import ExecutionAgent
from aican.agents.production_code_agent import ProductionCodeAgent
from aican.agents.production_code_improver import ProductionCodeImprover
from aican.agents.production_security_fixer import ProductionSecurityFixer
from aican.agents.autonomous_code_improver import AutonomousCodeImpr
from aican.agents.production_improver import ProductionImprover
from aican.agents.tu_notion_agent import TuNotionAgent

# Add more agent imports as needed

async def main():
    logging.basicConfig(level=logging.INFO)
    orchestrator = create_orchestrator()

    # Instantiate agents
    agents = [
        ExecutionAgent("execution_agent"),
        ProductionCodeAgent("production_code_agent"),
        ProductionCodeImprover("production_code_improver"),
        ProductionSecurityFixer("production_security_fixer"),
        AutonomousCodeImpr("autonomous_code_improver"),
        ProductionImprover("production_improver"),
        TuNotionAgent("tu_notion_agent"),
        # Add more agent instances as needed
    ]

    # Register and initialize agents
    for agent in agents:
        orchestrator.register_agent(agent.agent_id, agent)
        await agent.initialize()
        print(f"Initialized and registered agent: {agent.agent_id}")

    # Initialize orchestrator
    await orchestrator.initialize()
    print("Orchestrator initialized.")

    # Example: Dispatch a sample task to each agent (customize as needed)
    for agent in agents:
        task = {"task_id": f"task_{agent.agent_id}", "payload": {"example": True}}
        result = await agent.process_task(task)
        print(f"Agent {agent.agent_id} processed task: {result}")

    # Optionally, run orchestrator workflows or event loop here
    # await orchestrator.execute({...})

if __name__ == "__main__":
    asyncio.run(main())
