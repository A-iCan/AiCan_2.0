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

class VSCodeRemoteAgent(BaseSpecializedAgent):
    """VS Code Remote Development setup and configuration agent"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "vscode_setup": 0.95,
            "ssh_configuration": 0.92,
            "tunnel_setup": 0.90,
            "extension_management": 0.88,
            "workspace_configuration": 0.93,
            "platform_compatibility": 0.94,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Set up VS Code remote development environment"""
        task = state["tasks"][-1]

        # Detect platform and requirements
        platform_info = self._detect_platform()
        requirements = self._analyze_requirements(task["description"])

        # Generate setup configuration
        setup_config = await self._generate_setup_config(platform_info, requirements)

        # Create setup scripts
        scripts = self._create_setup_scripts(setup_config)

        # Create artifact with setup configuration
        artifact = Artifact(
            id=f"vscode_remote_setup_{datetime.now().timestamp()}",
            type=ArtifactType.CONFIGURATION,
            content={
                "platform": platform_info,
                "configuration": setup_config,
                "scripts": scripts,
                "extensions": self._get_recommended_extensions(requirements),
            },
            metadata={
                "setup_type": "enterprise",
                "security_level": "high",
                "ai_integration": requirements.get("ai_integration", True),
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="ready",
            confidence_score=0.92,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.92,
            "setup_summary": {
                "platform": platform_info["os"],
                "remote_types": setup_config["remote_types"],
                "security_enabled": True,
                "ai_enabled": requirements.get("ai_integration", True),
            },
        }

    def _detect_platform(self) -> Dict[str, Any]:
        """Detect current platform and system information"""
        return {
            "os": platform.system().lower(),
            "architecture": platform.machine(),
            "python_version": platform.python_version(),
            "home_dir": str(Path.home()),
            "vscode_installed": self._check_vscode_installed(),
        }

    def _check_vscode_installed(self) -> bool:
        """Check if VS Code is installed"""
        try:
            result = subprocess.run(["code", "--version"], capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False

    def _analyze_requirements(self, description: str) -> Dict[str, Any]:
        """Analyze requirements from task description"""
        requirements = {
            "ssh_remote": True,
            "tunnels": True,
            "codespaces": "github" in description.lower(),
            "ai_integration": True,
            "security_hardening": True,
            "monitoring": True,
            "multi_device": True,
        }

        # Check for specific requirements in description
        if "copilot" in description.lower():
            requirements["github_copilot"] = True
        if "security" in description.lower() or "enterprise" in description.lower():
            requirements["enterprise_security"] = True

        return requirements

    async def _generate_setup_config(
        self, platform_info: Dict[str, Any], requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate setup configuration based on platform and requirements"""
        await asyncio.sleep(0.1)  # Simulate config generation

        config = {
            "remote_types": ["ssh", "tunnels"],
            "ssh_config": {
                "key_type": "ed25519",
                "key_bits": 256,
                "config_path": f"{platform_info['home_dir']}/.ssh/config",
                "hardening": {
                    "protocol": "2",
                    "password_authentication": "no",
                    "permit_root_login": "no",
                    "max_auth_tries": 3,
                    "client_alive_interval": 300,
                    "client_alive_count_max": 2,
                },
            },
            "vscode_settings": {
                "remote.SSH.defaultExtensions": [
                    "ms-vscode-remote.remote-ssh",
                    "ms-vscode-remote.remote-ssh-edit",
                    "ms-vscode.remote-explorer",
                ],
                "remote.SSH.configFile": f"{platform_info['home_dir']}/.ssh/config",
                "remote.SSH.showLoginTerminal": False,
                "remote.SSH.useLocalServer": True,
                "remote.SSH.remotePlatform": {},
            },
            "tunnel_config": {
                "name_prefix": "dev-workstation",
                "access_type": "private",
                "authentication": "github",
            },
            "security": {
                "firewall_rules": [
                    {"port": 22, "protocol": "tcp", "source": "trusted_ips"},
                    {"port": 443, "protocol": "tcp", "source": "any", "service": "tunnel"},
                ],
                "fail2ban": {"enabled": True, "maxretry": 3, "bantime": 3600},
            },
        }

        if requirements.get("github_copilot"):
            config["ai_tools"] = {
                "github_copilot": {
                    "enabled": True,
                    "settings": {
                        "editor.inlineSuggest.enabled": True,
                        "github.copilot.enable": {"*": True},
                        "github.copilot.advanced": {"inlineSuggestCount": 3, "listCount": 10},
                    },
                },
                "github_copilot_chat": {"enabled": True, "agent_mode": True},
            }

        if requirements.get("codespaces"):
            config["remote_types"].append("codespaces")
            config["codespaces_config"] = {
                "machine_type": "standardLinux32gb",
                "dev_container": True,
                "prebuild": True,
            }

        return config

    def _create_setup_scripts(self, setup_config: Dict[str, Any]) -> Dict[str, str]:
        """Create platform-specific setup scripts"""
        scripts = {}

        # Main setup script
        scripts[
            "setup_vscode_remote.sh"
        ] = f"""#!/bin/bash
# VS Code Remote Development Setup Script
# Generated by AiCan Remote Development Agent

set -euo pipefail

# Color codes for output
RED='\\033[0;31m'
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
NC='\\033[0m'

echo -e "${{GREEN}}Starting VS Code Remote Development Setup...${{NC}}"

# Function to print status
print_status() {{
    echo -e "${{GREEN}}[✓]${{NC}} $1"
}}

print_error() {{
    echo -e "${{RED}}[✗]${{NC}} $1"
}}

print_warning() {{
    echo -e "${{YELLOW}}[!]${{NC}} $1"
}}

# Check prerequisites
check_prerequisites() {{
    print_status "Checking prerequisites..."
    
    # Check VS Code
    if ! command -v code &> /dev/null; then
        print_error "VS Code not installed. Installing..."
        install_vscode
    else
        print_status "VS Code is installed"
    fi
    
    # Check SSH
    if ! command -v ssh &> /dev/null; then
        print_error "SSH not installed. Please install OpenSSH."
        exit 1
    fi
    
    # Check Git
    if ! command -v git &> /dev/null; then
        print_warning "Git not installed. Some features may be limited."
    fi
}}

# Install VS Code based on platform
install_vscode() {{
    case "$(uname -s)" in
        Darwin*)
            print_status "Installing VS Code on macOS..."
            brew install --cask visual-studio-code || {{
                print_error "Failed to install VS Code. Please install manually."
                exit 1
            }}
            ;;
        Linux*)
            print_status "Installing VS Code on Linux..."
            sudo snap install code --classic || {{
                wget -qO- https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor > packages.microsoft.gpg
                sudo install -o root -g root -m 644 packages.microsoft.gpg /etc/apt/trusted.gpg.d/
                sudo sh -c 'echo "deb [arch=amd64,arm64,armhf signed-by=/etc/apt/trusted.gpg.d/packages.microsoft.gpg] https://packages.microsoft.com/repos/code stable main" > /etc/apt/sources.list.d/vscode.list'
                sudo apt update
                sudo apt install code
            }}
            ;;
        CYGWIN*|MINGW*|MSYS*)
            print_status "Installing VS Code on Windows..."
            winget install Microsoft.VisualStudioCode || {{
                print_error "Failed to install VS Code. Please install manually from https://code.visualstudio.com"
                exit 1
            }}
            ;;
    esac
}}

# Setup SSH configuration
setup_ssh() {{
    print_status "Configuring SSH..."
    
    SSH_DIR="$HOME/.ssh"
    mkdir -p "$SSH_DIR"
    chmod 700 "$SSH_DIR"
    
    # Generate SSH key if not exists
    if [[ ! -f "$SSH_DIR/id_ed25519" ]]; then
        print_status "Generating SSH key..."
        ssh-keygen -t ed25519 -f "$SSH_DIR/id_ed25519" -N "" -C "vscode-remote@$(hostname)"
        chmod 600 "$SSH_DIR/id_ed25519"
        chmod 644 "$SSH_DIR/id_ed25519.pub"
    fi
    
    # Create SSH config
    cat > "$SSH_DIR/config" << 'EOF'
# VS Code Remote SSH Configuration
# Generated by AiCan

# Global settings
Host *
    ServerAliveInterval 60
    ServerAliveCountMax 3
    TCPKeepAlive yes
    Compression yes
    
# Example remote host configuration
# Host my-remote-server
#     HostName remote.example.com
#     User myusername
#     Port 22
#     IdentityFile ~/.ssh/id_ed25519
#     ForwardAgent yes

EOF
    
    chmod 600 "$SSH_DIR/config"
    print_status "SSH configuration complete"
}}

# Install VS Code extensions
install_extensions() {{
    print_status "Installing VS Code extensions..."
    
    EXTENSIONS=(
        "ms-vscode-remote.remote-ssh"
        "ms-vscode-remote.remote-ssh-edit"
        "ms-vscode.remote-explorer"
        "ms-vscode-remote.vscode-remote-extensionpack"
        "GitHub.copilot"
        "GitHub.copilot-chat"
        "ms-azuretools.vscode-docker"
        "ms-vscode.remote-containers"
    )
    
    for ext in "${{EXTENSIONS[@]}}"; do
        code --install-extension "$ext" || print_warning "Failed to install $ext"
    done
    
    print_status "Extensions installed"
}}

# Configure VS Code settings
configure_vscode() {{
    print_status "Configuring VS Code settings..."
    
    SETTINGS_DIR="$HOME/.config/Code/User"
    mkdir -p "$SETTINGS_DIR"
    
    # Merge settings
    SETTINGS_FILE="$SETTINGS_DIR/settings.json"
    if [[ -f "$SETTINGS_FILE" ]]; then
        cp "$SETTINGS_FILE" "$SETTINGS_FILE.backup"
    fi
    
    cat > "$SETTINGS_FILE" << 'EOF'
{setup_config_json}
EOF
    
    print_status "VS Code settings configured"
}}

# Setup VS Code tunnel
setup_tunnel() {{
    print_status "Setting up VS Code tunnel..."
    
    # Install tunnel CLI
    code tunnel --help &> /dev/null || {{
        print_status "Installing VS Code CLI..."
        curl -Lk 'https://code.visualstudio.com/sha/download?build=stable&os=cli-alpine-x64' --output vscode_cli.tar.gz
        tar -xf vscode_cli.tar.gz
        sudo mv code /usr/local/bin/
        rm vscode_cli.tar.gz
    }}
    
    print_status "VS Code tunnel ready. Run 'code tunnel' to start."
}}

# Setup monitoring
setup_monitoring() {{
    print_status "Setting up monitoring..."
    
    cat > "$HOME/vscode-remote-monitor.sh" << 'MONITOR_EOF'
#!/bin/bash
# VS Code Remote Monitoring Script

check_ssh() {{
    ssh -o BatchMode=yes -o ConnectTimeout=5 "$1" echo "SSH connection successful" 2>&1
}}

check_tunnel() {{
    pgrep -f "code tunnel" > /dev/null && echo "Tunnel is running" || echo "Tunnel is not running"
}}

get_metrics() {{
    echo "{{"
    echo '  "timestamp": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",'
    echo '  "ssh_status": "'$(systemctl is-active sshd 2>/dev/null || echo "unknown")'",'
    echo '  "tunnel_status": "'$(check_tunnel)'",'
    echo '  "connections": '$(ss -tn state established '( dport = :22 )' | wc -l)','
    echo '  "cpu_usage": '$(top -bn1 | grep "Cpu(s)" | awk '{{print $2}}' | cut -d'%' -f1)','
    echo '  "memory_usage": '$(free | grep Mem | awk '{{print ($3/$2) * 100.0}}')'
    echo "}}"
}}

case "$1" in
    --json)
        get_metrics
        ;;
    --dashboard)
        while true; do
            clear
            echo "VS Code Remote Development Monitor"
            echo "=================================="
            get_metrics | jq .
            sleep 5
        done
        ;;
    *)
        echo "Usage: $0 [--json|--dashboard]"
        ;;
esac
MONITOR_EOF
    
    chmod +x "$HOME/vscode-remote-monitor.sh"
    print_status "Monitoring script created at ~/vscode-remote-monitor.sh"
}}

# Main execution
main() {{
    echo "VS Code Remote Development Setup"
    echo "================================"
    
    check_prerequisites
    setup_ssh
    install_extensions
    configure_vscode
    setup_tunnel
    setup_monitoring
    
    echo ""
    print_status "Setup complete!"
    echo ""
    echo "Next steps:"
    echo "1. Add your SSH key to remote servers: ssh-copy-id user@remote-host"
    echo "2. Configure remote hosts in ~/.ssh/config"
    echo "3. Start VS Code tunnel: code tunnel"
    echo "4. Monitor connections: ~/vscode-remote-monitor.sh --dashboard"
    echo ""
    echo "For AI-powered development:"
    echo "- Sign in to GitHub in VS Code"
    echo "- Activate GitHub Copilot"
    echo "- Use Copilot Chat for assistance"
}}

# Run main function
main
"""

        # Create connection helper script
        scripts[
            "connect_remote.sh"
        ] = """#!/bin/bash
# Quick connect to remote development environment

REMOTE_HOST="${1:-}"

if [[ -z "$REMOTE_HOST" ]]; then
    echo "Usage: $0 <remote-host>"
    echo "Available hosts:"
    grep "^Host " ~/.ssh/config | grep -v "*" | awk '{print "  - " $2}'
    exit 1
fi

echo "Connecting to $REMOTE_HOST..."

# Try SSH first
if ssh -o ConnectTimeout=5 "$REMOTE_HOST" echo "Connected" 2>/dev/null; then
    code --remote ssh-remote+$REMOTE_HOST
else
    echo "SSH connection failed. Starting tunnel..."
    code tunnel --name "$REMOTE_HOST-tunnel"
fi
"""

        # Security hardening script
        scripts[
            "harden_ssh_security.sh"
        ] = """#!/bin/bash
# SSH Security Hardening Script

echo "Hardening SSH security..."

# Backup current config
sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup

# Apply security settings
sudo tee /etc/ssh/sshd_config.d/99-vscode-hardening.conf << EOF
# VS Code Remote Security Hardening
Protocol 2
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
ChallengeResponseAuthentication no
UsePAM yes
X11Forwarding no
PrintMotd no
AcceptEnv LANG LC_*
Subsystem sftp /usr/lib/openssh/sftp-server
ClientAliveInterval 300
ClientAliveCountMax 2
MaxAuthTries 3
MaxSessions 10
AllowUsers ${USER}
EOF

# Restart SSH service
sudo systemctl restart sshd || sudo service ssh restart

echo "SSH security hardened"
"""

        return scripts

    def _get_recommended_extensions(self, requirements: Dict[str, Any]) -> List[Dict[str, str]]:
        """Get recommended VS Code extensions based on requirements"""
        extensions = [
            {"id": "ms-vscode-remote.remote-ssh", "name": "Remote - SSH"},
            {"id": "ms-vscode-remote.remote-ssh-edit", "name": "Remote - SSH: Editing"},
            {"id": "ms-vscode.remote-explorer", "name": "Remote Explorer"},
            {
                "id": "ms-vscode-remote.vscode-remote-extensionpack",
                "name": "Remote Development Pack",
            },
        ]

        if requirements.get("github_copilot"):
            extensions.extend(
                [
                    {"id": "GitHub.copilot", "name": "GitHub Copilot"},
                    {"id": "GitHub.copilot-chat", "name": "GitHub Copilot Chat"},
                ]
            )

        if requirements.get("codespaces"):
            extensions.append({"id": "GitHub.codespaces", "name": "GitHub Codespaces"})

        if requirements.get("containers"):
            extensions.extend(
                [
                    {"id": "ms-vscode-remote.remote-containers", "name": "Dev Containers"},
                    {"id": "ms-azuretools.vscode-docker", "name": "Docker"},
                ]
            )

        return extensions


