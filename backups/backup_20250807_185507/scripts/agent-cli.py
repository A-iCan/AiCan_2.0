#!/usr/bin/env python3
"""
Command-line interface for interacting with autonomous agents
"""

import asyncio
import sys
import json
import aiohttp
from typing import Dict, Any, Optional
from pathlib import Path


class AgentCLI:
    """CLI for interacting with autonomous agents"""
    
    def __init__(self, base_url: str = "http://localhost"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        async with self.session.get(f"{self.base_url}:8000/status") as response:
            return await response.json()
    
    async def list_agents(self) -> Dict[str, Any]:
        """List all available agents"""
        async with self.session.get(f"{self.base_url}:8000/agents") as response:
            return await response.json()
    
    async def get_agent_status(self, agent_type: str) -> Dict[str, Any]:
        """Get status of specific agent"""
        # Find the port for this agent type
        port_map = {
            "research": 8001,
            "code": 8002,
            "data": 8003,
            "testing": 8004,
            "deployment": 8005,
            "monitoring": 8006,
            "code_generation": 8007,
            "code_analysis": 8008,
            "test_generation": 8009,
            "documentation": 8010
        }
        
        port = port_map.get(agent_type, 8001)
        async with self.session.get(f"{self.base_url}:{port}/status") as response:
            return await response.json()
    
    async def submit_task(self, agent_type: str, task_description: str, 
                         task_id: Optional[str] = None) -> Dict[str, Any]:
        """Submit a task to a specific agent"""
        port_map = {
            "research": 8001,
            "code": 8002,
            "data": 8003,
            "testing": 8004,
            "deployment": 8005,
            "monitoring": 8006,
            "code_generation": 8007,
            "code_analysis": 8008,
            "test_generation": 8009,
            "documentation": 8010
        }
        
        port = port_map.get(agent_type, 8001)
        
        if not task_id:
            import time
            task_id = f"{agent_type}_{int(time.time())}"
        
        task_data = {
            "task_id": task_id,
            "description": task_description,
            "priority": "medium"
        }
        
        async with self.session.post(
            f"{self.base_url}:{port}/task",
            json=task_data
        ) as response:
            return await response.json()
    
    async def execute_workflow(self, workflow_type: str, description: str,
                             requirements: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute a workflow through the manager"""
        workflow_data = {
            "workflow_type": workflow_type,
            "description": description,
            "requirements": requirements or {}
        }
        
        async with self.session.post(
            f"{self.base_url}:8000/workflow",
            json=workflow_data
        ) as response:
            return await response.json()
    
    async def distribute_task(self, task_description: str,
                            agent_types: Optional[list] = None,
                            strategy: str = "load_balanced") -> Dict[str, Any]:
        """Distribute a task across multiple agents"""
        distribution_data = {
            "task_description": task_description,
            "agent_types": agent_types,
            "strategy": strategy
        }
        
        async with self.session.post(
            f"{self.base_url}:8000/distribute",
            json=distribution_data
        ) as response:
            return await response.json()
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Get system metrics"""
        async with self.session.get(f"{self.base_url}:8000/metrics") as response:
            return await response.json()


async def main():
    """Main CLI entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="AiCan Agent CLI")
    parser.add_argument("--base-url", default="http://localhost", help="Base URL for agents")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Get system status")
    status_parser.add_argument("--agent", help="Get status for specific agent")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List all agents")
    
    # Task command
    task_parser = subparsers.add_parser("task", help="Submit a task")
    task_parser.add_argument("agent", help="Agent type to submit task to")
    task_parser.add_argument("description", help="Task description")
    task_parser.add_argument("--task-id", help="Custom task ID")
    
    # Workflow command
    workflow_parser = subparsers.add_parser("workflow", help="Execute a workflow")
    workflow_parser.add_argument("type", help="Workflow type")
    workflow_parser.add_argument("description", help="Workflow description")
    workflow_parser.add_argument("--requirements", help="Requirements as JSON string")
    
    # Distribute command
    distribute_parser = subparsers.add_parser("distribute", help="Distribute task across agents")
    distribute_parser.add_argument("description", help="Task description")
    distribute_parser.add_argument("--agents", nargs="+", help="Specific agents to use")
    distribute_parser.add_argument("--strategy", default="load_balanced", help="Distribution strategy")
    
    # Metrics command
    metrics_parser = subparsers.add_parser("metrics", help="Get system metrics")
    
    # Interactive command
    interactive_parser = subparsers.add_parser("interactive", help="Interactive mode")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    async with AgentCLI(args.base_url) as cli:
        try:
            if args.command == "status":
                if args.agent:
                    result = await cli.get_agent_status(args.agent)
                    print(f"Agent {args.agent} status:")
                else:
                    result = await cli.get_system_status()
                    print("System status:")
                
                print(json.dumps(result, indent=2))
            
            elif args.command == "list":
                result = await cli.list_agents()
                print("Available agents:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "task":
                result = await cli.submit_task(args.agent, args.description, args.task_id)
                print(f"Task submitted to {args.agent}:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "workflow":
                requirements = {}
                if args.requirements:
                    requirements = json.loads(args.requirements)
                
                result = await cli.execute_workflow(args.type, args.description, requirements)
                print(f"Workflow {args.type} initiated:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "distribute":
                result = await cli.distribute_task(args.description, args.agents, args.strategy)
                print("Task distributed:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "metrics":
                result = await cli.get_metrics()
                print("System metrics:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "interactive":
                await interactive_mode(cli)
                
        except aiohttp.ClientError as e:
            print(f"Error connecting to agents: {e}")
            print("Make sure the agents are running!")
        except Exception as e:
            print(f"Error: {e}")


async def interactive_mode(cli: AgentCLI):
    """Interactive mode for the CLI"""
    print("AiCan Agent Interactive CLI")
    print("Type 'help' for available commands or 'exit' to quit")
    
    while True:
        try:
            command = input("\n> ").strip()
            
            if command.lower() in ["exit", "quit"]:
                break
            elif command.lower() == "help":
                print_help()
            elif command.lower() == "status":
                result = await cli.get_system_status()
                print(json.dumps(result, indent=2))
            elif command.lower() == "list":
                result = await cli.list_agents()
                print(json.dumps(result, indent=2))
            elif command.lower() == "metrics":
                result = await cli.get_metrics()
                print(json.dumps(result, indent=2))
            elif command.startswith("task "):
                parts = command.split(" ", 2)
                if len(parts) >= 3:
                    agent_type = parts[1]
                    description = parts[2]
                    result = await cli.submit_task(agent_type, description)
                    print(json.dumps(result, indent=2))
                else:
                    print("Usage: task <agent_type> <description>")
            elif command.startswith("workflow "):
                parts = command.split(" ", 2)
                if len(parts) >= 3:
                    workflow_type = parts[1]
                    description = parts[2]
                    result = await cli.execute_workflow(workflow_type, description)
                    print(json.dumps(result, indent=2))
                else:
                    print("Usage: workflow <type> <description>")
            else:
                print(f"Unknown command: {command}")
                print("Type 'help' for available commands")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")


def print_help():
    """Print help for interactive mode"""
    help_text = """
Available commands:
  status          - Get system status
  list            - List all agents
  metrics         - Get system metrics
  task <agent> <description>    - Submit task to agent
  workflow <type> <description> - Execute workflow
  help            - Show this help
  exit/quit       - Exit interactive mode

Examples:
  task research "Analyze AI market trends"
  task code "Generate a REST API for user management"
  workflow development "Build a task management system"
"""
    print(help_text)


if __name__ == "__main__":
    asyncio.run(main())