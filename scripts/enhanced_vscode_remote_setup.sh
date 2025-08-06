#!/bin/bash
# Enhanced VS Code Remote Setup with AI Integration
# Focus on productivity and AI-powered development

set -euo pipefail

# Configuration
SETUP_MODE="${1:-full}" # full, quick, ai-only, security-only
USER_HOME="${HOME}"
CONFIG_DIR="${USER_HOME}/.vscode-remote-ai"
LOG_FILE="${CONFIG_DIR}/setup.log"

# Create directories
mkdir -p "${CONFIG_DIR}"
mkdir -p "${USER_HOME}/.vscode-remote/logs"

# Logging
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Print banner
print_banner() {
    cat << 'EOF'
╔═══════════════════════════════════════════════════════════════╗
║     VS Code Remote Development with AI Integration Setup      ║
║                   Powered by AiCan 2.0                        ║
╚═══════════════════════════════════════════════════════════════╝
EOF
}

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    local missing=()
    
    # Check required commands
    for cmd in git curl jq; do
        if ! command -v "$cmd" &> /dev/null; then
            missing+=("$cmd")
        fi
    done
    
    if [ ${#missing[@]} -ne 0 ]; then
        log "Missing required tools: ${missing[*]}"
        log "Installing missing dependencies..."
        
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew install "${missing[@]}"
        elif command -v apt-get &> /dev/null; then
            sudo apt-get update && sudo apt-get install -y "${missing[@]}"
        else
            log "ERROR: Please install: ${missing[*]}"
            exit 1
        fi
    fi
    
    log "✓ Prerequisites satisfied"
}

# Quick VS Code installation
install_vscode_quick() {
    if command -v code &> /dev/null; then
        log "✓ VS Code already installed"
        return 0
    fi
    
    log "Installing VS Code..."
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew install --cask visual-studio-code
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Quick install via snap
        sudo snap install code --classic 2>/dev/null || {
            # Fallback to manual install
            wget -qO- https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor > packages.microsoft.gpg
            sudo install -o root -g root -m 644 packages.microsoft.gpg /etc/apt/trusted.gpg.d/
            sudo sh -c 'echo "deb [arch=amd64,arm64,armhf signed-by=/etc/apt/trusted.gpg.d/packages.microsoft.gpg] https://packages.microsoft.com/repos/code stable main" > /etc/apt/sources.list.d/vscode.list'
            sudo apt update && sudo apt install code
        }
    fi
    
    log "✓ VS Code installed"
}

# Setup SSH with optimized config
setup_ssh_optimized() {
    log "Setting up optimized SSH configuration..."
    
    # Create SSH directory
    mkdir -p ~/.ssh
    chmod 700 ~/.ssh
    
    # Generate key if needed
    if [[ ! -f ~/.ssh/id_ed25519 ]]; then
        ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "vscode-ai@$(hostname)"
        log "✓ SSH key generated"
    fi
    
    # Optimized SSH config for VS Code
    cat > ~/.ssh/config << 'EOF'
# Optimized VS Code Remote SSH Configuration
# AI-Enhanced Development Environment

# Global optimization settings
Host *
    # Connection optimization
    ControlMaster auto
    ControlPath ~/.ssh/control-%C
    ControlPersist 10m
    ServerAliveInterval 60
    ServerAliveCountMax 3
    
    # Performance settings
    Compression yes
    TCPKeepAlive yes
    
    # Security
    Protocol 2
    StrictHostKeyChecking ask
    IdentitiesOnly yes
    
    # VS Code specific
    RemoteForward /tmp/vscode-ssh-auth-sock $SSH_AUTH_SOCK
    ForwardAgent yes

# Local development (for testing)
Host localhost local
    HostName 127.0.0.1
    User $USER
    Port 22
    IdentityFile ~/.ssh/id_ed25519
    StrictHostKeyChecking no
    UserKnownHostsFile /dev/null

# Template for remote hosts
# Host my-dev-server
#     HostName remote.example.com
#     User developer
#     Port 22
#     IdentityFile ~/.ssh/id_ed25519
#     # VS Code Remote specific
#     RemoteCommand cd ~/projects && exec $SHELL
#     RequestTTY yes
EOF
    
    chmod 600 ~/.ssh/config
    log "✓ SSH configuration optimized"
}

# Install and configure AI extensions
setup_ai_extensions() {
    log "Installing AI-powered extensions..."
    
    # Core AI extensions
    local ai_extensions=(
        "GitHub.copilot"
        "GitHub.copilot-chat"
        "GitHub.copilot-labs"
        "GitHub.vscode-pull-request-github"
    )
    
    # Remote development extensions
    local remote_extensions=(
        "ms-vscode-remote.remote-ssh"
        "ms-vscode-remote.remote-ssh-edit"
        "ms-vscode.remote-explorer"
        "ms-vscode-remote.vscode-remote-extensionpack"
        "ms-vscode.remote-repositories"
    )
    
    # Productivity extensions
    local productivity_extensions=(
        "eamodio.gitlens"
        "usernamehw.errorlens"
        "streetsidesoftware.code-spell-checker"
        "wayou.vscode-todo-highlight"
        "gruntfuggly.todo-tree"
    )
    
    # Install all extensions
    for ext in "${ai_extensions[@]}" "${remote_extensions[@]}" "${productivity_extensions[@]}"; do
        log "Installing $ext..."
        code --install-extension "$ext" --force 2>/dev/null || log "Warning: Failed to install $ext"
    done
    
    log "✓ AI extensions installed"
}

# Configure AI-optimized VS Code settings
configure_ai_settings() {
    log "Configuring AI-optimized settings..."
    
    # Determine settings path
    local settings_dir
    if [[ "$OSTYPE" == "darwin"* ]]; then
        settings_dir="$HOME/Library/Application Support/Code/User"
    else
        settings_dir="$HOME/.config/Code/User"
    fi
    
    mkdir -p "$settings_dir"
    
    # Create AI-optimized settings
    cat > "$settings_dir/settings.json" << 'EOF'
{
    // AI-Powered Development Settings
    "github.copilot.enable": {
        "*": true,
        "yaml": true,
        "plaintext": false,
        "markdown": true,
        "scminput": false
    },
    
    // Copilot Advanced Configuration
    "github.copilot.advanced": {
        "inlineSuggestCount": 5,
        "listCount": 10,
        "secretScanning": true,
        "length": 500,
        "temperature": 0.8,
        "top_p": 0.95,
        "stops": {
            "*": ["\n\n\n", "\r\n\r\n\r\n"]
        }
    },
    
    // Copilot Chat Settings
    "github.copilot.chat.welcomeMessage": "onStart",
    "github.copilot.chat.localeOverride": "en-US",
    
    // Editor AI Integration
    "editor.inlineSuggest.enabled": true,
    "editor.suggestSelection": "first",
    "editor.acceptSuggestionOnCommitCharacter": true,
    "editor.acceptSuggestionOnEnter": "on",
    "editor.quickSuggestions": {
        "other": true,
        "comments": true,
        "strings": true
    },
    
    // Remote Development Optimization
    "remote.SSH.defaultExtensions": [
        "GitHub.copilot",
        "GitHub.copilot-chat",
        "ms-vscode.remote-explorer"
    ],
    "remote.SSH.configFile": "~/.ssh/config",
    "remote.SSH.connectTimeout": 30,
    "remote.SSH.showLoginTerminal": false,
    "remote.SSH.useLocalServer": true,
    "remote.SSH.enableDynamicForwarding": true,
    "remote.SSH.enableX11Forwarding": false,
    "remote.SSH.enableAgentForwarding": true,
    
    // Performance Settings
    "remote.SSH.maxReconnectionAttempts": 5,
    "remote.SSH.reconnectInterval": 5000,
    "remote.downloadExtensionsLocally": true,
    "remote.restoreForwardedPorts": true,
    "remote.autoForwardPorts": true,
    "remote.autoForwardPortsSource": "process",
    
    // Security
    "security.workspace.trust.enabled": true,
    "security.workspace.trust.startupPrompt": "always",
    "security.workspace.trust.untrustedFiles": "prompt",
    
    // Terminal Integration
    "terminal.integrated.defaultProfile.linux": "bash",
    "terminal.integrated.defaultProfile.osx": "zsh",
    "terminal.integrated.inheritEnv": true,
    "terminal.integrated.env.linux": {
        "VSCODE_REMOTE": "true"
    },
    
    // File Watcher Optimization
    "files.watcherExclude": {
        "**/.git/objects/**": true,
        "**/.git/subtree-cache/**": true,
        "**/node_modules/**": true,
        "**/.venv/**": true,
        "**/target/**": true,
        "**/dist/**": true,
        "**/build/**": true
    },
    
    // Search Optimization
    "search.exclude": {
        "**/node_modules": true,
        "**/bower_components": true,
        "**/dist": true,
        "**/build": true,
        "**/.git": true,
        "**/.venv": true
    },
    
    // Workspace Settings
    "workbench.startupEditor": "none",
    "workbench.tips.enabled": false,
    "workbench.colorTheme": "Default Dark+",
    "workbench.iconTheme": "vscode-icons"
}
EOF
    
    log "✓ AI-optimized settings configured"
}

# Setup GitHub authentication for Copilot
setup_github_auth() {
    log "Setting up GitHub authentication..."
    
    # Install GitHub CLI if needed
    if ! command -v gh &> /dev/null; then
        log "Installing GitHub CLI..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew install gh
        else
            curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
            echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
            sudo apt update && sudo apt install gh
        fi
    fi
    
    # Check authentication status
    if ! gh auth status &> /dev/null; then
        log "Please authenticate with GitHub to enable Copilot:"
        gh auth login --web --scopes "copilot"
    else
        log "✓ Already authenticated with GitHub"
    fi
}

# Create AI-enhanced productivity scripts
create_ai_scripts() {
    log "Creating AI productivity scripts..."
    
    # Copilot optimization script
    cat > "${CONFIG_DIR}/optimize-copilot.sh" << 'EOF'
#!/bin/bash
# Optimize Copilot context for better suggestions

create_copilot_ignore() {
    cat > .copilotignore << 'IGNORE'
# Copilot Ignore Patterns
# Optimize AI context by excluding irrelevant files

# Dependencies
node_modules/
vendor/
venv/
.venv/
__pycache__/
*.pyc

# Build outputs
dist/
build/
target/
out/
bin/
obj/

# Large files
*.log
*.csv
*.sql
*.json
*.xml

# Media files
*.jpg
*.jpeg
*.png
*.gif
*.mp4
*.mov
*.pdf

# Sensitive data
.env
.env.*
secrets/
credentials/
*.key
*.pem
*.cert
IGNORE
    echo "✓ Created .copilotignore"
}

# Workspace-specific Copilot settings
create_workspace_settings() {
    mkdir -p .vscode
    cat > .vscode/settings.json << 'SETTINGS'
{
    "github.copilot.enable": {
        "*": true
    },
    "github.copilot.advanced": {
        "inlineSuggestCount": 5,
        "temperature": 0.8
    }
}
SETTINGS
    echo "✓ Created workspace settings"
}

# Main execution
case "${1:-help}" in
    init)
        create_copilot_ignore
        create_workspace_settings
        echo "✓ Copilot optimized for this workspace"
        ;;
    *)
        echo "Usage: $0 init"
        echo "Initializes Copilot optimization for current workspace"
        ;;
esac
EOF
    chmod +x "${CONFIG_DIR}/optimize-copilot.sh"
    
    # Remote development helper
    cat > "${CONFIG_DIR}/remote-dev.sh" << 'EOF'
#!/bin/bash
# AI-Enhanced Remote Development Helper

case "${1:-help}" in
    connect)
        HOST="${2:-localhost}"
        echo "Connecting to $HOST with AI features..."
        code --remote ssh-remote+"$HOST" \
            --enable-proposed-api GitHub.copilot \
            --enable-proposed-api GitHub.copilot-chat
        ;;
    
    tunnel)
        NAME="${2:-$(hostname)}"
        echo "Starting secure tunnel: $NAME"
        code tunnel --name "$NAME" --accept-server-license-terms
        ;;
    
    sync)
        HOST="${2}"
        if [[ -z "$HOST" ]]; then
            echo "Usage: $0 sync <host>"
            exit 1
        fi
        echo "Syncing AI settings to $HOST..."
        scp ~/.config/Code/User/settings.json "$HOST:.config/Code/User/"
        echo "✓ Settings synced"
        ;;
    
    status)
        echo "=== Remote Development Status ==="
        echo "SSH Connections:"
        ss -tn state established '( dport = :22 )' | tail -n +2
        echo ""
        echo "VS Code Tunnels:"
        pgrep -af "code tunnel" || echo "No active tunnels"
        echo ""
        echo "Copilot Status:"
        gh copilot status 2>/dev/null || echo "Not authenticated"
        ;;
    
    *)
        echo "AI-Enhanced Remote Development Helper"
        echo "Usage: $0 [command] [args]"
        echo ""
        echo "Commands:"
        echo "  connect <host>  - Connect to remote with AI features"
        echo "  tunnel [name]   - Start VS Code tunnel"
        echo "  sync <host>     - Sync AI settings to remote"
        echo "  status          - Show connection status"
        ;;
esac
EOF
    chmod +x "${CONFIG_DIR}/remote-dev.sh"
    
    # Create global aliases
    cat > "${CONFIG_DIR}/aliases.sh" << EOF
# AI-Enhanced VS Code Remote Development Aliases
alias vsr='${CONFIG_DIR}/remote-dev.sh'
alias vsr-connect='${CONFIG_DIR}/remote-dev.sh connect'
alias vsr-tunnel='${CONFIG_DIR}/remote-dev.sh tunnel'
alias vsr-status='${CONFIG_DIR}/remote-dev.sh status'
alias copilot-init='${CONFIG_DIR}/optimize-copilot.sh init'

# Quick monitoring
alias vsr-monitor='${USER_HOME}/vscode-remote-monitor.sh --dashboard'
alias vsr-logs='tail -f ${USER_HOME}/.vscode-remote/logs/*.log'
EOF
    
    log "✓ AI productivity scripts created"
}

# Setup VS Code tunnel service
setup_tunnel_service() {
    log "Setting up VS Code tunnel service..."
    
    # Create systemd service (Linux only)
    if [[ "$OSTYPE" == "linux-gnu"* ]] && command -v systemctl &> /dev/null; then
        cat > "${CONFIG_DIR}/vscode-tunnel.service" << EOF
[Unit]
Description=VS Code Tunnel Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$HOME
ExecStart=/usr/bin/code tunnel --name $(hostname)-tunnel --accept-server-license-terms
Restart=always
RestartSec=10
Environment="PATH=/usr/local/bin:/usr/bin:/bin"

[Install]
WantedBy=multi-user.target
EOF
        
        log "To install tunnel service:"
        log "  sudo cp ${CONFIG_DIR}/vscode-tunnel.service /etc/systemd/system/"
        log "  sudo systemctl enable vscode-tunnel"
        log "  sudo systemctl start vscode-tunnel"
    fi
    
    # Create launchd plist (macOS only)
    if [[ "$OSTYPE" == "darwin"* ]]; then
        cat > "${CONFIG_DIR}/com.vscode.tunnel.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.vscode.tunnel</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/local/bin/code</string>
        <string>tunnel</string>
        <string>--name</string>
        <string>$(hostname)-tunnel</string>
        <string>--accept-server-license-terms</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>${USER_HOME}/.vscode-remote/logs/tunnel.log</string>
    <key>StandardErrorPath</key>
    <string>${USER_HOME}/.vscode-remote/logs/tunnel.error.log</string>
</dict>
</plist>
EOF
        
        log "To install tunnel service:"
        log "  cp ${CONFIG_DIR}/com.vscode.tunnel.plist ~/Library/LaunchAgents/"
        log "  launchctl load ~/Library/LaunchAgents/com.vscode.tunnel.plist"
    fi
}

# Create monitoring dashboard
setup_monitoring_dashboard() {
    log "Setting up monitoring dashboard..."
    
    cat > "${USER_HOME}/vscode-remote-monitor.sh" << 'EOF'
#!/bin/bash
# Enhanced VS Code Remote Monitoring with AI Metrics

METRICS_DIR="$HOME/.vscode-remote/logs"
METRICS_FILE="$METRICS_DIR/metrics.json"
AI_METRICS_FILE="$METRICS_DIR/ai-metrics.json"

mkdir -p "$METRICS_DIR"

# Collect system metrics
collect_system_metrics() {
    local ssh_status=$(systemctl is-active sshd 2>/dev/null || echo "unknown")
    local tunnel_status=$(pgrep -f "code tunnel" &>/dev/null && echo "running" || echo "stopped")
    local connections=$(ss -tn state established '( dport = :22 )' 2>/dev/null | wc -l)
    local cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1)
    local memory_usage=$(free | grep Mem | awk '{print int(($3/$2) * 100.0)}')
    local vscode_processes=$(pgrep -f 'code|node' | wc -l)
    
    cat > "$METRICS_FILE" << JSON
{
    "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
    "system": {
        "ssh_status": "$ssh_status",
        "tunnel_status": "$tunnel_status",
        "active_connections": $connections,
        "cpu_usage_percent": $cpu_usage,
        "memory_usage_percent": $memory_usage,
        "vscode_processes": $vscode_processes
    }
}
JSON
}

# Collect AI metrics
collect_ai_metrics() {
    local copilot_active=$(code --list-extensions | grep -q "GitHub.copilot" && echo "true" || echo "false")
    local copilot_version=$(code --list-extensions --show-versions | grep "GitHub.copilot" | cut -d'@' -f2 || echo "unknown")
    
    cat > "$AI_METRICS_FILE" << JSON
{
    "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
    "ai_features": {
        "copilot_installed": $copilot_active,
        "copilot_version": "$copilot_version",
        "github_authenticated": $(gh auth status &>/dev/null && echo "true" || echo "false")
    }
}
JSON
}

# Display dashboard
show_dashboard() {
    clear
    echo "╔═══════════════════════════════════════════════════════════════╗"
    echo "║          VS Code Remote Development Monitor (AI-Enhanced)      ║"
    echo "╚═══════════════════════════════════════════════════════════════╝"
    echo ""
    
    if [[ -f "$METRICS_FILE" ]]; then
        echo "System Metrics:"
        jq -r '
            "  SSH Status:       " + .system.ssh_status + "\n" +
            "  Tunnel Status:    " + .system.tunnel_status + "\n" +
            "  Connections:      " + (.system.active_connections|tostring) + "\n" +
            "  CPU Usage:        " + (.system.cpu_usage_percent|tostring) + "%\n" +
            "  Memory Usage:     " + (.system.memory_usage_percent|tostring) + "%\n" +
            "  VS Code Procs:    " + (.system.vscode_processes|tostring)
        ' "$METRICS_FILE" 2>/dev/null || cat "$METRICS_FILE"
    fi
    
    echo ""
    
    if [[ -f "$AI_METRICS_FILE" ]]; then
        echo "AI Features:"
        jq -r '
            "  Copilot:          " + (if .ai_features.copilot_installed then "✓ Installed" else "✗ Not Installed" end) + "\n" +
            "  Version:          " + .ai_features.copilot_version + "\n" +
            "  GitHub Auth:      " + (if .ai_features.github_authenticated then "✓ Connected" else "✗ Not Connected" end)
        ' "$AI_METRICS_FILE" 2>/dev/null || cat "$AI_METRICS_FILE"
    fi
    
    echo ""
    echo "Last Update: $(date)"
}

# Main execution
case "${1:-dashboard}" in
    --daemon)
        while true; do
            collect_system_metrics
            collect_ai_metrics
            sleep 30
        done
        ;;
    --once)
        collect_system_metrics
        collect_ai_metrics
        ;;
    --dashboard)
        while true; do
            collect_system_metrics
            collect_ai_metrics
            show_dashboard
            sleep 5
        done
        ;;
    --json)
        cat "$METRICS_FILE" 2>/dev/null || echo '{}'
        ;;
    *)
        echo "Usage: $0 [--daemon|--once|--dashboard|--json]"
        ;;
esac
EOF
    chmod +x "${USER_HOME}/vscode-remote-monitor.sh"
    
    log "✓ Monitoring dashboard created"
}

# Quick setup mode
quick_setup() {
    log "Running quick setup..."
    
    check_prerequisites
    install_vscode_quick
    setup_ssh_optimized
    
    # Install only essential extensions
    local essential_extensions=(
        "ms-vscode-remote.remote-ssh"
        "GitHub.copilot"
    )
    
    for ext in "${essential_extensions[@]}"; do
        code --install-extension "$ext" --force 2>/dev/null || true
    done
    
    log "✓ Quick setup complete"
    log "Run 'code tunnel' to start remote access"
}

# AI-only setup
ai_only_setup() {
    log "Setting up AI features only..."
    
    check_prerequisites
    setup_github_auth
    setup_ai_extensions
    configure_ai_settings
    create_ai_scripts
    
    log "✓ AI setup complete"
    log "Restart VS Code to activate AI features"
}

# Security-only setup
security_only_setup() {
    log "Setting up security features only..."
    
    setup_ssh_optimized
    
    # Create security monitoring script
    cat > "${CONFIG_DIR}/security-monitor.sh" << 'EOF'
#!/bin/bash
# Security monitoring for VS Code remote

check_ssh_security() {
    echo "SSH Security Check:"
    echo "=================="
    
    # Check SSH config permissions
    stat -c "%a %n" ~/.ssh/config 2>/dev/null || stat -f "%Lp %N" ~/.ssh/config
    
    # Check for password authentication
    grep -i "PasswordAuthentication" /etc/ssh/sshd_config 2>/dev/null
    
    # Check failed login attempts
    echo ""
    echo "Recent failed SSH attempts:"
    grep "Failed password" /var/log/auth.log 2>/dev/null | tail -5 || \
    grep "Failed password" /var/log/secure 2>/dev/null | tail -5 || \
    echo "No auth logs accessible"
}

check_ssh_security
EOF
    chmod +x "${CONFIG_DIR}/security-monitor.sh"
    
    log "✓ Security setup complete"
}

# Full setup
full_setup() {
    log "Running full setup..."
    
    check_prerequisites
    install_vscode_quick
    setup_ssh_optimized
    setup_github_auth
    setup_ai_extensions
    configure_ai_settings
    create_ai_scripts
    setup_tunnel_service
    setup_monitoring_dashboard
    
    # Add aliases to shell profile
    local shell_profile=""
    if [[ -f "$HOME/.zshrc" ]]; then
        shell_profile="$HOME/.zshrc"
    elif [[ -f "$HOME/.bashrc" ]]; then
        shell_profile="$HOME/.bashrc"
    fi
    
    if [[ -n "$shell_profile" ]]; then
        echo "" >> "$shell_profile"
        echo "# VS Code Remote AI Development" >> "$shell_profile"
        echo "source ${CONFIG_DIR}/aliases.sh" >> "$shell_profile"
        log "✓ Shell aliases added to $shell_profile"
    fi
    
    log "✓ Full setup complete"
}

# Display final instructions
show_instructions() {
    cat << EOF

╔═══════════════════════════════════════════════════════════════╗
║                    Setup Complete! 🎉                         ║
╚═══════════════════════════════════════════════════════════════╝

Quick Start Commands:
─────────────────────
  Start tunnel:     code tunnel
  Connect remote:   ${CONFIG_DIR}/remote-dev.sh connect <host>
  Monitor:          ~/vscode-remote-monitor.sh --dashboard
  
AI Features:
────────────
  Setup Copilot:    gh auth login --scopes copilot
  Optimize workspace: ${CONFIG_DIR}/optimize-copilot.sh init
  
Configuration:
──────────────
  Settings:         ~/.config/Code/User/settings.json
  SSH Config:       ~/.ssh/config
  Scripts:          ${CONFIG_DIR}/

For help:         ${CONFIG_DIR}/remote-dev.sh help

EOF

    if [[ "$SETUP_MODE" == "full" ]]; then
        echo "Restart your shell or run: source ${CONFIG_DIR}/aliases.sh"
    fi
}

# Main execution
main() {
    print_banner
    
    case "$SETUP_MODE" in
        quick)
            quick_setup
            ;;
        ai-only)
            ai_only_setup
            ;;
        security-only)
            security_only_setup
            ;;
        full|*)
            full_setup
            ;;
    esac
    
    show_instructions
    log "Setup completed in mode: $SETUP_MODE"
}

# Run main
main