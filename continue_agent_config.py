#!/usr/bin/env python3
"""
Continue Agent Configuration and Integration
Integrates the autonomous continue agent with the AiCan 2.0 system
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class ContinueAgentConfig:
    """Configuration for the autonomous continue agent"""
    
    # General settings
    enabled: bool = True
    max_concurrent_tasks: int = 3
    default_timeout: int = 30
    default_max_iterations: int = 20
    default_max_cost_usd: float = 5.0
    
    # Platform configurations
    openai_api_key: str = ""
    claude_api_key: str = ""
    anthropic_api_key: str = ""
    
    # Web automation settings
    headless_browser: bool = True
    browser_timeout: int = 60
    wait_between_continues: float = 3.0
    
    # Safety settings
    safety_checks_enabled: bool = True
    cost_limit_enforcement: bool = True
    content_filtering: bool = True
    
    # Detection patterns
    continue_patterns: List[str] = None
    completion_patterns: List[str] = None
    
    # Logging and monitoring
    detailed_logging: bool = True
    save_outputs: bool = True
    monitor_costs: bool = True
    
    def __post_init__(self):
        # Load API keys from environment
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        self.claude_api_key = os.getenv("CLAUDE_API_KEY", "")
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "")
        
        # Set default patterns if not provided
        if self.continue_patterns is None:
            self.continue_patterns = [
                "continue",
                "please continue",
                "keep going", 
                "continue writing",
                "continue the response",
                "please proceed",
                "go on",
                "continue with the next part"
            ]
            
        if self.completion_patterns is None:
            self.completion_patterns = [
                "task complete",
                "finished",
                "done",
                "completed successfully",
                "final result",
                "conclusion",
                "summary:",
                "in conclusion"
            ]

    @classmethod
    def from_file(cls, config_path: Path) -> 'ContinueAgentConfig':
        """Load configuration from file"""
        if config_path.exists():
            with open(config_path, 'r') as f:
                data = json.load(f)
            return cls(**data)
        else:
            # Create default config
            config = cls()
            config.save_to_file(config_path)
            return config
            
    def save_to_file(self, config_path: Path):
        """Save configuration to file"""
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w') as f:
            json.dump(asdict(self), f, indent=2)

class ContinueAgentPresets:
    """Predefined task presets for common use cases"""
    
    @staticmethod
    def get_preset(preset_name: str) -> Dict[str, Any]:
        """Get predefined task configuration"""
        presets = {
            "code_generation": {
                "description": "Generate complete code solutions",
                "completion_criteria": [
                    "complete code",
                    "final version",
                    "here's the complete",
                    "implementation complete"
                ],
                "continue_phrase": "Please continue with the code implementation.",
                "max_iterations": 15
            },
            
            "documentation": {
                "description": "Generate comprehensive documentation",
                "completion_criteria": [
                    "documentation complete",
                    "guide finished",
                    "comprehensive overview complete"
                ],
                "continue_phrase": "Please continue writing the documentation.",
                "max_iterations": 20
            },
            
            "analysis": {
                "description": "Perform detailed analysis",
                "completion_criteria": [
                    "analysis complete",
                    "final analysis",
                    "conclusion reached",
                    "summary of findings"
                ],
                "continue_phrase": "Please continue the analysis.",
                "max_iterations": 10
            },
            
            "creative_writing": {
                "description": "Creative writing tasks",
                "completion_criteria": [
                    "story complete",
                    "the end",
                    "conclusion",
                    "final chapter"
                ],
                "continue_phrase": "Please continue the story.",
                "max_iterations": 25
            },
            
            "research": {
                "description": "Research and information gathering",
                "completion_criteria": [
                    "research complete",
                    "comprehensive research done",
                    "findings summary",
                    "research conclusion"
                ],
                "continue_phrase": "Please continue researching and provide more details.",
                "max_iterations": 15
            },
            
            "tutorial": {
                "description": "Step-by-step tutorials",
                "completion_criteria": [
                    "tutorial complete",
                    "final step",
                    "conclusion",
                    "you have completed"
                ],
                "continue_phrase": "Please continue with the next steps.",
                "max_iterations": 20
            }
        }
        
        return presets.get(preset_name, {})
    
    @staticmethod
    def list_presets() -> List[str]:
        """List available presets"""
        return [
            "code_generation",
            "documentation", 
            "analysis",
            "creative_writing",
            "research",
            "tutorial"
        ]

class ContinueAgentIntegration:
    """Integration with AiCan 2.0 system"""
    
    def __init__(self, config: ContinueAgentConfig):
        self.config = config
        self.config_dir = Path("config")
        self.config_dir.mkdir(exist_ok=True)
        
    def create_aican_agent_definition(self) -> Dict[str, Any]:
        """Create agent definition for AiCan system"""
        return {
            "name": "AutonomousContinueAgent",
            "type": "continue_agent",
            "description": "Autonomous agent that can continue AI model conversations without human intervention",
            "capabilities": [
                "automatic_continuation",
                "web_ui_automation", 
                "api_integration",
                "task_completion_detection",
                "cost_monitoring",
                "multi_platform_support"
            ],
            "supported_platforms": [
                "openai_api",
                "claude_api",
                "claude_web",
                "chatgpt_web",
                "custom_api"
            ],
            "config": asdict(self.config),
            "status": "active",
            "version": "1.0.0"
        }
        
    def register_with_aican(self) -> bool:
        """Register the continue agent with AiCan system"""
        try:
            # Create agent definition file
            agent_def = self.create_aican_agent_definition()
            agent_file = self.config_dir / "continue_agent_definition.json"
            
            with open(agent_file, 'w') as f:
                json.dump(agent_def, f, indent=2)
                
            # Update AiCan agent registry if it exists
            registry_file = Path("aican") / "agents" / "registry.json"
            if registry_file.exists():
                with open(registry_file, 'r') as f:
                    registry = json.load(f)
                    
                registry["agents"]["autonomous_continue_agent"] = agent_def
                
                with open(registry_file, 'w') as f:
                    json.dump(registry, f, indent=2)
                    
            return True
            
        except Exception as e:
            print(f"Failed to register with AiCan: {e}")
            return False
            
    def create_workflow_templates(self) -> Dict[str, Dict[str, Any]]:
        """Create workflow templates for common continue tasks"""
        templates = {}
        
        for preset_name in ContinueAgentPresets.list_presets():
            preset = ContinueAgentPresets.get_preset(preset_name)
            
            templates[f"continue_{preset_name}"] = {
                "name": f"Autonomous Continue - {preset_name.replace('_', ' ').title()}",
                "description": f"Automatically continue {preset['description']} until completion",
                "agent": "autonomous_continue_agent",
                "preset": preset_name,
                "config": preset,
                "triggers": [
                    "manual",
                    "scheduled",
                    "api_call"
                ],
                "outputs": [
                    "complete_content",
                    "execution_log",
                    "cost_report"
                ]
            }
            
        return templates
        
    def save_workflow_templates(self):
        """Save workflow templates to file"""
        templates = self.create_workflow_templates()
        template_file = self.config_dir / "continue_agent_workflows.json"
        
        with open(template_file, 'w') as f:
            json.dump(templates, f, indent=2)
            
        print(f"✅ Saved {len(templates)} workflow templates to {template_file}")

class ContinueAgentCLI:
    """Command-line interface for the continue agent"""
    
    def __init__(self):
        self.config = ContinueAgentConfig.from_file(Path("config/continue_agent_config.json"))
        self.integration = ContinueAgentIntegration(self.config)
        
    def setup(self):
        """Setup the continue agent"""
        print("🔧 Setting up Autonomous Continue Agent...")
        
        # Save configuration
        self.config.save_to_file(Path("config/continue_agent_config.json"))
        print("✅ Configuration saved")
        
        # Register with AiCan
        if self.integration.register_with_aican():
            print("✅ Registered with AiCan system")
        else:
            print("⚠️  Could not register with AiCan (this is optional)")
            
        # Save workflow templates
        self.integration.save_workflow_templates()
        
        # Create example environment file
        self.create_env_example()
        
        print("\n🎉 Autonomous Continue Agent setup complete!")
        print("\n📋 Next steps:")
        print("1. Add your API keys to .env file")
        print("2. Review config/continue_agent_config.json")
        print("3. Run: python autonomous_continue_agent.py")
        
    def create_env_example(self):
        """Create example environment file"""
        env_example = """# Autonomous Continue Agent Environment Variables

# OpenAI API (for GPT models)
OPENAI_API_KEY=your_openai_api_key_here

# Claude API (for Claude models) 
CLAUDE_API_KEY=your_claude_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional: Proxy settings for web automation
# HTTP_PROXY=http://proxy:port
# HTTPS_PROXY=https://proxy:port

# Optional: Browser settings
# BROWSER_EXECUTABLE_PATH=/path/to/browser
# BROWSER_USER_DATA_DIR=/path/to/user/data
"""
        
        env_file = Path(".env.continue_agent")
        if not env_file.exists():
            with open(env_file, 'w') as f:
                f.write(env_example)
            print(f"✅ Created {env_file} (add your API keys here)")

    def show_status(self):
        """Show agent status and configuration"""
        print("\n📊 Autonomous Continue Agent Status")
        print("=" * 50)
        
        # Configuration status
        print(f"Enabled: {self.config.enabled}")
        print(f"Max concurrent tasks: {self.config.max_concurrent_tasks}")
        print(f"Default max iterations: {self.config.default_max_iterations}")
        print(f"Default cost limit: ${self.config.default_max_cost_usd}")
        
        # API key status
        api_status = []
        if self.config.openai_api_key:
            api_status.append("OpenAI")
        if self.config.claude_api_key or self.config.anthropic_api_key:
            api_status.append("Claude/Anthropic")
            
        print(f"API keys configured: {', '.join(api_status) if api_status else 'None'}")
        
        # Available presets
        presets = ContinueAgentPresets.list_presets()
        print(f"Available presets: {len(presets)}")
        for preset in presets:
            print(f"  - {preset}")
            
    def list_workflows(self):
        """List available workflow templates"""
        workflows = self.integration.create_workflow_templates()
        
        print(f"\n📋 Available Workflow Templates ({len(workflows)})")
        print("=" * 50)
        
        for workflow_id, workflow in workflows.items():
            print(f"\n{workflow['name']}")
            print(f"  ID: {workflow_id}")
            print(f"  Description: {workflow['description']}")
            print(f"  Preset: {workflow['preset']}")

def main():
    """Main CLI function"""
    import sys
    
    cli = ContinueAgentCLI()
    
    if len(sys.argv) < 2:
        print("Usage: python continue_agent_config.py <command>")
        print("\nCommands:")
        print("  setup     - Setup the autonomous continue agent")
        print("  status    - Show agent status and configuration")
        print("  workflows - List available workflow templates")
        return
        
    command = sys.argv[1].lower()
    
    if command == "setup":
        cli.setup()
    elif command == "status":
        cli.show_status()
    elif command == "workflows":
        cli.list_workflows()
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main()