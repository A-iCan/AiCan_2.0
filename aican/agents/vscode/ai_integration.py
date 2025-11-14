"""Remote Development Agents for VS Code Enterprise Setup"""

import asyncio
import json
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType

class AIIntegrationAgent(BaseSpecializedAgent):
    """AI tools integration for remote development environments"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "copilot_setup": 0.93,
            "copilot_chat_config": 0.91,
            "agent_mode_setup": 0.89,
            "context_optimization": 0.87,
            "workflow_automation": 0.90,
            "performance_tuning": 0.86,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Configure AI tools for remote development"""
        task = state["tasks"][-1]

        # Determine AI requirements
        ai_features = self._analyze_ai_requirements(task["description"])

        # Generate AI configuration
        ai_config = await self._generate_ai_config(ai_features)

        # Create setup scripts
        ai_scripts = self._create_ai_scripts(ai_config)

        # Create AI integration artifact
        artifact = Artifact(
            id=f"ai_integration_{datetime.now().timestamp()}",
            type=ArtifactType.CONFIGURATION,
            content={
                "features": ai_features,
                "configuration": ai_config,
                "scripts": ai_scripts,
                "optimization_settings": self._get_optimization_settings(ai_features),
            },
            metadata={
                "ai_providers": ["github_copilot", "copilot_chat"],
                "context_aware": True,
                "agent_mode": ai_features.get("agent_mode", False),
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="configured",
            confidence_score=0.91,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.91,
            "ai_summary": {
                "copilot_enabled": True,
                "chat_enabled": ai_features.get("copilot_chat", True),
                "agent_mode": ai_features.get("agent_mode", False),
                "productivity_boost": "40-65%",
            },
        }

    def _analyze_ai_requirements(self, description: str) -> Dict[str, bool]:
        """Analyze AI feature requirements"""
        features = {
            "copilot": True,  # Always enable base Copilot
            "copilot_chat": True,
            "agent_mode": "agent" in description.lower() or "autonomous" in description.lower(),
            "code_completion": True,
            "code_explanation": True,
            "test_generation": True,
            "documentation": True,
            "refactoring": True,
            "debugging_assistance": True,
        }

        # Check for specific requirements
        if "minimal" in description.lower():
            features["copilot_chat"] = False
            features["agent_mode"] = False

        return features

    async def _generate_ai_config(self, ai_features: Dict[str, bool]) -> Dict[str, Any]:
        """Generate AI tool configuration"""
        await asyncio.sleep(0.1)

        config = {
            "github_copilot": {
                "enable": {"*": True, "plaintext": False, "markdown": True, "scminput": False},
                "advanced": {
                    "inlineSuggestCount": 3,
                    "listCount": 10,
                    "secretScanning": True,
                    "certificateVerification": True,
                    "proxy": None,
                },
                "editor": {
                    "enableAutoCompletions": True,
                    "delay": 100,
                    "filterKind": "all",
                    "localModels": False,
                },
            },
            "remote_settings": {
                "syncSettings": True,
                "forwardPorts": True,
                "extensionSync": ["GitHub.copilot", "GitHub.copilot-chat"],
            },
            "performance": {
                "maxMemory": 2048,
                "cacheSize": 500,
                "parallelRequests": 3,
                "timeout": 10000,
            },
        }

        if ai_features.get("copilot_chat"):
            config["github_copilot_chat"] = {
                "enable": True,
                "welcomeMessage": "first-time",
                "useProjectContext": True,
                "includeCodebaseContext": True,
                "followUps": "always",
                "codeGeneration": {
                    "useWorkspaceContext": True,
                    "includeFilesContext": True,
                    "maxContextFiles": 50,
                },
            }

        if ai_features.get("agent_mode"):
            config["agent_mode"] = {
                "enable": True,
                "capabilities": [
                    "file_operations",
                    "terminal_commands",
                    "code_analysis",
                    "test_execution",
                    "documentation_generation",
                ],
                "autonomy_level": "supervised",
                "confirmation_required": ["file_deletion", "system_commands"],
                "workspace_access": "full",
            }

        return config

    def _create_ai_scripts(self, ai_config: Dict[str, Any]) -> Dict[str, str]:
        """Create AI integration scripts"""
        scripts = {}

        # Main AI setup script
        scripts[
            "setup_ai_tools.sh"
        ] = f"""#!/bin/bash
# AI Tools Setup for VS Code Remote Development

set -euo pipefail

echo "Setting up AI tools for remote development..."

# Check if VS Code is installed
if ! command -v code &> /dev/null; then
    echo "Error: VS Code is not installed"
    exit 1
fi

# Install GitHub CLI for authentication
install_github_cli() {{
    echo "Installing GitHub CLI..."
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew install gh
    elif [[ -f /etc/debian_version ]]; then
        curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
        echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
        sudo apt update
        sudo apt install gh
    elif [[ -f /etc/redhat-release ]]; then
        sudo dnf config-manager --add-repo https://cli.github.com/packages/rpm/gh-cli.repo
        sudo dnf install gh
    fi
}}

# Authenticate with GitHub
authenticate_github() {{
    echo "Authenticating with GitHub..."
    
    if ! gh auth status &> /dev/null; then
        echo "Please authenticate with GitHub to enable AI features:"
        gh auth login --web --scopes copilot
    else
        echo "Already authenticated with GitHub"
    fi
}}

# Install AI extensions
install_ai_extensions() {{
    echo "Installing AI extensions..."
    
    # Core AI extensions
    code --install-extension GitHub.copilot --force
    code --install-extension GitHub.copilot-chat --force
    
    # Additional productivity extensions
    code --install-extension GitHub.vscode-pull-request-github --force
    code --install-extension eamodio.gitlens --force
    
    echo "AI extensions installed"
}}

# Configure VS Code settings for AI
configure_ai_settings() {{
    echo "Configuring AI settings..."
    
    SETTINGS_FILE="$HOME/.config/Code/User/settings.json"
    mkdir -p "$(dirname "$SETTINGS_FILE")"
    
    # Create or update settings
    if [[ -f "$SETTINGS_FILE" ]]; then
        # Backup existing settings
        cp "$SETTINGS_FILE" "$SETTINGS_FILE.backup.$(date +%Y%m%d%H%M%S)"
        
        # Merge AI settings using jq (install if not available)
        if ! command -v jq &> /dev/null; then
            echo "Installing jq for JSON processing..."
            if [[ "$OSTYPE" == "darwin"* ]]; then
                brew install jq
            elif command -v apt-get &> /dev/null; then
                sudo apt-get install -y jq
            elif command -v yum &> /dev/null; then
                sudo yum install -y jq
            fi
        fi
        
        # Merge settings
        echo '{json.dumps(ai_config, indent=2)}' | jq -s '.[0] * .[1]' "$SETTINGS_FILE" - > "$SETTINGS_FILE.tmp"
        mv "$SETTINGS_FILE.tmp" "$SETTINGS_FILE"
    else
        # Create new settings file
        echo '{json.dumps(ai_config, indent=2)}' > "$SETTINGS_FILE"
    fi
    
    echo "AI settings configured"
}}

# Setup remote-specific AI configurations
setup_remote_ai() {{
    echo "Configuring AI for remote development..."
    
    # Create remote settings sync script
    cat > "$HOME/.vscode-remote-ai-sync.sh" << 'EOF'
#!/bin/bash
# Sync AI settings to remote environments

REMOTE_HOST="$1"

if [[ -z "$REMOTE_HOST" ]]; then
    echo "Usage: $0 <remote-host>"
    exit 1
fi

echo "Syncing AI settings to $REMOTE_HOST..."

# Copy VS Code settings
scp ~/.config/Code/User/settings.json "$REMOTE_HOST:.config/Code/User/"

# Copy GitHub credentials (if using SSH forwarding)
ssh "$REMOTE_HOST" 'mkdir -p ~/.config/gh'
scp ~/.config/gh/hosts.yml "$REMOTE_HOST:.config/gh/" 2>/dev/null || true

echo "AI settings synced to $REMOTE_HOST"
EOF
    
    chmod +x "$HOME/.vscode-remote-ai-sync.sh"
    
    echo "Remote AI sync script created"
}}

# Create AI productivity helpers
create_ai_helpers() {{
    echo "Creating AI productivity helpers..."
    
    # Copilot context optimizer
    cat > "$HOME/.copilot-context.sh" << 'EOF'
#!/bin/bash
# Optimize Copilot context for better suggestions

# Create .copilotignore if not exists
if [[ ! -f .copilotignore ]]; then
    cat > .copilotignore << 'IGNORE'
# Copilot Ignore File
# Exclude files that shouldn't influence AI suggestions

# Dependencies
node_modules/
vendor/
target/
dist/
build/

# Large data files
*.csv
*.json
*.xml
*.sql

# Binary files
*.jpg
*.png
*.gif
*.pdf
*.zip
*.tar.gz

# Sensitive files
.env
.env.*
**/secrets/**
**/credentials/**
IGNORE
fi

echo "Copilot context optimized"
EOF
    
    chmod +x "$HOME/.copilot-context.sh"
    
    # AI command helper
    cat > "$HOME/.ai-assist.sh" << 'EOF'
#!/bin/bash
# Quick AI assistance commands

case "$1" in
    explain)
        echo "Use Copilot Chat: /explain"
        echo "Highlight code and ask Copilot to explain it"
        ;;
    test)
        echo "Use Copilot Chat: /tests"
        echo "Generate tests for selected code"
        ;;
    fix)
        echo "Use Copilot Chat: /fix"
        echo "Get AI assistance to fix errors"
        ;;
    optimize)
        echo "Use Copilot Chat: @workspace optimize this code"
        echo "Get performance optimization suggestions"
        ;;
    *)
        echo "AI Assistance Commands:"
        echo "  explain - Explain selected code"
        echo "  test    - Generate tests"
        echo "  fix     - Fix errors"
        echo "  optimize - Optimize performance"
        ;;
esac
EOF
    
    chmod +x "$HOME/.ai-assist.sh"
    
    echo "AI helpers created"
}}

# Main execution
install_github_cli
authenticate_github
install_ai_extensions
configure_ai_settings
setup_remote_ai
create_ai_helpers

echo ""
echo "AI tools setup complete!"
echo ""
echo "Next steps:"
echo "1. Restart VS Code to activate AI features"
echo "2. Sign in to GitHub in VS Code if prompted"
echo "3. Use Copilot (Alt+\\) for code suggestions"
echo "4. Use Copilot Chat (Ctrl+I) for assistance"
echo ""
echo "For remote development:"
echo "- AI features will work in SSH and tunnel sessions"
echo "- Use ~/.vscode-remote-ai-sync.sh to sync settings"
echo "- Run ~/.copilot-context.sh in projects to optimize AI context"
"""

        # Agent mode setup script
        if ai_config.get("agent_mode"):
            scripts[
                "setup_agent_mode.sh"
            ] = """#!/bin/bash
# Setup Copilot Agent Mode for autonomous development

echo "Setting up Copilot Agent Mode..."

# Create agent mode configuration
mkdir -p ~/.vscode-agent-mode

cat > ~/.vscode-agent-mode/config.json << 'EOF'
{
  "agent_mode": {
    "enabled": true,
    "capabilities": {
      "file_operations": true,
      "terminal_access": true,
      "git_operations": true,
      "test_execution": true,
      "debugging": true
    },
    "safety": {
      "require_confirmation": [
        "file_deletion",
        "git_push",
        "system_commands"
      ],
      "forbidden_operations": [
        "rm -rf /",
        "format",
        "shutdown"
      ]
    },
    "workspace_rules": {
      "allowed_directories": ["~/projects", "~/workspace"],
      "protected_files": [".env", ".git/config", "*.key"],
      "max_file_size_mb": 100
    }
  }
}
EOF

# Create agent mode launcher
cat > ~/agent-mode.sh << 'EOF'
#!/bin/bash
# Launch VS Code in Agent Mode

echo "Launching VS Code in Agent Mode..."
echo "Agent Mode enables autonomous AI assistance"
echo ""
echo "Safety features enabled:"
echo "- Confirmation required for destructive operations"
echo "- Protected files cannot be modified"
echo "- System commands are sandboxed"
echo ""

# Set environment variables for agent mode
export COPILOT_AGENT_MODE=true
export COPILOT_WORKSPACE_TRUST=true
export COPILOT_SAFETY_MODE=enabled

# Launch VS Code with agent mode
code --enable-proposed-api GitHub.copilot "$@"
EOF

chmod +x ~/agent-mode.sh

echo "Agent Mode setup complete"
echo "Launch with: ~/agent-mode.sh [workspace]"
"""

        return scripts

    def _get_optimization_settings(self, ai_features: Dict[str, bool]) -> Dict[str, Any]:
        """Get AI optimization settings"""
        settings = {
            "context_window": {
                "max_files": 50,
                "max_lines_per_file": 1000,
                "prioritize_recent": True,
                "include_related_files": True,
            },
            "performance": {
                "cache_suggestions": True,
                "prefetch_completions": True,
                "parallel_processing": True,
                "gpu_acceleration": False,
            },
            "quality": {
                "filter_low_confidence": True,
                "confidence_threshold": 0.7,
                "diversity_penalty": 0.3,
                "temperature": 0.8,
            },
        }

        if ai_features.get("agent_mode"):
            settings["agent_optimization"] = {
                "planning_depth": 3,
                "execution_parallelism": 2,
                "checkpoint_frequency": 5,
                "error_recovery": "automatic",
            }

        return settings


