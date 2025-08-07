#!/usr/bin/env python3
"""
VS Code OpenAI Extension Integration for AiCan Project
Configures and integrates VS Code OpenAI extensions with the AiCan workflow system
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Optional
import asyncio
from datetime import datetime


class VSCodeOpenAIIntegration:
    """Manages VS Code OpenAI extension integration with AiCan"""
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.vscode_dir = self.project_root / ".vscode"
        self.settings_file = self.vscode_dir / "settings.json"
        self.extensions_installed = []
        
    def check_installed_extensions(self) -> list:
        """Check which OpenAI extensions are installed"""
        try:
            result = subprocess.run(
                ["code", "--list-extensions"],
                capture_output=True,
                text=True,
                check=True
            )
            extensions = result.stdout.strip().split('\n')
            openai_extensions = [ext for ext in extensions if 'openai' in ext.lower()]
            self.extensions_installed = openai_extensions
            return openai_extensions
        except subprocess.CalledProcessError as e:
            print(f"Error checking extensions: {e}")
            return []
    
    def create_vscode_settings(self) -> Dict[str, Any]:
        """Create optimized VS Code settings for OpenAI extensions"""
        settings = {
            # Andrew Butson's VS Code OpenAI settings
            "vscode-openai.apiKey": "${env:OPENAI_API_KEY}",
            "vscode-openai.model": "gpt-4-turbo-preview",
            "vscode-openai.temperature": 0.7,
            "vscode-openai.maxTokens": 4096,
            "vscode-openai.topP": 1,
            "vscode-openai.frequencyPenalty": 0,
            "vscode-openai.presencePenalty": 0,
            "vscode-openai.enableCodeCompletion": True,
            "vscode-openai.enableInlineCompletion": True,
            "vscode-openai.enableChatPanel": True,
            "vscode-openai.showTokenCount": True,
            "vscode-openai.streamResponses": True,
            
            # OpenAI ChatGPT extension settings
            "chatgpt.apiKey": "${env:OPENAI_API_KEY}",
            "chatgpt.model": "gpt-4-turbo-preview",
            "chatgpt.temperature": 0.7,
            "chatgpt.maxTokens": 4096,
            "chatgpt.enableAutoSave": True,
            "chatgpt.enableContextMenu": True,
            
            # OpenAI Developer extension settings
            "openai-developer.apiKey": "${env:OPENAI_API_KEY}",
            "openai-developer.defaultModel": "gpt-4-turbo-preview",
            "openai-developer.enableCodeGeneration": True,
            "openai-developer.enableRefactoring": True,
            "openai-developer.enableDocumentation": True,
            "openai-developer.enableTesting": True,
            
            # AiCan project specific settings
            "aican.openai.integration": {
                "enabled": True,
                "autoSync": True,
                "workflowIntegration": True,
                "agentCollaboration": True,
                "outputChannel": "AiCan-OpenAI",
                "logLevel": "info",
                "projectContext": {
                    "type": "AI Agent System",
                    "framework": "AiCan",
                    "language": "Python",
                    "features": [
                        "Code Generation",
                        "Workflow Automation",
                        "Agent Orchestration",
                        "N8N Integration",
                        "Notion Integration"
                    ]
                }
            },
            
            # Output and logging settings
            "vscode-openai.outputChannel": "OpenAI",
            "vscode-openai.logLevel": "info",
            "vscode-openai.saveHistory": True,
            "vscode-openai.historyPath": "${workspaceFolder}/.vscode/openai-history",
            
            # Performance settings
            "vscode-openai.cacheResponses": True,
            "vscode-openai.cacheDuration": 3600,
            "vscode-openai.rateLimit": 60,
            "vscode-openai.retryAttempts": 3,
            "vscode-openai.timeout": 30000
        }
        
        return settings
    
    def setup_environment_variables(self):
        """Setup environment variables for OpenAI API"""
        env_file = self.project_root / ".env"
        env_content = []
        
        if env_file.exists():
            with open(env_file, 'r') as f:
                env_content = f.readlines()
        
        # Check if OPENAI_API_KEY is already set
        has_openai_key = any('OPENAI_API_KEY' in line for line in env_content)
        
        if not has_openai_key:
            print("\n⚠️  OPENAI_API_KEY not found in .env file")
            print("Please add your OpenAI API key to the .env file:")
            print("OPENAI_API_KEY=your-api-key-here\n")
            
            # Create a template
            env_content.append("\n# OpenAI API Configuration\n")
            env_content.append("OPENAI_API_KEY=your-api-key-here\n")
            env_content.append("OPENAI_ORG_ID=optional-org-id\n")
            
            with open(env_file, 'w') as f:
                f.writelines(env_content)
    
    def configure_workspace(self):
        """Configure VS Code workspace for OpenAI integration"""
        # Create .vscode directory if it doesn't exist
        self.vscode_dir.mkdir(exist_ok=True)
        
        # Load existing settings or create new
        existing_settings = {}
        if self.settings_file.exists():
            with open(self.settings_file, 'r') as f:
                try:
                    existing_settings = json.load(f)
                except json.JSONDecodeError:
                    existing_settings = {}
        
        # Merge with OpenAI settings
        openai_settings = self.create_vscode_settings()
        existing_settings.update(openai_settings)
        
        # Save settings
        with open(self.settings_file, 'w') as f:
            json.dump(existing_settings, f, indent=2)
        
        print(f"✅ VS Code settings configured at {self.settings_file}")
    
    def create_openai_tasks(self):
        """Create VS Code tasks for OpenAI operations"""
        tasks_file = self.vscode_dir / "tasks.json"
        
        tasks = {
            "version": "2.0.0",
            "tasks": [
                {
                    "label": "Generate Code with OpenAI",
                    "type": "shell",
                    "command": "python",
                    "args": [
                        "${workspaceFolder}/vscode_openai_integration.py",
                        "generate",
                        "${input:prompt}"
                    ],
                    "group": "build",
                    "presentation": {
                        "reveal": "always",
                        "panel": "new"
                    }
                },
                {
                    "label": "Refactor with OpenAI",
                    "type": "shell",
                    "command": "python",
                    "args": [
                        "${workspaceFolder}/vscode_openai_integration.py",
                        "refactor",
                        "${file}"
                    ],
                    "group": "build"
                },
                {
                    "label": "Generate Tests with OpenAI",
                    "type": "shell",
                    "command": "python",
                    "args": [
                        "${workspaceFolder}/vscode_openai_integration.py",
                        "test",
                        "${file}"
                    ],
                    "group": "test"
                },
                {
                    "label": "Document with OpenAI",
                    "type": "shell",
                    "command": "python",
                    "args": [
                        "${workspaceFolder}/vscode_openai_integration.py",
                        "document",
                        "${file}"
                    ],
                    "group": "build"
                }
            ],
            "inputs": [
                {
                    "id": "prompt",
                    "type": "promptString",
                    "description": "Enter your prompt for OpenAI"
                }
            ]
        }
        
        with open(tasks_file, 'w') as f:
            json.dump(tasks, f, indent=2)
        
        print(f"✅ VS Code tasks configured at {tasks_file}")
    
    def create_keybindings(self):
        """Create keyboard shortcuts for OpenAI operations"""
        keybindings_file = self.vscode_dir / "keybindings.json"
        
        keybindings = [
            {
                "key": "ctrl+shift+g",
                "command": "vscode-openai.generateCode",
                "when": "editorTextFocus"
            },
            {
                "key": "ctrl+shift+r",
                "command": "vscode-openai.refactorCode",
                "when": "editorHasSelection"
            },
            {
                "key": "ctrl+shift+t",
                "command": "vscode-openai.generateTests",
                "when": "editorTextFocus"
            },
            {
                "key": "ctrl+shift+d",
                "command": "vscode-openai.generateDocs",
                "when": "editorTextFocus"
            },
            {
                "key": "ctrl+shift+q",
                "command": "vscode-openai.askQuestion",
                "when": "editorTextFocus"
            }
        ]
        
        with open(keybindings_file, 'w') as f:
            json.dump(keybindings, f, indent=2)
        
        print(f"✅ Keyboard shortcuts configured at {keybindings_file}")
    
    def install_missing_extensions(self):
        """Install recommended OpenAI extensions"""
        recommended_extensions = [
            "AndrewButson.vscode-openai",
            "openai.chatgpt",
            "manassahu.openai-developer"
        ]
        
        for ext in recommended_extensions:
            if ext.lower() not in [e.lower() for e in self.extensions_installed]:
                print(f"Installing {ext}...")
                try:
                    subprocess.run(
                        ["code", "--install-extension", ext],
                        check=True
                    )
                    print(f"✅ Installed {ext}")
                except subprocess.CalledProcessError:
                    print(f"❌ Failed to install {ext}")
    
    def test_integration(self):
        """Test the OpenAI integration"""
        test_file = self.project_root / "test_openai_integration.py"
        
        test_content = '''#!/usr/bin/env python3
"""Test VS Code OpenAI Integration"""

import os
from openai import OpenAI

def test_openai_connection():
    """Test OpenAI API connection"""
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key or api_key == "your-api-key-here":
        print("❌ OPENAI_API_KEY not configured")
        print("Please set your OpenAI API key in the .env file")
        return False
    
    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Say 'Integration successful!'"}],
            max_tokens=10
        )
        print(f"✅ OpenAI API Connected: {response.choices[0].message.content}")
        return True
    except Exception as e:
        print(f"❌ OpenAI API Error: {e}")
        return False

if __name__ == "__main__":
    test_openai_connection()
'''
        
        with open(test_file, 'w') as f:
            f.write(test_content)
        
        print(f"✅ Test file created at {test_file}")
        return test_file
    
    def create_integration_agent(self):
        """Create an AiCan agent for OpenAI integration"""
        agent_file = self.project_root / "aican" / "agents" / "openai_integration_agent.py"
        
        agent_content = '''"""OpenAI Integration Agent for AiCan"""

from typing import Dict, Any, Optional
import asyncio
from openai import AsyncOpenAI
import os

from aican.agents.enhanced_base_agent import EnhancedBaseAgent


class OpenAIIntegrationAgent(EnhancedBaseAgent):
    """Agent for integrating OpenAI capabilities into AiCan workflows"""
    
    def __init__(self):
        super().__init__(
            name="OpenAI Integration Agent",
            description="Integrates OpenAI GPT models with AiCan workflows"
        )
        self.client = None
        self.model = "gpt-4-turbo-preview"
        
    async def initialize(self) -> bool:
        """Initialize OpenAI client"""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            self.logger.error("OPENAI_API_KEY not found")
            return False
            
        self.client = AsyncOpenAI(api_key=api_key)
        self.logger.info("OpenAI client initialized")
        return True
    
    async def generate_code(self, prompt: str, language: str = "python") -> str:
        """Generate code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a {language} code generator."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def refactor_code(self, code: str, instructions: str) -> str:
        """Refactor code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        prompt = f"""Refactor the following code according to these instructions:
{instructions}

Code:
{code}

Provide only the refactored code without explanations."""
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a code refactoring expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def generate_tests(self, code: str, framework: str = "pytest") -> str:
        """Generate tests for code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        prompt = f"""Generate comprehensive {framework} tests for the following code:

{code}

Include edge cases and error handling tests."""
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a {framework} test generator."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def document_code(self, code: str, style: str = "google") -> str:
        """Generate documentation for code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        prompt = f"""Add comprehensive {style}-style documentation to the following code:

{code}

Include docstrings, type hints, and inline comments where appropriate."""
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a documentation expert using {style} style."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process OpenAI-related tasks"""
        task_type = task.get("type")
        
        if task_type == "generate_code":
            result = await self.generate_code(
                task.get("prompt"),
                task.get("language", "python")
            )
        elif task_type == "refactor":
            result = await self.refactor_code(
                task.get("code"),
                task.get("instructions")
            )
        elif task_type == "generate_tests":
            result = await self.generate_tests(
                task.get("code"),
                task.get("framework", "pytest")
            )
        elif task_type == "document":
            result = await self.document_code(
                task.get("code"),
                task.get("style", "google")
            )
        else:
            result = "Unknown task type"
        
        return {
            "status": "completed",
            "result": result,
            "task_type": task_type
        }
'''
        
        agent_file.parent.mkdir(parents=True, exist_ok=True)
        with open(agent_file, 'w') as f:
            f.write(agent_content)
        
        print(f"✅ OpenAI Integration Agent created at {agent_file}")
    
    async def run_setup(self):
        """Run the complete setup process"""
        print("🚀 VS Code OpenAI Integration Setup for AiCan")
        print("=" * 50)
        
        # Check installed extensions
        print("\n📦 Checking installed extensions...")
        extensions = self.check_installed_extensions()
        if extensions:
            print(f"Found extensions: {', '.join(extensions)}")
        else:
            print("No OpenAI extensions found")
        
        # Install missing extensions
        print("\n📥 Installing recommended extensions...")
        self.install_missing_extensions()
        
        # Setup environment variables
        print("\n🔐 Setting up environment variables...")
        self.setup_environment_variables()
        
        # Configure workspace
        print("\n⚙️  Configuring VS Code workspace...")
        self.configure_workspace()
        
        # Create tasks
        print("\n📋 Creating VS Code tasks...")
        self.create_openai_tasks()
        
        # Create keybindings
        print("\n⌨️  Creating keyboard shortcuts...")
        self.create_keybindings()
        
        # Create integration agent
        print("\n🤖 Creating OpenAI Integration Agent...")
        self.create_integration_agent()
        
        # Create test file
        print("\n🧪 Creating test file...")
        test_file = self.test_integration()
        
        print("\n" + "=" * 50)
        print("✅ VS Code OpenAI Integration Setup Complete!")
        print("\nNext steps:")
        print("1. Add your OpenAI API key to .env file")
        print("2. Reload VS Code window (Cmd+R or Ctrl+R)")
        print(f"3. Test the integration: python {test_file}")
        print("\nKeyboard shortcuts:")
        print("  Ctrl+Shift+G - Generate code")
        print("  Ctrl+Shift+R - Refactor selected code")
        print("  Ctrl+Shift+T - Generate tests")
        print("  Ctrl+Shift+D - Generate documentation")
        print("  Ctrl+Shift+Q - Ask question")
        
        return True


async def main():
    """Main setup function"""
    integration = VSCodeOpenAIIntegration()
    await integration.run_setup()


if __name__ == "__main__":
    asyncio.run(main())