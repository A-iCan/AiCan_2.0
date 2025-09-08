#!/usr/bin/env bash
# =============================================================================
# AiCan Dev Platform - Environment Initialization
# =============================================================================
# Purpose: Declarative, idempotent environment setup via Brewfile/stow
# Implements enterprise best practices from Google, Meta, and tech leaders
# =============================================================================

set -euo pipefail
IFS=$'\n\t'

# Source utilities
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/utils.sh
source "$SCRIPT_DIR/utils.sh"

# Configuration
readonly PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
readonly BREWFILE="$PROJECT_ROOT/Brewfile"
readonly DOTFILES_DIR="$PROJECT_ROOT/dotfiles"

# =============================================================================
# Main Initialization Functions
# =============================================================================

init_homebrew() {
    log_info "🍺 Initializing Homebrew..."

    if ! command -v brew &> /dev/null; then
        log_warn "Homebrew not found. Installing..."

        # Install Homebrew with enterprise security considerations
        if [[ -f "/opt/homebrew/bin/brew" ]]; then
            # Apple Silicon path
            eval "$(/opt/homebrew/bin/brew shellenv)"
        elif [[ -f "/usr/local/bin/brew" ]]; then
            # Intel path
            eval "$(/usr/local/bin/brew shellenv)"
        else
            # Fresh install
            log_info "Installing Homebrew..."
            /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

            # Set up PATH for current session
            if [[ -f "/opt/homebrew/bin/brew" ]]; then
                eval "$(/opt/homebrew/bin/brew shellenv)"
            else
                eval "$(/usr/local/bin/brew shellenv)"
            fi
        fi
    fi

    # Verify installation
    if check_homebrew; then
        log_success "Homebrew initialized successfully"

        # Update Homebrew
        log_info "Updating Homebrew..."
        retry_cmd 3 5 "brew update"

        # Security: Verify taps are from official sources
        log_info "Verifying Homebrew security..."
        local unsafe_taps=0
        while IFS= read -r tap; do
            if [[ ! "$tap" =~ ^(homebrew/|microsoft/|github/|google/) ]]; then
                log_warn "Potentially unsafe tap detected: $tap"
                ((unsafe_taps++))
            fi
        done < <(brew tap 2>/dev/null)

        if (( unsafe_taps == 0 )); then
            log_success "Homebrew security check passed"
        else
            log_warn "Found $unsafe_taps potentially unsafe taps"
        fi
    else
        log_error "Failed to initialize Homebrew"
        return 1
    fi
}

install_from_brewfile() {
    log_info "📦 Installing packages from Brewfile..."

    if [[ ! -f "$BREWFILE" ]]; then
        log_error "Brewfile not found: $BREWFILE"
        return 1
    fi

    # Validate Brewfile syntax
    log_info "Validating Brewfile syntax..."
    if ! brew bundle check --file="$BREWFILE" --verbose; then
        log_warn "Some packages in Brewfile are not installed"
    fi

    # Install packages with retry logic
    log_info "Installing packages (this may take several minutes)..."
    if retry_cmd 2 10 "brew bundle install --file='$BREWFILE' --no-lock"; then
        log_success "Brewfile packages installed successfully"

        # Verify critical installations
        verify_critical_packages
    else
        log_error "Failed to install some packages from Brewfile"
        return 1
    fi
}

verify_critical_packages() {
    log_info "🔍 Verifying critical package installations..."

    local critical_packages=("git" "node" "python3" "tmux" "jq")
    local failed_packages=()

    for package in "${critical_packages[@]}"; do
        if command -v "$package" &> /dev/null; then
            log_success "✓ $package is available"
        else
            log_error "✗ $package is missing"
            failed_packages+=("$package")
        fi
    done

    if (( ${#failed_packages[@]} == 0 )); then
        log_success "All critical packages verified"
    else
        log_error "Missing critical packages: ${failed_packages[*]}"
        return 1
    fi
}

setup_dotfiles() {
    log_info "⚙️ Setting up dotfiles with stow..."

    # Check if stow is available
    if ! command -v stow &> /dev/null; then
        log_warn "stow not found, attempting to install..."
        if ! retry_cmd 2 5 "brew install stow"; then
            log_error "Failed to install stow"
            return 1
        fi
    fi

    # Create dotfiles directory if it doesn't exist
    if [[ ! -d "$DOTFILES_DIR" ]]; then
        log_info "Creating dotfiles directory structure..."
        mkdir -p "$DOTFILES_DIR"/{git,tmux,shell,vscode}

        # Create basic dotfiles
        create_default_dotfiles
    fi

    # Apply dotfiles with stow
    if [[ -d "$DOTFILES_DIR" ]] && [[ -n "$(ls -A "$DOTFILES_DIR" 2>/dev/null)" ]]; then
        log_info "Applying dotfiles..."
        cd "$DOTFILES_DIR"

        for config_dir in */; do
            local config_name="${config_dir%/}"
            log_info "Applying $config_name configuration..."

            if stow --target="$HOME" --restow "$config_name" 2>/dev/null; then
                log_success "Applied $config_name configuration"
            else
                log_warn "Failed to apply $config_name configuration (conflicts may exist)"
            fi
        done

        cd "$PROJECT_ROOT"
        log_success "Dotfiles setup completed"
    else
        log_warn "No dotfiles found to apply"
    fi
}

create_default_dotfiles() {
    log_info "Creating default dotfiles..."

    # Git configuration
    cat > "$DOTFILES_DIR/git/.gitconfig" << 'EOF'
[core]
    editor = code --wait
    autocrlf = input
    safecrlf = true

[init]
    defaultBranch = main

[push]
    default = simple

[pull]
    rebase = false

[merge]
    tool = vscode

[mergetool "vscode"]
    cmd = code --wait $MERGED

[diff]
    tool = vscode

[difftool "vscode"]
    cmd = code --wait --diff $LOCAL $REMOTE

[alias]
    st = status
    co = checkout
    br = branch
    ci = commit
    unstage = reset HEAD --
    last = log -1 HEAD
    visual = !gitk

[color]
    ui = auto
EOF

    # Tmux configuration for GPS sessions
    cat > "$DOTFILES_DIR/tmux/.tmux.conf" << 'EOF'
# AiCan Dev Platform - Tmux Configuration

# Set prefix key to Ctrl-a
set-option -g prefix C-a
unbind-key C-b
bind-key C-a send-prefix

# Enable mouse support
set -g mouse on

# Improve colors
set -g default-terminal "screen-256color"

# Start windows and panes at 1, not 0
set -g base-index 1
setw -g pane-base-index 1

# Reload config file
bind r source-file ~/.tmux.conf \; display "Config reloaded!"

# Split panes using | and -
bind | split-window -h
bind - split-window -v
unbind '"'
unbind %

# Switch panes using Alt-arrow without prefix
bind -n M-Left select-pane -L
bind -n M-Right select-pane -R
bind -n M-Up select-pane -U
bind -n M-Down select-pane -D

# Enable activity alerts
setw -g monitor-activity on
set -g visual-activity on

# Status bar customization for GPS context
set -g status-bg colour235
set -g status-fg colour136
set -g status-left-length 50
set -g status-left "#[fg=colour166]#(echo $GPS_ID)#[fg=colour136] | #S "
set -g status-right "#[fg=colour166]%H:%M %d-%b-%y"

# Window status format
setw -g window-status-format " #I: #W "
setw -g window-status-current-format " #I: #W "
setw -g window-status-current-style bg=colour166,fg=colour235
EOF

    # Shell configuration
    cat > "$DOTFILES_DIR/shell/.zshrc_aican" << 'EOF'
# AiCan Dev Platform - Shell Configuration

# GPS Environment Variables
export GPS_ID="${GPS_ID:-AICAN_DEV}"
export GPS_ROLE="${GPS_ROLE:-platform}"
export GPS_WORKSPACE="${GPS_WORKSPACE:-$HOME/AiCan_2.0}"

# Enhanced PATH
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PATH="$GPS_WORKSPACE/scripts:$PATH"

# Development aliases
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'
alias ..='cd ..'
alias ...='cd ../..'

# AiCan specific aliases
alias aican='$GPS_WORKSPACE/aican'
alias gps-status='echo "GPS: $GPS_ID ($GPS_ROLE) | Workspace: $GPS_WORKSPACE"'
alias pm2-aican='pm2 list | grep aican'

# Enhanced prompt with GPS context
if [[ -n "$GPS_ID" ]]; then
    export PS1="%{$fg[yellow]%}[$GPS_ID]%{$reset_color%} %{$fg[cyan]%}%~%{$reset_color%} $ "
fi

# Load project-specific environment
if [[ -f "$GPS_WORKSPACE/.env" ]]; then
    set -a
    source "$GPS_WORKSPACE/.env"
    set +a
fi

# History configuration
export HISTSIZE=10000
export SAVEHIST=10000
setopt HIST_IGNORE_DUPS
setopt HIST_IGNORE_SPACE
setopt SHARE_HISTORY

# Enable completion
autoload -U compinit
compinit

# Enable FZF if available
if command -v fzf &> /dev/null; then
    source /opt/homebrew/opt/fzf/shell/completion.zsh 2>/dev/null
    source /opt/homebrew/opt/fzf/shell/key-bindings.zsh 2>/dev/null
fi
EOF

    log_success "Default dotfiles created"
}

setup_npm_global() {
    log_info "📦 Setting up global npm packages..."

    if ! check_node; then
        log_error "Node.js not available for npm setup"
        return 1
    fi

    # Essential global packages for development
    local npm_packages=(
        "pm2@latest"           # Process manager
        "n8n@latest"           # Workflow automation
        "@nestjs/cli@latest"   # NestJS CLI for enterprise apps
        "typescript@latest"    # TypeScript compiler
        "eslint@latest"        # Linting
        "prettier@latest"      # Code formatting
    )

    log_info "Installing essential npm packages globally..."
    for package in "${npm_packages[@]}"; do
        if retry_cmd 2 5 "npm install -g $package"; then
            log_success "Installed $package"
        else
            log_warn "Failed to install $package"
        fi
    done
}

setup_python_env() {
    log_info "🐍 Setting up Python environment..."

    if ! check_python; then
        log_error "Python3 not available for environment setup"
        return 1
    fi

    # Essential Python packages for AI development
    local python_packages=(
        "pip --upgrade"
        "setuptools wheel"
        "requests"
        "psutil"
        "aiohttp"
        "hypothesis"  # For property-based testing
        "pytest"      # Testing framework
    )

    log_info "Installing essential Python packages..."
    for package in "${python_packages[@]}"; do
        if retry_cmd 2 5 "pip3 install $package"; then
            log_success "Installed $package"
        else
            log_warn "Failed to install $package"
        fi
    done
}

setup_git_hooks() {
    log_info "🔗 Setting up Git hooks..."

    local hooks_dir="$PROJECT_ROOT/.git/hooks"

    if [[ ! -d "$hooks_dir" ]]; then
        log_warn "Not in a Git repository - skipping hooks setup"
        return 0
    fi

    # Pre-commit hook for SOLID compliance checking
    cat > "$hooks_dir/pre-commit" << 'EOF'
#!/usr/bin/env bash
# Pre-commit hook for SOLID compliance and code quality

set -euo pipefail

echo "🔍 Running pre-commit checks..."

# Check for SOLID principle violations (simplified)
if git diff --cached --name-only | grep -E '\.(py|js|ts)$' > /dev/null; then
    echo "🏗️ Checking SOLID compliance..."

    # Check for common violations
    violations=0

    # Single Responsibility Principle check
    while IFS= read -r file; do
        if [[ -f "$file" ]]; then
            # Simple heuristic: files with too many class definitions
            class_count=$(grep -c "^class " "$file" 2>/dev/null || echo 0)
            if (( class_count > 3 )); then
                echo "⚠️ Potential SRP violation in $file: $class_count classes"
                ((violations++))
            fi
        fi
    done < <(git diff --cached --name-only | grep -E '\.(py|js|ts)$')

    if (( violations > 0 )); then
        echo "❌ Found $violations potential SOLID violations"
        echo "💡 Consider refactoring before committing"
        # Don't fail the commit, just warn
    fi
fi

echo "✅ Pre-commit checks completed"
EOF

    chmod +x "$hooks_dir/pre-commit"
    log_success "Git hooks configured"
}

generate_project_config() {
    log_info "⚙️ Generating project configuration files..."

    # Generate .env template
    if [[ ! -f "$PROJECT_ROOT/.env" ]]; then
        generate_env_template "$PROJECT_ROOT/.env.template"

        # Create actual .env file with defaults
        cp "$PROJECT_ROOT/.env.template" "$PROJECT_ROOT/.env"
        log_info "Created .env file - please update with your actual values"
    fi

    # Generate VS Code settings
    local vscode_dir="$PROJECT_ROOT/.vscode"
    ensure_directory "$vscode_dir"

    if [[ ! -f "$vscode_dir/settings.json" ]]; then
        cat > "$vscode_dir/settings.json" << 'EOF'
{
    "files.exclude": {
        "**/.git": true,
        "**/.DS_Store": true,
        "**/node_modules": true,
        "**/__pycache__": true,
        "**/*.pyc": true,
        ".env": false
    },
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
        "source.fixAll.eslint": true
    },
    "python.defaultInterpreterPath": "/usr/bin/python3",
    "typescript.preferences.includePackageJsonAutoImports": "on",
    "json.schemas": [
        {
            "fileMatch": ["ecosystem.config.js"],
            "url": "https://json.schemastore.org/pm2-ecosystem.json"
        }
    ]
}
EOF
        log_success "VS Code settings created"
    fi

    # Generate project documentation
    if [[ ! -f "$PROJECT_ROOT/DEVELOPMENT.md" ]]; then
        cat > "$PROJECT_ROOT/DEVELOPMENT.md" << 'EOF'
# AiCan Dev Platform - Development Guide

## Quick Start

```bash
# Initialize development environment
./aican init

# Start the platform
./aican start

# Check system health
./aican health
```

## GPS (Global Process Scoping) System

The GPS system provides terminal isolation for different contexts:

- `AICAN_DEV` - Platform development and tooling
- `AICAN_FLY` - Flight booking application development

## Architecture

- **PM2 Ecosystem**: Process management and monitoring
- **N8N Orchestration**: Visual workflow automation
- **AI Agents**: Autonomous code generation and quality assurance
- **Enterprise Monitoring**: Health checks and observability

## Development Workflow

1. **Environment Setup**: `./aican init`
2. **Feature Development**: Work in GPS-isolated terminals
3. **Quality Assurance**: Automatic SOLID compliance checking
4. **Deployment**: Automated via N8N workflows

## Testing

```bash
# Run robustness tests
python3 test_robustness_simulation.py

# Run edge case tests
python3 enterprise_edge_case_tester.py

# Quick health check
python3 quick_robustness_check.py
```

## Configuration

- `Brewfile`: Declarative dependency management
- `ecosystem.config.js`: PM2 process configuration
- `.env`: Environment variables and API keys
EOF
        log_success "Development documentation created"
    fi
}

# =============================================================================
# Main Initialization Orchestration
# =============================================================================

main() {
    log_info "🚀 Starting AiCan Dev Platform initialization..."
    log_info "Project root: $PROJECT_ROOT"

    # Phase 1: Core system setup
    log_info "Phase 1: Core system setup"
    init_homebrew || { log_error "Failed to initialize Homebrew"; exit 1; }

    # Phase 2: Package installation
    log_info "Phase 2: Package installation"
    install_from_brewfile || { log_error "Failed to install packages"; exit 1; }

    # Phase 3: Development environment
    log_info "Phase 3: Development environment setup"
    setup_npm_global || log_warn "npm setup had issues"
    setup_python_env || log_warn "Python setup had issues"

    # Phase 4: Configuration and dotfiles
    log_info "Phase 4: Configuration setup"
    setup_dotfiles || log_warn "Dotfiles setup had issues"
    setup_git_hooks || log_warn "Git hooks setup had issues"
    generate_project_config || log_warn "Project config had issues"

    # Phase 5: System validation
    log_info "Phase 5: System validation"
    if check_system_health; then
        log_success "🎉 AiCan Dev Platform initialization completed successfully!"
        log_info ""
        log_info "Next steps:"
        log_info "1. Update .env file with your API keys"
        log_info "2. Run './aican start' to launch the platform"
        log_info "3. Access n8n at http://localhost:5678"
        log_info ""
        log_success "Ready for 80% AI Grind automation! 🤖"
    else
        log_warn "⚠️ Platform initialization completed with warnings"
        log_info "Check the logs and resolve any issues before starting development"
    fi
}

# Execute main function if script is run directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
