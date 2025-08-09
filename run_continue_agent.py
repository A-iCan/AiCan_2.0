#!/usr/bin/env python3
"""
Autonomous Continue Agent Runner
Integrates with AiCan 2.0 system and provides easy task execution
"""

import asyncio
import json
import logging
import sys
import signal
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Import the continue agent system
from autonomous_continue_agent import (
    AutonomousContinueAgent, 
    ContinueTask, 
    ContinueConfig
)
from continue_agent_config import ContinueAgentConfig, ContinueAgentPresets

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ContinueAgentRunner:
    """Runner for autonomous continue agent tasks"""
    
    def __init__(self):
        self.config = ContinueAgentConfig.from_file(Path("config/continue_agent_config.json"))
        self.agent = None
        self.running = False
        
    async def initialize(self) -> bool:
        """Initialize the continue agent"""
        try:
            # Create continue config from agent config
            continue_config = ContinueConfig(
                timeout_seconds=self.config.default_timeout,
                max_cost_usd=self.config.default_max_cost_usd,
                wait_between_continues=self.config.wait_between_continues,
                safety_checks=self.config.safety_checks_enabled
            )
            
            self.agent = AutonomousContinueAgent(continue_config)
            logger.info("✅ Continue agent initialized")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize continue agent: {e}")
            return False
            
    async def run_task_from_preset(self, preset_name: str, prompt: str, task_id: str = None) -> bool:
        """Run a task using a predefined preset"""
        if not self.agent:
            logger.error("Agent not initialized")
            return False
            
        # Get preset configuration
        preset_config = ContinueAgentPresets.get_preset(preset_name)
        if not preset_config:
            logger.error(f"Unknown preset: {preset_name}")
            return False
            
        # Create task ID if not provided
        if not task_id:
            task_id = f"{preset_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
        # Determine platform (prefer API if available)
        platform = "openai_api" if self.config.openai_api_key else "claude_web"
        
        # Create task
        task = ContinueTask(
            task_id=task_id,
            description=f"{preset_config['description']}: {prompt[:100]}...",
            platform=platform,
            initial_prompt=prompt,
            completion_criteria=preset_config.get("completion_criteria", []),
            max_iterations=preset_config.get("max_iterations", self.config.default_max_iterations),
            continue_phrase=preset_config.get("continue_phrase", "continue")
        )
        
        logger.info(f"🚀 Starting task: {task.description}")
        logger.info(f"   Platform: {platform}")
        logger.info(f"   Max iterations: {task.max_iterations}")
        
        # Add and execute task
        self.agent.add_task(task)
        results = await self.agent.run_all_tasks()
        
        # Report results
        success = results[0] if results else False
        if success:
            logger.info(f"✅ Task completed successfully: {task_id}")
            await self._save_task_output(task)
        else:
            logger.error(f"❌ Task failed: {task_id}")
            
        return success
        
    async def run_custom_task(self, 
                             description: str,
                             prompt: str, 
                             platform: str = "auto",
                             completion_criteria: List[str] = None,
                             max_iterations: int = None,
                             continue_phrase: str = "continue",
                             task_id: str = None) -> bool:
        """Run a custom task"""
        if not self.agent:
            logger.error("Agent not initialized")
            return False
            
        # Auto-select platform
        if platform == "auto":
            if self.config.openai_api_key:
                platform = "openai_api"
            elif self.config.claude_api_key:
                platform = "claude_api"
            else:
                platform = "claude_web"
                
        # Create task ID if not provided
        if not task_id:
            task_id = f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
        # Use defaults if not specified
        if max_iterations is None:
            max_iterations = self.config.default_max_iterations
        if completion_criteria is None:
            completion_criteria = ["task complete", "finished", "done"]
            
        # Create task
        task = ContinueTask(
            task_id=task_id,
            description=description,
            platform=platform,
            initial_prompt=prompt,
            completion_criteria=completion_criteria,
            max_iterations=max_iterations,
            continue_phrase=continue_phrase
        )
        
        logger.info(f"🚀 Starting custom task: {description}")
        
        # Add and execute task
        self.agent.add_task(task)
        results = await self.agent.run_all_tasks()
        
        # Report results
        success = results[0] if results else False
        if success:
            logger.info(f"✅ Custom task completed: {task_id}")
            await self._save_task_output(task)
        else:
            logger.error(f"❌ Custom task failed: {task_id}")
            
        return success
        
    async def _save_task_output(self, task: ContinueTask):
        """Save task output to file"""
        if not self.config.save_outputs:
            return
            
        output_dir = Path("outputs/continue_agent")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save complete output
        output_file = output_dir / f"{task.task_id}_output.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"Task: {task.description}\n")
            f.write(f"Platform: {task.platform}\n")
            f.write(f"Created: {task.created_at}\n")
            f.write(f"Status: {task.status}\n")
            f.write(f"Iterations: {task.iterations}\n")
            f.write(f"Initial Prompt:\n{task.initial_prompt}\n")
            f.write("\n" + "="*80 + "\n")
            f.write("COMPLETE OUTPUT:\n")
            f.write("="*80 + "\n\n")
            
            for i, output in enumerate(task.outputs):
                f.write(f"\n--- Iteration {i+1} ---\n")
                f.write(output)
                f.write("\n")
                
        # Save metadata
        metadata_file = output_dir / f"{task.task_id}_metadata.json"
        metadata = {
            "task_id": task.task_id,
            "description": task.description,
            "platform": task.platform,
            "status": task.status,
            "iterations": task.iterations,
            "created_at": task.created_at.isoformat(),
            "outputs_count": len(task.outputs),
            "errors": task.errors,
            "completion_criteria": task.completion_criteria
        }
        
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
            
        logger.info(f"💾 Saved outputs to {output_file}")

class ContinueAgentCLI:
    """Command-line interface for running continue agent tasks"""
    
    def __init__(self):
        self.runner = ContinueAgentRunner()
        
    async def interactive_mode(self):
        """Interactive mode for creating and running tasks"""
        print("""
╔══════════════════════════════════════════════════════════════╗
║         🤖 Autonomous Continue Agent - Interactive Mode      ║
╚══════════════════════════════════════════════════════════════╝
        """)
        
        if not await self.runner.initialize():
            print("❌ Failed to initialize agent")
            return
            
        while True:
            print("\n📋 Available options:")
            print("1. Run task with preset")
            print("2. Run custom task")
            print("3. List available presets")
            print("4. Show configuration")
            print("5. Exit")
            
            choice = input("\nSelect option (1-5): ").strip()
            
            if choice == "1":
                await self._run_preset_task()
            elif choice == "2":
                await self._run_custom_task()
            elif choice == "3":
                self._list_presets()
            elif choice == "4":
                self._show_config()
            elif choice == "5":
                print("👋 Goodbye!")
                break
            else:
                print("❌ Invalid option")
                
    async def _run_preset_task(self):
        """Run a task with a preset"""
        presets = ContinueAgentPresets.list_presets()
        
        print(f"\n📝 Available presets:")
        for i, preset in enumerate(presets, 1):
            description = ContinueAgentPresets.get_preset(preset).get("description", "")
            print(f"{i}. {preset} - {description}")
            
        try:
            choice = int(input(f"\nSelect preset (1-{len(presets)}): ")) - 1
            if 0 <= choice < len(presets):
                preset_name = presets[choice]
                
                print(f"\n✏️  Selected preset: {preset_name}")
                prompt = input("Enter your prompt: ").strip()
                
                if prompt:
                    print(f"\n🚀 Running task with preset '{preset_name}'...")
                    success = await self.runner.run_task_from_preset(preset_name, prompt)
                    
                    if success:
                        print("✅ Task completed successfully!")
                    else:
                        print("❌ Task failed!")
                else:
                    print("❌ Prompt cannot be empty")
            else:
                print("❌ Invalid preset selection")
        except ValueError:
            print("❌ Invalid input")
            
    async def _run_custom_task(self):
        """Run a custom task"""
        print("\n🛠️  Custom Task Configuration")
        
        description = input("Task description: ").strip()
        if not description:
            print("❌ Description cannot be empty")
            return
            
        prompt = input("Initial prompt: ").strip()
        if not prompt:
            print("❌ Prompt cannot be empty")
            return
            
        # Optional settings
        platform = input("Platform (auto/openai_api/claude_web): ").strip() or "auto"
        max_iterations = input("Max iterations (default 20): ").strip()
        continue_phrase = input("Continue phrase (default 'continue'): ").strip() or "continue"
        completion_criteria = input("Completion criteria (comma-separated): ").strip()
        
        # Parse optional inputs
        try:
            max_iterations = int(max_iterations) if max_iterations else None
        except ValueError:
            max_iterations = None
            
        completion_list = [c.strip() for c in completion_criteria.split(",")] if completion_criteria else None
        
        print(f"\n🚀 Running custom task...")
        success = await self.runner.run_custom_task(
            description=description,
            prompt=prompt,
            platform=platform,
            completion_criteria=completion_list,
            max_iterations=max_iterations,
            continue_phrase=continue_phrase
        )
        
        if success:
            print("✅ Custom task completed successfully!")
        else:
            print("❌ Custom task failed!")
            
    def _list_presets(self):
        """List available presets with details"""
        presets = ContinueAgentPresets.list_presets()
        
        print(f"\n📋 Available Presets ({len(presets)}):")
        print("=" * 60)
        
        for preset in presets:
            config = ContinueAgentPresets.get_preset(preset)
            print(f"\n🎯 {preset}")
            print(f"   Description: {config.get('description', 'N/A')}")
            print(f"   Max iterations: {config.get('max_iterations', 'N/A')}")
            print(f"   Continue phrase: {config.get('continue_phrase', 'N/A')}")
            
    def _show_config(self):
        """Show current configuration"""
        config = self.runner.config
        
        print(f"\n⚙️  Current Configuration:")
        print("=" * 40)
        print(f"Enabled: {config.enabled}")
        print(f"Max concurrent tasks: {config.max_concurrent_tasks}")
        print(f"Default timeout: {config.default_timeout}s")
        print(f"Default max iterations: {config.default_max_iterations}")
        print(f"Default max cost: ${config.default_max_cost_usd}")
        print(f"Safety checks: {config.safety_checks_enabled}")
        print(f"Save outputs: {config.save_outputs}")
        
        # API key status
        api_keys = []
        if config.openai_api_key:
            api_keys.append("OpenAI")
        if config.claude_api_key or config.anthropic_api_key:
            api_keys.append("Claude/Anthropic")
            
        print(f"API keys: {', '.join(api_keys) if api_keys else 'None configured'}")

async def main():
    """Main entry point"""
    
    # Check command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "preset" and len(sys.argv) >= 4:
            # Direct preset execution: python run_continue_agent.py preset <preset_name> "<prompt>"
            preset_name = sys.argv[2]
            prompt = sys.argv[3]
            
            runner = ContinueAgentRunner()
            if await runner.initialize():
                success = await runner.run_task_from_preset(preset_name, prompt)
                return 0 if success else 1
            else:
                return 1
                
        elif command == "custom" and len(sys.argv) >= 4:
            # Direct custom execution: python run_continue_agent.py custom "<description>" "<prompt>"
            description = sys.argv[2]
            prompt = sys.argv[3]
            
            runner = ContinueAgentRunner()
            if await runner.initialize():
                success = await runner.run_custom_task(description, prompt)
                return 0 if success else 1
            else:
                return 1
                
        elif command == "help":
            print("Usage:")
            print("  python run_continue_agent.py                          - Interactive mode")
            print("  python run_continue_agent.py preset <name> \"<prompt>\"  - Run preset")
            print("  python run_continue_agent.py custom \"<desc>\" \"<prompt>\" - Run custom")
            print("  python run_continue_agent.py help                     - Show this help")
            return 0
    
    # Default: interactive mode
    cli = ContinueAgentCLI()
    
    try:
        await cli.interactive_mode()
        return 0
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)