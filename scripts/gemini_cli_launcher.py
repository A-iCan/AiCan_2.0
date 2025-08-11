#!/usr/bin/env python3
"""
Gemini CLI Launcher for Gemmie Agent

This script integrates Gemmie Agent with Gemini CLI, automatically launching
the agent when Gemini CLI is opened and providing seamless orchestration
capabilities.
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

# Add AiCan to Python path
current_dir = Path(__file__).parent.absolute()
aican_root = current_dir.parent.parent
sys.path.insert(0, str(aican_root))

from aican.agents.gemini_cli_agent import GemmieAgent, launch_gemmie_for_cli


class GeminiCLILauncher:
    """
    Launcher that integrates Gemmie Agent with Gemini CLI.
    
    This launcher detects when Gemini CLI is started and automatically
    initializes Gemmie Agent to provide expert orchestration capabilities.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the Gemini CLI Launcher.
        
        Args:
            config_path: Optional path to configuration file
        """
        self.config_path = config_path or self._get_default_config_path()
        self.config = self._load_config()
        self.gemmie_agent: Optional[GemmieAgent] = None
        
    def _get_default_config_path(self) -> str:
        """Get default configuration path."""
        return str(aican_root / "config" / "gemini_cli_config.json")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration for Gemini CLI integration."""
        default_config = {
            "gemmie_agent": {
                "auto_launch": True,
                "integration_mode": "full",
                "enable_sub_agents": True,
                "verbose_mode": True
            },
            "gemini_cli": {
                "working_directory": os.getcwd(),
                "shell_integration": True,
                "context_awareness": True
            },
            "agent_capabilities": {
                "code_assistance": True,
                "orchestration": True,
                "task_planning": True,
                "optimization": True
            }
        }
        
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    loaded_config = json.load(f)
                    # Merge with defaults
                    default_config.update(loaded_config)
            except Exception as e:
                print(f"⚠️  Warning: Could not load config from {self.config_path}: {e}")
                print("Using default configuration...")
        
        return default_config
    
    def _save_config(self):
        """Save current configuration."""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"⚠️  Warning: Could not save config to {self.config_path}: {e}")
    
    async def launch(self) -> bool:
        """
        Launch Gemmie Agent for Gemini CLI integration.
        
        Returns:
            True if launch was successful, False otherwise
        """
        try:
            print("🚀 Starting Gemini CLI integration with Gemmie Agent...")
            
            # Create CLI context
            cli_context = {
                "session_id": f"gemini_cli_{os.getpid()}",
                "config": self.config,
                "working_directory": self.config["gemini_cli"]["working_directory"],
                "launcher_version": "1.0.0"
            }
            
            # Initialize Gemmie Agent
            self.gemmie_agent = GemmieAgent(gemini_cli_context=cli_context)
            
            if self.config["gemmie_agent"]["enable_sub_agents"]:
                print("🔧 Initializing sub-agents (Tu Agent & Code Agent)...")
                await self.gemmie_agent.initialize_sub_agents()
            
            # Display launch information
            if self.config["gemmie_agent"]["verbose_mode"]:
                await self._display_launch_info()
            
            print("✅ Gemmie Agent successfully integrated with Gemini CLI!")
            return True
            
        except Exception as e:
            print(f"❌ Failed to launch Gemmie Agent: {e}")
            return False
    
    async def _display_launch_info(self):
        """Display detailed launch information."""
        session_summary = await self.gemmie_agent.get_session_summary()
        
        print(f"""
╭─────────────────────────────────────────────────────────────╮
│                🔮 GEMMIE AGENT LAUNCHED                     │
├─────────────────────────────────────────────────────────────┤
│ Session ID: {session_summary['session_id']:<43} │
│ Integration Mode: {self.config['gemmie_agent']['integration_mode']:<39} │
│ Working Directory: {os.getcwd():<38} │
├─────────────────────────────────────────────────────────────┤
│ 🤖 AVAILABLE AGENTS:                                        │
│   • Gemmie (CLI Expert) ✅                                  │
│   • Tu Agent (Orchestrator) {'✅' if session_summary['agent_info']['sub_agents']['tu_agent'] else '❌':<25} │
│   • Code Agent (Development) {'✅' if session_summary['agent_info']['sub_agents']['code_agent'] else '❌':<24} │
├─────────────────────────────────────────────────────────────┤
│ 🛠️  CAPABILITIES:                                            │
│   • Agent Orchestration & Coordination                     │
│   • Code Generation & Analysis                             │
│   • Task Decomposition & Planning                          │
│   • Gemini CLI Context Awareness                           │
│   • Real-time Assistance & Optimization                    │
├─────────────────────────────────────────────────────────────┤
│ 💡 QUICK START:                                             │
│   • Ask for help: "What can you do?"                       │
│   • Code assistance: "Help me write a Python function"     │
│   • Orchestration: "Coordinate a deployment workflow"      │
│   • Status check: "What's my current session status?"      │
╰─────────────────────────────────────────────────────────────╯
""")
    
    async def interactive_mode(self):
        """
        Run Gemmie Agent in interactive mode for direct CLI integration.
        """
        if not self.gemmie_agent:
            print("❌ Gemmie Agent not initialized. Run launch() first.")
            return
        
        print("\n🎯 Entering interactive mode. Type 'help' for assistance or 'exit' to quit.")
        
        from aican.agents.base import AgentContext, Message
        
        while True:
            try:
                user_input = input("\n💬 ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['exit', 'quit', 'bye', 'q']:
                    print("👋 Goodbye! Gemmie Agent session ended.")
                    break
                
                # Special commands
                if user_input.lower() == 'status':
                    summary = await self.gemmie_agent.get_session_summary()
                    print(f"\n📊 **Session Status:**")
                    print(f"   • Active Tasks: {summary['session_stats']['active_tasks']}")
                    print(f"   • Completed Tasks: {summary['session_stats']['completed_tasks']}")
                    print(f"   • Success Rate: {summary['session_stats']['success_rate']:.1%}")
                    continue
                
                if user_input.lower() == 'config':
                    print(f"\n⚙️  **Current Configuration:**")
                    print(json.dumps(self.config, indent=2))
                    continue
                
                # Convert to AiCanAgentState format for Gemmie Agent
                from aican.state.models import AiCanAgentState
                
                state = AiCanAgentState({
                    "messages": [{"content": user_input, "role": "user"}],
                    "session_id": self.gemmie_agent.cli_session_id,
                    "metadata": {"source": "gemini_cli_launcher"}
                })
                
                print("🤔 Processing...")
                response = await self.gemmie_agent.execute(state)
                
                print(f"\n{response.get('response', 'Task completed')}")
                
                if not response.get('success', False):
                    print("\n⚠️  Task may need additional attention or clarification.")
                
            except KeyboardInterrupt:
                print("\n\n👋 Interrupted. Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
                print("Please try again or type 'exit' to quit.")
    
    async def run_with_gemini_cli(self, gemini_command: Optional[str] = None):
        """
        Run Gemmie Agent alongside Gemini CLI.
        
        Args:
            gemini_command: Optional Gemini CLI command to execute
        """
        # Launch Gemmie Agent
        success = await self.launch()
        if not success:
            return
        
        # If specific command provided, process it
        if gemini_command:
            print(f"\n🎯 Processing Gemini CLI command: {gemini_command}")
            
            from aican.state.models import AiCanAgentState
            
            state = AiCanAgentState({
                "messages": [{"content": gemini_command, "role": "user"}],
                "session_id": self.gemmie_agent.cli_session_id,
                "metadata": {"source": "gemini_cli_command"}
            })
            
            response = await self.gemmie_agent.execute(state)
            
            print(f"\n🔮 Gemmie Response:\n{response.get('response', 'Task completed')}")
        else:
            # Enter interactive mode
            await self.interactive_mode()


def main():
    """Main entry point for Gemini CLI Launcher."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Launch Gemmie Agent for Gemini CLI integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Launch with interactive mode
  python gemini_cli_launcher.py
  
  # Launch with specific command
  python gemini_cli_launcher.py --command "Help me write a Python script"
  
  # Launch with custom config
  python gemini_cli_launcher.py --config /path/to/config.json
  
  # Launch with verbose output
  python gemini_cli_launcher.py --verbose
        """
    )
    
    parser.add_argument(
        "--command", "-c",
        help="Execute specific command with Gemmie Agent"
    )
    
    parser.add_argument(
        "--config",
        help="Path to configuration file"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--no-sub-agents",
        action="store_true",
        help="Disable sub-agent initialization"
    )
    
    args = parser.parse_args()
    
    # Create launcher
    launcher = GeminiCLILauncher(config_path=args.config)
    
    # Update config based on arguments
    if args.verbose:
        launcher.config["gemmie_agent"]["verbose_mode"] = True
    
    if args.no_sub_agents:
        launcher.config["gemmie_agent"]["enable_sub_agents"] = False
    
    # Run launcher
    async def run():
        await launcher.run_with_gemini_cli(args.command)
    
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\n👋 Launcher interrupted. Goodbye!")
    except Exception as e:
        print(f"❌ Launcher error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()