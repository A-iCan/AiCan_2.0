# AiCan Dev Platform - System Profile Configuration
# =============================================================================
# Purpose: System-wide environment setup for AiCan development
# Loaded by: Login shells (bash, zsh, sh)
# =============================================================================

# GPS (Global Process Scoping) System Configuration
export GPS_ID="${GPS_ID:-AICAN_DEV}"
export GPS_ROLE="${GPS_ROLE:-platform}"
export GPS_WORKSPACE="${GPS_WORKSPACE:-$HOME/AiCan_2.0}"
export GPS_LOG_DIR="${GPS_LOG_DIR:-$HOME/aican_logs}"

# Core development paths
export AICAN_ROOT="$GPS_WORKSPACE"
export AICAN_SCRIPTS="$GPS_WORKSPACE/scripts"
export AICAN_CLI="$GPS_WORKSPACE/aican_cli"

# Enhanced PATH for development tools
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PATH="$AICAN_SCRIPTS:$PATH"
export PATH="$HOME/.local/bin:$PATH"

# Node.js and npm configuration
export NODE_OPTIONS="--max-old-space-size=4096"
export NPM_CONFIG_FUND=false
export NPM_CONFIG_AUDIT=false

# Python development
export PYTHONPATH="$GPS_WORKSPACE:$PYTHONPATH"
export PYTHONDONTWRITEBYTECODE=1
export PIP_REQUIRE_VIRTUALENV=false

# Homebrew optimization
export HOMEBREW_NO_AUTO_UPDATE=1
export HOMEBREW_NO_ANALYTICS=1
export HOMEBREW_NO_INSTALL_CLEANUP=1

# Development tools
export EDITOR="code --wait"
export VISUAL="$EDITOR"
export PAGER="less -R"

# Git configuration
export GIT_EDITOR="$EDITOR"
export GIT_MERGE_TOOL="vscode"

# Terminal and shell enhancements
export CLICOLOR=1
export LSCOLORS=ExFxBxDxCxegedabagacad
export GREP_OPTIONS="--color=auto"

# History configuration
export HISTSIZE=10000
export HISTFILESIZE=20000
export HISTCONTROL=ignoredups:ignorespace

# Security and privacy
export HOMEBREW_NO_GITHUB_API=1
export DISABLE_AUTO_TITLE="true"

# Performance optimization
export DISABLE_MAGIC_FUNCTIONS=true
export COMPLETION_WAITING_DOTS="true"

# AiCan platform aliases
alias aican='$AICAN_CLI'
alias gps-status='echo "GPS: $GPS_ID ($GPS_ROLE) | Workspace: $GPS_WORKSPACE"'
alias gps-logs='tail -f $GPS_LOG_DIR/dev/*.log'
alias pm2-aican='pm2 list | grep -E "(aican|n8n|ai-)"'

# Development shortcuts
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'
alias ..='cd ..'
alias ...='cd ../..'
alias ....='cd ../../..'
alias grep='grep --color=auto'
alias fgrep='fgrep --color=auto'
alias egrep='egrep --color=auto'

# Git shortcuts
alias gs='git status'
alias ga='git add'
alias gc='git commit'
alias gp='git push'
alias gl='git log --oneline -10'
alias gd='git diff'

# AiCan development workflow
alias aican-init='$AICAN_CLI init'
alias aican-start='$AICAN_CLI start'
alias aican-status='$AICAN_CLI status'
alias aican-test='$AICAN_CLI test'
alias aican-health='$AICAN_CLI health'

# Enterprise development tools
alias docker-clean='docker system prune -a --volumes'
alias npm-clean='npm cache clean --force'
alias brew-clean='brew cleanup && brew doctor'

# Load additional configurations if they exist
[[ -f "$HOME/.profile.local" ]] && source "$HOME/.profile.local"
[[ -f "$GPS_WORKSPACE/.env" ]] && set -a && source "$GPS_WORKSPACE/.env" && set +a

# GPS context validation and warning
if [[ -z "$GPS_ID" ]]; then
    echo "⚠️  Warning: GPS_ID not set. Run 'aican gps set <context>' to configure."
fi

# Display GPS context on shell startup
echo "🎯 GPS Context: $GPS_ID ($GPS_ROLE) | Workspace: $GPS_WORKSPACE"
