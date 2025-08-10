#!/usr/bin/env python3
"""
Enhanced Agent CLI with Shell Integration

Provides improved command line interface with shell integration,
command completion, and intelligent command detection.
"""

import asyncio
import sys
import json
import aiohttp
import argparse
import logging
from typing import Dict, Any, Optional
from pathlib import Path

# Add the project root to Python path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.tools.shell_integration import create_shell_integration
from aican.tools.sandboxed_executor import create_sandboxed_tool_system, ExecutionRequest, ExecutionMode


class EnhancedAgentCLI:
    """Enhanced CLI for interacting with autonomous agents with shell integration"""
    
    def __init__(self, base_url: str = "http://localhost"):
        self.base_url = base_url
        self.session = None
        self.shell_detector = create_shell_integration()
        self.tool_system = create_sandboxed_tool_system()
        self.logger = logging.getLogger(__name__)
        
        # Initialize shell environment detection
        self._shell_env_ready = False
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        # Initialize shell environment
        await self._initialize_shell_environment()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def _initialize_shell_environment(self):
        """Initialize shell environment detection"""
        try:
            await self.shell_detector.detect_shell_environment()
            self._shell_env_ready = True
            self.logger.info("Shell environment initialized")
        except Exception as e:
            self.logger.warning(f"Shell environment initialization failed: {e}")
            self._shell_env_ready = False
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status with shell environment info"""
        try:
            async with self.session.get(f"{self.base_url}:8000/status") as response:
                status = await response.json()
        except:
            status = {"error": "Could not connect to agent system"}
        
        # Add shell environment information
        if self._shell_env_ready:
            shell_info = self.shell_detector.get_environment_info()
            status["shell_environment"] = shell_info
        
        return status
    
    async def analyze_command(self, command: str) -> Dict[str, Any]:
        """Analyze a command for security and availability"""
        if not self._shell_env_ready:
            return {"error": "Shell environment not initialized"}
        
        try:
            analysis = await self.shell_detector.analyze_command(command)
            return analysis
        except Exception as e:
            return {"error": f"Command analysis failed: {e}"}
    
    async def execute_command_safely(self, command: str, mode: str = "dry_run") -> Dict[str, Any]:
        """Execute a command using the sandboxed tool system"""
        try:
            # Parse execution mode
            exec_mode = ExecutionMode.DRY_RUN
            if mode.lower() == "sandbox":
                exec_mode = ExecutionMode.SANDBOX
            elif mode.lower() == "restricted":
                exec_mode = ExecutionMode.RESTRICTED
            
            # Create execution request
            request = ExecutionRequest(
                tool_name="shell",
                parameters={"command": command},
                mode=exec_mode
            )
            
            # Execute using tool system
            result = await self.tool_system.execute_tool(request)
            
            return {
                "success": result.success,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "execution_time": result.execution_time,
                "mode": result.mode.value,
                "security_warnings": result.security_warnings,
                "files_created": result.files_created,
                "files_modified": result.files_modified,
                "resource_usage": result.resource_usage
            }
            
        except Exception as e:
            return {"error": f"Command execution failed: {e}"}
    
    async def get_command_suggestions(self, partial_command: str) -> Dict[str, Any]:
        """Get command suggestions and completion"""
        if not self._shell_env_ready:
            return {"error": "Shell environment not initialized"}
        
        try:
            # Get shell environment
            shell_env = await self.shell_detector.detect_shell_environment()
            
            # Find matching commands
            matches = []
            
            # Check available commands
            for cmd_name in shell_env.available_commands:
                if cmd_name.startswith(partial_command):
                    cmd_info = shell_env.available_commands[cmd_name]
                    matches.append({
                        "name": cmd_name,
                        "type": cmd_info.command_type.name,
                        "path": cmd_info.path,
                        "security_level": cmd_info.security_level
                    })
            
            # Check aliases
            for alias, command in shell_env.aliases.items():
                if alias.startswith(partial_command):
                    matches.append({
                        "name": alias,
                        "type": "ALIAS",
                        "command": command,
                        "security_level": "safe"
                    })
            
            # Check builtins
            for builtin in shell_env.builtins:
                if builtin.startswith(partial_command):
                    matches.append({
                        "name": builtin,
                        "type": "BUILTIN",
                        "security_level": "safe"
                    })
            
            return {
                "partial_command": partial_command,
                "matches": matches[:20],  # Limit to 20 matches
                "total_matches": len(matches)
            }
            
        except Exception as e:
            return {"error": f"Command suggestion failed: {e}"}
    
    async def get_command_help(self, command: str) -> Dict[str, Any]:
        """Get help information for a command"""
        if not self._shell_env_ready:
            return {"error": "Shell environment not initialized"}
        
        try:
            help_text = await self.shell_detector.get_command_help(command)
            analysis = await self.shell_detector.analyze_command(command)
            
            return {
                "command": command,
                "help": help_text,
                "available": len(analysis.get("available_commands", [])) > 0,
                "security_level": analysis.get("security_assessment", "unknown"),
                "requires_approval": analysis.get("requires_approval", False),
                "suggestions": analysis.get("suggestions", [])
            }
            
        except Exception as e:
            return {"error": f"Help lookup failed: {e}"}
    
    # Keep all existing methods from the original CLI
    async def list_agents(self) -> Dict[str, Any]:
        """List all available agents"""
        async with self.session.get(f"{self.base_url}:8000/agents") as response:
            return await response.json()
    
    async def get_agent_status(self, agent_type: str) -> Dict[str, Any]:
        """Get status of specific agent"""
        port_map = {
            "research": 8001, "code": 8002, "data": 8003, "testing": 8004,
            "deployment": 8005, "monitoring": 8006, "code_generation": 8007,
            "code_analysis": 8008, "test_generation": 8009, "documentation": 8010
        }
        
        port = port_map.get(agent_type, 8001)
        async with self.session.get(f"{self.base_url}:{port}/status") as response:
            return await response.json()
    
    async def submit_task(self, agent_type: str, task_description: str, 
                         task_id: Optional[str] = None) -> Dict[str, Any]:
        """Submit a task to a specific agent"""
        port_map = {
            "research": 8001, "code": 8002, "data": 8003, "testing": 8004,
            "deployment": 8005, "monitoring": 8006, "code_generation": 8007,
            "code_analysis": 8008, "test_generation": 8009, "documentation": 8010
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
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Get system metrics"""
        async with self.session.get(f"{self.base_url}:8000/metrics") as response:
            return await response.json()


async def main():
    """Main CLI entry point with enhanced shell integration"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced AiCan Agent CLI with Shell Integration")
    parser.add_argument("--base-url", default="http://localhost", help="Base URL for agents")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Enhanced commands
    
    # Shell analysis command
    shell_parser = subparsers.add_parser("analyze", help="Analyze shell command")
    shell_parser.add_argument("command", help="Command to analyze")
    
    # Execute command safely
    exec_parser = subparsers.add_parser("execute", help="Execute command safely")
    exec_parser.add_argument("command", help="Command to execute")
    exec_parser.add_argument("--mode", choices=["dry_run", "sandbox", "restricted"], 
                           default="dry_run", help="Execution mode")
    
    # Command completion
    complete_parser = subparsers.add_parser("complete", help="Get command completions")
    complete_parser.add_argument("partial", help="Partial command to complete")
    
    # Command help
    help_parser = subparsers.add_parser("help-cmd", help="Get help for command")
    help_parser.add_argument("command", help="Command to get help for")
    
    # Shell environment info
    env_parser = subparsers.add_parser("shell-env", help="Show shell environment info")
    
    # Original commands
    status_parser = subparsers.add_parser("status", help="Get system status")
    status_parser.add_argument("--agent", help="Get status for specific agent")
    
    list_parser = subparsers.add_parser("list", help="List all agents")
    
    task_parser = subparsers.add_parser("task", help="Submit a task")
    task_parser.add_argument("agent", help="Agent type to submit task to")
    task_parser.add_argument("description", help="Task description")
    task_parser.add_argument("--task-id", help="Custom task ID")
    
    workflow_parser = subparsers.add_parser("workflow", help="Execute a workflow")
    workflow_parser.add_argument("type", help="Workflow type")
    workflow_parser.add_argument("description", help="Workflow description")
    workflow_parser.add_argument("--requirements", help="Requirements as JSON string")
    
    metrics_parser = subparsers.add_parser("metrics", help="Get system metrics")
    
    interactive_parser = subparsers.add_parser("interactive", help="Interactive mode")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    async with EnhancedAgentCLI(args.base_url) as cli:
        try:
            # Enhanced commands
            if args.command == "analyze":
                result = await cli.analyze_command(args.command)
                print("Command Analysis:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "execute":
                result = await cli.execute_command_safely(args.command, args.mode)
                print(f"Execution Result (mode: {args.mode}):")
                print(json.dumps(result, indent=2))
            
            elif args.command == "complete":
                result = await cli.get_command_suggestions(args.partial)
                print(f"Completions for '{args.partial}':")
                print(json.dumps(result, indent=2))
            
            elif args.command == "help-cmd":
                result = await cli.get_command_help(args.command)
                print(f"Help for '{args.command}':")
                print(json.dumps(result, indent=2))
            
            elif args.command == "shell-env":
                result = await cli.get_system_status()
                shell_env = result.get("shell_environment", {})
                print("Shell Environment:")
                print(json.dumps(shell_env, indent=2))
            
            # Original commands
            elif args.command == "status":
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
            
            elif args.command == "metrics":
                result = await cli.get_metrics()
                print("System metrics:")
                print(json.dumps(result, indent=2))
            
            elif args.command == "interactive":
                await enhanced_interactive_mode(cli)
                
        except aiohttp.ClientError as e:
            print(f"Error connecting to agents: {e}")
            print("Make sure the agents are running!")
        except Exception as e:
            print(f"Error: {e}")


async def enhanced_interactive_mode(cli: EnhancedAgentCLI):
    """Enhanced interactive mode with shell integration"""
    print("Enhanced AiCan Agent Interactive CLI with Shell Integration")
    print("Type 'help' for available commands or 'exit' to quit")
    print("New features: 'analyze <cmd>', 'execute <cmd>', 'complete <partial>', 'shell-env'")
    
    while True:
        try:
            command = input("\n> ").strip()
            
            if command.lower() in ["exit", "quit"]:
                break
            elif command.lower() == "help":
                print_enhanced_help()
            elif command.lower() == "shell-env":
                result = await cli.get_system_status()
                shell_env = result.get("shell_environment", {})
                print(json.dumps(shell_env, indent=2))
            elif command.startswith("analyze "):
                cmd_to_analyze = command[8:]
                result = await cli.analyze_command(cmd_to_analyze)
                print(json.dumps(result, indent=2))
            elif command.startswith("execute "):
                cmd_to_execute = command[8:]
                result = await cli.execute_command_safely(cmd_to_execute, "dry_run")
                print(json.dumps(result, indent=2))
            elif command.startswith("complete "):
                partial = command[9:]
                result = await cli.get_command_suggestions(partial)
                print(json.dumps(result, indent=2))
            elif command.startswith("help-cmd "):
                cmd_for_help = command[9:]
                result = await cli.get_command_help(cmd_for_help)
                print(json.dumps(result, indent=2))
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


def print_enhanced_help():
    """Print help for enhanced interactive mode"""
    help_text = """
Enhanced AiCan Agent CLI Commands:

Shell Integration Commands:
  analyze <command>     - Analyze command for security and availability
  execute <command>     - Execute command safely (dry-run mode)
  complete <partial>    - Get command completions
  help-cmd <command>    - Get help for specific command
  shell-env             - Show shell environment information

Original Agent Commands:
  status               - Get system status
  list                 - List all agents
  metrics              - Get system metrics
  task <agent> <desc>  - Submit task to agent
  workflow <type> <desc> - Execute workflow
  help                 - Show this help
  exit/quit            - Exit interactive mode

Examples:
  analyze "ls -la | grep test"
  execute "echo hello world"
  complete "git"
  help-cmd "grep"
  task research "Analyze AI market trends"
  workflow development "Build a task management system"
"""
    print(help_text)


if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(main())