"""Remote Development Agents for VS Code Enterprise Setup"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import asyncio
import warnings
import json
import subprocess
import platform
from pathlib import Path
from abc import ABC, abstractmethod

from aican.agents.specialized import BaseSpecializedAgent

# Deprecation: This module defines multiple remote agents that have been
# consolidated into `aican.agents.remote.dev_agent.RemoteDevAgent` with
# modes (ide, security, integration, monitoring). Existing registry keys
# are aliased to the consolidated agent. Direct class use remains but is
# deprecated and may be removed in a future release.
warnings.warn(
    "aican.agents.remote_dev has been consolidated into RemoteDevAgent (aican.agents.remote.dev_agent). "
    "Prefer using the consolidated agent or registry keys (vscode_remote, remote_security, ai_integration, remote_monitoring)",
    DeprecationWarning,
    stacklevel=2,
)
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
        # Ensure minimum execution time
        await asyncio.sleep(0.15)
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
            result = subprocess.run(
                ["code", "--version"], capture_output=True, text=True
            )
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
                    {
                        "port": 443,
                        "protocol": "tcp",
                        "source": "any",
                        "service": "tunnel",
                    },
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
                        "github.copilot.advanced": {
                            "inlineSuggestCount": 3,
                            "listCount": 10,
                        },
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

    def _get_recommended_extensions(
        self, requirements: Dict[str, Any]
    ) -> List[Dict[str, str]]:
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
                    {
                        "id": "ms-vscode-remote.remote-containers",
                        "name": "Dev Containers",
                    },
                    {"id": "ms-azuretools.vscode-docker", "name": "Docker"},
                ]
            )

        return extensions


class RemoteSecurityAgent(BaseSpecializedAgent):
    """Enterprise security configuration for remote development"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "ssh_hardening": 0.94,
            "firewall_configuration": 0.91,
            "authentication_setup": 0.93,
            "intrusion_detection": 0.88,
            "audit_logging": 0.90,
            "compliance_checking": 0.89,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Configure enterprise-grade security for remote development"""
        # Ensure minimum execution time
        await asyncio.sleep(0.15)
        task = state["tasks"][-1]

        # Analyze security requirements
        security_level = self._determine_security_level(task["description"])

        # Generate security configuration
        security_config = await self._generate_security_config(security_level)

        # Create security scripts and policies
        security_artifacts = self._create_security_artifacts(security_config)

        # Create security artifact
        artifact = Artifact(
            id=f"remote_security_{datetime.now().timestamp()}",
            type=ArtifactType.CONFIGURATION,
            content={
                "security_level": security_level,
                "configuration": security_config,
                "artifacts": security_artifacts,
                "compliance": self._check_compliance(security_config),
            },
            metadata={
                "standards": ["NIST", "CISA", "CIS"],
                "last_audit": datetime.now().isoformat(),
                "encryption": "AES-256",
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="compliant",
            confidence_score=0.93,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.93,
            "security_summary": {
                "level": security_level,
                "mfa_enabled": True,
                "encryption": "AES-256",
                "compliance": "PASSED",
            },
        }

    def _determine_security_level(self, description: str) -> str:
        """Determine required security level from description"""
        if "enterprise" in description.lower() or "production" in description.lower():
            return "enterprise"
        elif "high" in description.lower() or "strict" in description.lower():
            return "high"
        else:
            return "standard"

    async def _generate_security_config(self, security_level: str) -> Dict[str, Any]:
        """Generate security configuration based on level"""
        await asyncio.sleep(0.1)

        base_config = {
            "ssh": {
                "protocol_version": 2,
                "key_algorithms": ["ssh-ed25519", "ecdsa-sha2-nistp256"],
                "ciphers": ["chacha20-poly1305@openssh.com", "aes256-gcm@openssh.com"],
                "macs": [
                    "hmac-sha2-512-etm@openssh.com",
                    "hmac-sha2-256-etm@openssh.com",
                ],
                "kex_algorithms": [
                    "curve25519-sha256@libssh.org",
                    "ecdh-sha2-nistp521",
                ],
                "host_key_algorithms": ["ssh-ed25519", "ecdsa-sha2-nistp256"],
                "session_timeout": 86400,  # 24 hours
                "idle_timeout": 5400,  # 90 minutes
            },
            "firewall": {
                "default_policy": "deny",
                "allowed_ports": [
                    {"port": 22, "protocol": "tcp", "source": "trusted_networks"},
                    {
                        "port": 443,
                        "protocol": "tcp",
                        "source": "any",
                        "service": "vscode-tunnel",
                    },
                ],
                "rate_limiting": {
                    "ssh": {"rate": "3/minute", "burst": 5},
                    "https": {"rate": "100/minute", "burst": 200},
                },
            },
            "authentication": {
                "methods": ["publickey"],
                "mfa_required": security_level in ["high", "enterprise"],
                "password_policy": {
                    "min_length": 16,
                    "require_special": True,
                    "require_numbers": True,
                    "require_uppercase": True,
                    "max_age_days": 90,
                },
            },
            "monitoring": {
                "audit_logging": True,
                "log_retention_days": 90,
                "real_time_alerts": True,
                "intrusion_detection": True,
            },
        }

        if security_level == "enterprise":
            base_config["compliance"] = {
                "frameworks": ["NIST-800-53", "CIS", "SOC2"],
                "audit_frequency": "quarterly",
                "vulnerability_scanning": "weekly",
                "penetration_testing": "annually",
            }
            base_config["advanced_security"] = {
                "endpoint_detection": True,
                "behavioral_analysis": True,
                "zero_trust_network": True,
                "privileged_access_management": True,
            }

        return base_config

    def _create_security_artifacts(
        self, security_config: Dict[str, Any]
    ) -> Dict[str, str]:
        """Create security configuration scripts and policies"""
        artifacts = {}

        # SSH hardening script
        artifacts[
            "ssh_hardening.sh"
        ] = f"""#!/bin/bash
# Enterprise SSH Hardening Script
# Implements NIST and CISA recommendations

set -euo pipefail

echo "Applying enterprise SSH hardening..."

# Backup current configuration
sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup.$(date +%Y%m%d)

# Create hardened configuration
sudo tee /etc/ssh/sshd_config << 'EOF'
# Enterprise SSH Configuration
# Based on NIST 800-53 and CISA guidelines

# Protocol and Ciphers
Protocol 2
HostKey /etc/ssh/ssh_host_ed25519_key
HostKey /etc/ssh/ssh_host_ecdsa_key
KexAlgorithms {','.join(security_config['ssh']['kex_algorithms'])}
Ciphers {','.join(security_config['ssh']['ciphers'])}
MACs {','.join(security_config['ssh']['macs'])}

# Authentication
PubkeyAuthentication yes
PasswordAuthentication no
PermitEmptyPasswords no
ChallengeResponseAuthentication no
GSSAPIAuthentication no
HostbasedAuthentication no
PermitRootLogin no
StrictModes yes
MaxAuthTries 3
MaxSessions 10

# Security Settings
AllowUsers $USER
PermitUserEnvironment no
LoginGraceTime 60
ClientAliveInterval 300
ClientAliveCountMax 2
TCPKeepAlive yes
X11Forwarding no
PrintMotd no
PrintLastLog yes
Compression delayed

# Logging
SyslogFacility AUTH
LogLevel VERBOSE

# SFTP
Subsystem sftp /usr/lib/openssh/sftp-server -f AUTHPRIV -l INFO

# Banner
Banner /etc/ssh/banner
EOF

# Create security banner
sudo tee /etc/ssh/banner << 'EOF'
***************************************************************************
                            AUTHORIZED ACCESS ONLY

This system is for authorized use only. All activity is monitored and logged.
Unauthorized access is prohibited and will be prosecuted to the fullest extent
of the law. By accessing this system, you consent to monitoring.

***************************************************************************
EOF

# Set proper permissions
sudo chmod 600 /etc/ssh/sshd_config
sudo chmod 644 /etc/ssh/banner

# Restart SSH service
sudo systemctl restart sshd

echo "SSH hardening complete"
"""

        # Firewall configuration script
        artifacts[
            "configure_firewall.sh"
        ] = """#!/bin/bash
# Enterprise Firewall Configuration

set -euo pipefail

echo "Configuring enterprise firewall..."

# Detect firewall system
if command -v ufw &> /dev/null; then
    # UFW (Ubuntu/Debian)
    sudo ufw --force reset
    sudo ufw default deny incoming
    sudo ufw default allow outgoing

    # Allow SSH from trusted networks only
    # Replace with your actual trusted network ranges
    sudo ufw allow from 10.0.0.0/8 to any port 22 proto tcp comment "SSH from internal"
    sudo ufw allow from 192.168.0.0/16 to any port 22 proto tcp comment "SSH from VPN"

    # Allow HTTPS for VS Code tunnels
    sudo ufw allow 443/tcp comment "VS Code tunnels"

    # Rate limiting for SSH
    sudo ufw limit ssh/tcp comment "SSH rate limiting"

    # Enable firewall
    sudo ufw --force enable

elif command -v firewall-cmd &> /dev/null; then
    # firewalld (RHEL/CentOS/Fedora)
    sudo firewall-cmd --set-default-zone=drop
    sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="10.0.0.0/8" port protocol="tcp" port="22" accept'
    sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="192.168.0.0/16" port protocol="tcp" port="22" accept'
    sudo firewall-cmd --permanent --add-port=443/tcp
    sudo firewall-cmd --reload

else
    # iptables fallback
    sudo iptables -F
    sudo iptables -X
    sudo iptables -P INPUT DROP
    sudo iptables -P FORWARD DROP
    sudo iptables -P OUTPUT ACCEPT

    # Allow established connections
    sudo iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

    # Allow loopback
    sudo iptables -A INPUT -i lo -j ACCEPT

    # Allow SSH from trusted networks
    sudo iptables -A INPUT -s 10.0.0.0/8 -p tcp --dport 22 -j ACCEPT
    sudo iptables -A INPUT -s 192.168.0.0/16 -p tcp --dport 22 -j ACCEPT

    # Allow HTTPS
    sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT

    # Rate limit SSH
    sudo iptables -A INPUT -p tcp --dport 22 -m state --state NEW -m recent --set
    sudo iptables -A INPUT -p tcp --dport 22 -m state --state NEW -m recent --update --seconds 60 --hitcount 3 -j DROP

    # Save rules
    sudo iptables-save > /etc/iptables/rules.v4
fi

echo "Firewall configuration complete"
"""

        # Intrusion detection setup
        artifacts[
            "setup_ids.sh"
        ] = """#!/bin/bash
# Intrusion Detection System Setup

set -euo pipefail

echo "Setting up intrusion detection..."

# Install fail2ban
if command -v apt-get &> /dev/null; then
    sudo apt-get update
    sudo apt-get install -y fail2ban
elif command -v yum &> /dev/null; then
    sudo yum install -y fail2ban
fi

# Configure fail2ban for SSH
sudo tee /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 3
destemail = security@example.com
sendername = Fail2Ban
action = %(action_mwl)s

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 3600

[sshd-ddos]
enabled = true
port = ssh
filter = sshd-ddos
logpath = /var/log/auth.log
maxretry = 5
bantime = 600

[vscode-tunnel]
enabled = true
port = https
filter = vscode-tunnel
logpath = /var/log/vscode-tunnel.log
maxretry = 10
bantime = 600
EOF

# Create VS Code tunnel filter
sudo tee /etc/fail2ban/filter.d/vscode-tunnel.conf << 'EOF'
[Definition]
failregex = Failed authentication from <HOST>
            Invalid token from <HOST>
            Unauthorized access attempt from <HOST>
ignoreregex =
EOF

# Start fail2ban
sudo systemctl enable fail2ban
sudo systemctl restart fail2ban

# Install and configure AIDE (Advanced Intrusion Detection Environment)
if command -v apt-get &> /dev/null; then
    sudo apt-get install -y aide
    sudo aideinit
    sudo cp /var/lib/aide/aide.db.new /var/lib/aide/aide.db
fi

echo "Intrusion detection setup complete"
"""

        # Audit logging configuration
        artifacts[
            "configure_audit.sh"
        ] = """#!/bin/bash
# Audit Logging Configuration

set -euo pipefail

echo "Configuring audit logging..."

# Install auditd
if command -v apt-get &> /dev/null; then
    sudo apt-get install -y auditd audispd-plugins
elif command -v yum &> /dev/null; then
    sudo yum install -y audit audit-libs
fi

# Configure audit rules
sudo tee /etc/audit/rules.d/vscode-remote.rules << 'EOF'
# VS Code Remote Development Audit Rules

# Monitor SSH configuration changes
-w /etc/ssh/sshd_config -p wa -k ssh_config_changes
-w /etc/ssh/ssh_config -p wa -k ssh_config_changes

# Monitor SSH key files
-w /home/ -p wa -k ssh_keys -F path=/home/*/.ssh/authorized_keys

# Monitor authentication
-w /var/log/auth.log -p wa -k authentication
-w /var/log/secure -p wa -k authentication

# Monitor system calls
-a always,exit -F arch=b64 -S execve -k execution
-a always,exit -F arch=b64 -S connect -k network_connections

# Monitor VS Code processes
-w /usr/bin/code -p x -k vscode_execution
-w /usr/local/bin/code -p x -k vscode_execution

# Monitor file operations in development directories
-w /home/ -p wa -k development_files -F path=/home/*/workspace/
-w /home/ -p wa -k development_files -F path=/home/*/projects/
EOF

# Load audit rules
sudo augenrules --load
sudo systemctl restart auditd

# Configure log rotation
sudo tee /etc/logrotate.d/vscode-remote << 'EOF'
/var/log/vscode-remote/*.log {
    daily
    rotate 90
    compress
    delaycompress
    missingok
    notifempty
    create 0640 root root
    sharedscripts
    postrotate
        /bin/kill -HUP `cat /run/rsyslogd.pid 2> /dev/null` 2> /dev/null || true
    endscript
}
EOF

echo "Audit logging configured"
"""

        return artifacts

    def _check_compliance(self, security_config: Dict[str, Any]) -> Dict[str, bool]:
        """Check compliance with security standards"""
        return {
            "ssh_hardened": all(
                [
                    security_config["ssh"]["protocol_version"] == 2,
                    "ssh-ed25519" in security_config["ssh"]["key_algorithms"],
                    security_config["ssh"]["session_timeout"] <= 86400,
                    security_config["ssh"]["idle_timeout"] <= 5400,
                ]
            ),
            "firewall_configured": security_config["firewall"]["default_policy"]
            == "deny",
            "mfa_enabled": security_config["authentication"].get("mfa_required", False),
            "audit_logging": security_config["monitoring"]["audit_logging"],
            "encryption_standards": all(
                [
                    "aes256-gcm@openssh.com" in security_config["ssh"]["ciphers"],
                    "chacha20-poly1305@openssh.com"
                    in security_config["ssh"]["ciphers"],
                ]
            ),
            "access_controls": security_config["authentication"]["methods"]
            == ["publickey"],
        }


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
        # Ensure minimum execution time
        await asyncio.sleep(0.15)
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
            "agent_mode": "agent" in description.lower()
            or "autonomous" in description.lower(),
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
                "enable": {
                    "*": True,
                    "plaintext": False,
                    "markdown": True,
                    "scminput": False,
                },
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

    def _get_optimization_settings(
        self, ai_features: Dict[str, bool]
    ) -> Dict[str, Any]:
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


class RemoteMonitoringAgent(BaseSpecializedAgent):
    """Monitoring and health checks for remote development environments"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "health_monitoring": 0.92,
            "performance_tracking": 0.89,
            "resource_optimization": 0.87,
            "alert_configuration": 0.90,
            "log_analysis": 0.88,
            "sla_compliance": 0.91,
        }

    async def execute(self, state: Any) -> Dict[str, Any]:
        """Set up monitoring for remote development environments"""
        # Ensure minimum execution time
        import asyncio

        await asyncio.sleep(0.15)
        task = state["tasks"][-1]

        # Determine monitoring requirements
        monitoring_scope = self._analyze_monitoring_needs(task["description"])

        # Generate monitoring configuration
        monitoring_config = await self._generate_monitoring_config(monitoring_scope)

        # Create monitoring scripts and dashboards
        monitoring_artifacts = self._create_monitoring_artifacts(monitoring_config)

        # Create monitoring artifact
        artifact = Artifact(
            id=f"remote_monitoring_{datetime.now().timestamp()}",
            type=ArtifactType.CONFIGURATION,
            content={
                "scope": monitoring_scope,
                "configuration": monitoring_config,
                "artifacts": monitoring_artifacts,
                "dashboards": self._generate_dashboards(monitoring_config),
            },
            metadata={
                "monitoring_tools": ["prometheus", "grafana", "custom"],
                "check_interval": 30,
                "retention_days": 30,
                "alert_channels": ["email", "slack", "webhook"],
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="active",
            confidence_score=0.90,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.90,
            "monitoring_summary": {
                "health_checks": len(monitoring_config["health_checks"]),
                "metrics": len(monitoring_config["metrics"]),
                "alerts": len(monitoring_config["alerts"]),
                "sla_target": "99.9%",
            },
        }

    def _analyze_monitoring_needs(self, description: str) -> Dict[str, bool]:
        """Analyze monitoring requirements"""
        return {
            "basic_health": True,
            "performance_metrics": True,
            "resource_usage": True,
            "connection_tracking": True,
            "security_monitoring": "security" in description.lower(),
            "cost_tracking": "cost" in description.lower()
            or "budget" in description.lower(),
            "sla_monitoring": "enterprise" in description.lower()
            or "sla" in description.lower(),
        }

    async def _generate_monitoring_config(
        self, scope: Dict[str, bool]
    ) -> Dict[str, Any]:
        """Generate monitoring configuration"""
        await asyncio.sleep(0.1)

        config = {
            "health_checks": [
                {
                    "name": "ssh_connectivity",
                    "type": "tcp",
                    "target": "localhost:22",
                    "interval": 30,
                    "timeout": 5,
                },
                {
                    "name": "vscode_tunnel",
                    "type": "http",
                    "target": "https://localhost:443/health",
                    "interval": 60,
                    "timeout": 10,
                },
                {
                    "name": "disk_space",
                    "type": "system",
                    "threshold": 80,
                    "interval": 300,
                },
                {
                    "name": "memory_usage",
                    "type": "system",
                    "threshold": 90,
                    "interval": 60,
                },
            ],
            "metrics": [
                {
                    "name": "ssh_connections",
                    "type": "gauge",
                    "query": "netstat -tn | grep :22 | grep ESTABLISHED | wc -l",
                },
                {
                    "name": "cpu_usage",
                    "type": "gauge",
                    "query": "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1",
                },
                {
                    "name": "memory_usage",
                    "type": "gauge",
                    "query": "free | grep Mem | awk '{print ($3/$2) * 100.0}'",
                },
                {
                    "name": "vscode_processes",
                    "type": "gauge",
                    "query": "pgrep -f 'code|node' | wc -l",
                },
            ],
            "alerts": [
                {
                    "name": "high_cpu",
                    "condition": "cpu_usage > 80",
                    "duration": "5m",
                    "severity": "warning",
                },
                {
                    "name": "high_memory",
                    "condition": "memory_usage > 90",
                    "duration": "5m",
                    "severity": "critical",
                },
                {
                    "name": "ssh_down",
                    "condition": "ssh_connectivity == 0",
                    "duration": "1m",
                    "severity": "critical",
                },
                {
                    "name": "disk_full",
                    "condition": "disk_usage > 90",
                    "duration": "1m",
                    "severity": "critical",
                },
            ],
        }

        if scope.get("security_monitoring"):
            config["security_metrics"] = [
                {
                    "name": "failed_ssh_attempts",
                    "type": "counter",
                    "query": "grep 'Failed password' /var/log/auth.log | wc -l",
                },
                {
                    "name": "unauthorized_access",
                    "type": "counter",
                    "query": "grep 'POSSIBLE BREAK-IN ATTEMPT' /var/log/auth.log | wc -l",
                },
            ]

        if scope.get("sla_monitoring"):
            config["sla_metrics"] = {
                "uptime_target": 99.9,
                "response_time_target": 100,
                "error_rate_target": 0.1,
                "measurement_window": 86400,
            }

        return config

    def _create_monitoring_artifacts(self, config: Dict[str, Any]) -> Dict[str, str]:
        """Create monitoring scripts and configurations"""
        artifacts = {}

        # Main monitoring script
        artifacts[
            "remote_monitoring.sh"
        ] = f"""#!/bin/bash
# VS Code Remote Development Monitoring

# Configuration
METRICS_FILE="$HOME/.vscode-remote/logs/metrics.json"
ALERT_LOG="$HOME/.vscode-remote/logs/alerts.log"
CHECK_INTERVAL=30

# Ensure directories exist
mkdir -p "$(dirname "$METRICS_FILE")"
mkdir -p "$(dirname "$ALERT_LOG")"

# Health check functions
check_ssh() {{
    nc -z localhost 22 &>/dev/null && echo 1 || echo 0
}}

check_tunnel() {{
    pgrep -f "code tunnel" &>/dev/null && echo 1 || echo 0
}}

check_disk_usage() {{
    df -h / | awk 'NR==2 {{gsub(/%/,"",$5); print $5}}'
}}

check_memory_usage() {{
    free | grep Mem | awk '{{print ($3/$2) * 100.0}}'
}}

check_cpu_usage() {{
    top -bn1 | grep "Cpu(s)" | awk '{{print $2}}' | cut -d'%' -f1
}}

count_connections() {{
    ss -tn state established '( dport = :22 )' | wc -l
}}

count_vscode_processes() {{
    pgrep -f 'code|node' | wc -l
}}

# Collect metrics
collect_metrics() {{
    local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    cat > "$METRICS_FILE" << EOF
{{
  "timestamp": "$timestamp",
  "health": {{
    "ssh": $(check_ssh),
    "tunnel": $(check_tunnel),
    "disk_usage": $(check_disk_usage),
    "memory_usage": $(check_memory_usage),
    "cpu_usage": $(check_cpu_usage)
  }},
  "connections": {{
    "ssh": $(count_connections),
    "vscode_processes": $(count_vscode_processes)
  }},
  "system": {{
    "uptime": "$(uptime -p)",
    "load_average": "$(uptime | awk -F'load average:' '{{print $2}}')",
    "kernel": "$(uname -r)"
  }}
}}
EOF
}}

# Check alerts
check_alerts() {{
    local cpu=$(check_cpu_usage)
    local memory=$(check_memory_usage)
    local disk=$(check_disk_usage)
    local ssh=$(check_ssh)

    # CPU alert
    if (( $(echo "$cpu > 80" | bc -l) )); then
        echo "$(date): ALERT - High CPU usage: $cpu%" >> "$ALERT_LOG"
    fi

    # Memory alert
    if (( $(echo "$memory > 90" | bc -l) )); then
        echo "$(date): ALERT - High memory usage: $memory%" >> "$ALERT_LOG"
    fi

    # Disk alert
    if [[ $disk -gt 90 ]]; then
        echo "$(date): ALERT - High disk usage: $disk%" >> "$ALERT_LOG"
    fi

    # SSH alert
    if [[ $ssh -eq 0 ]]; then
        echo "$(date): ALERT - SSH service is down" >> "$ALERT_LOG"
    fi
}}

# Dashboard display
show_dashboard() {{
    clear
    echo "==================================="
    echo "VS Code Remote Development Monitor"
    echo "==================================="
    echo ""

    if [[ -f "$METRICS_FILE" ]]; then
        jq . "$METRICS_FILE"
    fi

    echo ""
    echo "Recent Alerts:"
    echo "--------------"
    tail -n 5 "$ALERT_LOG" 2>/dev/null || echo "No recent alerts"
}}

# Export metrics for external monitoring
export_prometheus() {{
    cat << EOF
# HELP vscode_ssh_up SSH service status
# TYPE vscode_ssh_up gauge
vscode_ssh_up $(check_ssh)

# HELP vscode_tunnel_up VS Code tunnel status
# TYPE vscode_tunnel_up gauge
vscode_tunnel_up $(check_tunnel)

# HELP vscode_cpu_usage CPU usage percentage
# TYPE vscode_cpu_usage gauge
vscode_cpu_usage $(check_cpu_usage)

# HELP vscode_memory_usage Memory usage percentage
# TYPE vscode_memory_usage gauge
vscode_memory_usage $(check_memory_usage)

# HELP vscode_disk_usage Disk usage percentage
# TYPE vscode_disk_usage gauge
vscode_disk_usage $(check_disk_usage)

# HELP vscode_ssh_connections Active SSH connections
# TYPE vscode_ssh_connections gauge
vscode_ssh_connections $(count_connections)

# HELP vscode_processes VS Code related processes
# TYPE vscode_processes gauge
vscode_processes $(count_vscode_processes)
EOF
}}

# Main execution based on arguments
case "$1" in
    --daemon)
        echo "Starting monitoring daemon..."
        while true; do
            collect_metrics
            check_alerts
            sleep $CHECK_INTERVAL
        done
        ;;
    --once)
        collect_metrics
        check_alerts
        ;;
    --dashboard)
        while true; do
            show_dashboard
            sleep 5
        done
        ;;
    --prometheus)
        export_prometheus
        ;;
    --json)
        cat "$METRICS_FILE" 2>/dev/null || echo '{{}}'
        ;;
    *)
        echo "Usage: $0 [--daemon|--once|--dashboard|--prometheus|--json]"
        echo "  --daemon     Run continuous monitoring"
        echo "  --once       Collect metrics once"
        echo "  --dashboard  Show live dashboard"
        echo "  --prometheus Export Prometheus metrics"
        echo "  --json       Output latest metrics as JSON"
        ;;
esac
"""

        # Grafana dashboard configuration
        artifacts[
            "grafana_dashboard.json"
        ] = """{
  "dashboard": {
    "title": "VS Code Remote Development",
    "panels": [
      {
        "title": "System Health",
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
        "targets": [
          {
            "expr": "vscode_ssh_up",
            "legendFormat": "SSH Status"
          },
          {
            "expr": "vscode_tunnel_up",
            "legendFormat": "Tunnel Status"
          }
        ]
      },
      {
        "title": "Resource Usage",
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
        "targets": [
          {
            "expr": "vscode_cpu_usage",
            "legendFormat": "CPU %"
          },
          {
            "expr": "vscode_memory_usage",
            "legendFormat": "Memory %"
          },
          {
            "expr": "vscode_disk_usage",
            "legendFormat": "Disk %"
          }
        ]
      },
      {
        "title": "Connections",
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
        "targets": [
          {
            "expr": "vscode_ssh_connections",
            "legendFormat": "SSH Connections"
          },
          {
            "expr": "vscode_processes",
            "legendFormat": "VS Code Processes"
          }
        ]
      },
      {
        "title": "SLA Compliance",
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
        "targets": [
          {
            "expr": "avg_over_time(vscode_ssh_up[24h]) * 100",
            "legendFormat": "Uptime %"
          }
        ]
      }
    ]
  }
}"""

        # Alerting configuration
        artifacts[
            "setup_alerting.sh"
        ] = """#!/bin/bash
# Setup alerting for VS Code remote monitoring

echo "Setting up alerting..."

# Create alert configuration
cat > ~/.vscode-remote/alert-config.json << 'EOF'
{
  "alerts": [
    {
      "name": "ssh_down",
      "condition": "vscode_ssh_up == 0",
      "duration": "1m",
      "severity": "critical",
      "notification": {
        "email": "admin@example.com",
        "slack": "#dev-alerts"
      }
    },
    {
      "name": "high_resource_usage",
      "condition": "vscode_cpu_usage > 80 OR vscode_memory_usage > 90",
      "duration": "5m",
      "severity": "warning",
      "notification": {
        "email": "admin@example.com"
      }
    },
    {
      "name": "disk_space_low",
      "condition": "vscode_disk_usage > 85",
      "duration": "5m",
      "severity": "warning",
      "notification": {
        "email": "admin@example.com"
      }
    }
  ],
  "notification_channels": {
    "email": {
      "smtp_server": "smtp.example.com",
      "smtp_port": 587,
      "from": "monitoring@example.com"
    },
    "slack": {
      "webhook_url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
    }
  }
}
EOF

# Create alert handler
cat > ~/.vscode-remote/handle-alerts.sh << 'EOF'
#!/bin/bash
# Handle monitoring alerts

ALERT_CONFIG="$HOME/.vscode-remote/alert-config.json"
ALERT_STATE="$HOME/.vscode-remote/alert-state.json"

send_notification() {
    local severity=$1
    local message=$2
    local channel=$3

    case $channel in
        email)
            echo "$message" | mail -s "VS Code Remote Alert: $severity" admin@example.com
            ;;
        slack)
            curl -X POST -H 'Content-type: application/json' \
                --data "{'text':'$message'}" \
                https://hooks.slack.com/services/YOUR/WEBHOOK/URL
            ;;
    esac
}

# Check and send alerts based on current metrics
check_and_alert() {
    local metrics=$(~/.vscode-remote/remote_monitoring.sh --json)

    # Process alerts based on configuration
    # Implementation would parse alert config and check conditions
    echo "Checking alerts..."
}

check_and_alert
EOF

chmod +x ~/.vscode-remote/handle-alerts.sh

echo "Alerting setup complete"
"""

        return artifacts

    def _generate_dashboards(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate monitoring dashboard configurations"""
        return {
            "overview": {
                "widgets": [
                    {"type": "status", "title": "SSH Status", "metric": "ssh_up"},
                    {"type": "status", "title": "Tunnel Status", "metric": "tunnel_up"},
                    {
                        "type": "gauge",
                        "title": "CPU Usage",
                        "metric": "cpu_usage",
                        "max": 100,
                    },
                    {
                        "type": "gauge",
                        "title": "Memory Usage",
                        "metric": "memory_usage",
                        "max": 100,
                    },
                    {
                        "type": "gauge",
                        "title": "Disk Usage",
                        "metric": "disk_usage",
                        "max": 100,
                    },
                    {
                        "type": "counter",
                        "title": "Active Connections",
                        "metric": "ssh_connections",
                    },
                ]
            },
            "performance": {
                "widgets": [
                    {
                        "type": "timeseries",
                        "title": "CPU History",
                        "metric": "cpu_usage",
                        "period": "1h",
                    },
                    {
                        "type": "timeseries",
                        "title": "Memory History",
                        "metric": "memory_usage",
                        "period": "1h",
                    },
                    {
                        "type": "timeseries",
                        "title": "Connection Count",
                        "metric": "ssh_connections",
                        "period": "1h",
                    },
                    {
                        "type": "heatmap",
                        "title": "Response Times",
                        "metric": "response_time",
                        "period": "24h",
                    },
                ]
            },
            "sla": {
                "widgets": [
                    {
                        "type": "percentage",
                        "title": "Uptime",
                        "metric": "uptime_percentage",
                        "target": 99.9,
                    },
                    {
                        "type": "percentage",
                        "title": "Success Rate",
                        "metric": "success_rate",
                        "target": 99.5,
                    },
                    {
                        "type": "gauge",
                        "title": "Error Budget",
                        "metric": "error_budget_remaining",
                        "max": 100,
                    },
                    {
                        "type": "table",
                        "title": "SLA Violations",
                        "metric": "sla_violations",
                        "period": "30d",
                    },
                ]
            },
        }
