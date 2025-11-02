#!/bin/bash

# Tu Automation Framework - Homebrew Manager Utility
# SOLID principles compliant macOS package management
# Optimized for CI/CD automation workflows

# Homebrew interface (Interface Segregation Principle)
declare -A BREW_PACKAGES
declare -A BREW_CASKS
declare -A BREW_SERVICES

# Package categories (Single Responsibility Principle)
init_package_definitions() {
    # Development tools
    BREW_PACKAGES[development]="node npm git curl wget jq bc tree htop"
    
    # CI/CD tools
    BREW_PACKAGES[cicd]="github-cli vercel-cli docker docker-compose"
    
    # Database tools
    BREW_PACKAGES[database]="postgresql redis mongodb"
    
    # Security tools
    BREW_PACKAGES[security]="gnupg pass age"
    
    # Monitoring tools
    BREW_PACKAGES[monitoring]="prometheus grafana"
    
    # GUI applications
    BREW_CASKS[development]="visual-studio-code postman docker"
    BREW_CASKS[productivity]="notion slack zoom"
    
    # Services that can be managed
    BREW_SERVICES[database]="postgresql redis mongodb"
    BREW_SERVICES[monitoring]="prometheus grafana"
}

# Homebrew installation validator (Dependency Inversion Principle)
validate_homebrew() {
    log "INFO" "🍺 Validating Homebrew installation"
    
    if ! command -v brew &> /dev/null; then
        log "WARN" "Homebrew not installed - installing now"
        install_homebrew
    fi
    
    # Check Homebrew health
    if brew doctor > /dev/null 2>&1; then
        log "INFO" "✅ Homebrew is healthy"
    else
        log "WARN" "⚠️ Homebrew has warnings - running maintenance"
        brew doctor || true
    fi
    
    # Update Homebrew
    log "INFO" "🔄 Updating Homebrew"
    brew update > /dev/null 2>&1
    
    log "INFO" "✅ Homebrew validation complete"
}

# Homebrew installer
install_homebrew() {
    log "INFO" "📦 Installing Homebrew"
    
    if /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"; then
        # Add Homebrew to PATH for Apple Silicon Macs
        if [[ "$(uname -m)" == "arm64" ]]; then
            echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
            eval "$(/opt/homebrew/bin/brew shellenv)"
        else
            echo 'eval "$(/usr/local/bin/brew shellenv)"' >> ~/.zprofile
            eval "$(/usr/local/bin/brew shellenv)"
        fi
        
        log "INFO" "✅ Homebrew installed successfully"
    else
        log "ERROR" "❌ Failed to install Homebrew"
        return 1
    fi
}

# Package installer (Open/Closed Principle)
install_package() {
    local package_name="$1"
    local package_type="${2:-formula}"  # formula or cask
    
    log "INFO" "📦 Installing $package_type: $package_name"
    
    # Check if already installed
    if is_package_installed "$package_name" "$package_type"; then
        log "INFO" "✅ $package_name already installed"
        return 0
    fi
    
    # Install package
    case "$package_type" in
        "formula")
            if brew install "$package_name"; then
                log "INFO" "✅ Successfully installed $package_name"
            else
                log "ERROR" "❌ Failed to install $package_name"
                return 1
            fi
            ;;
        "cask")
            if brew install --cask "$package_name"; then
                log "INFO" "✅ Successfully installed cask $package_name"
            else
                log "ERROR" "❌ Failed to install cask $package_name"
                return 1
            fi
            ;;
        *)
            log "ERROR" "Unknown package type: $package_type"
            return 1
            ;;
    esac
}

# Package existence checker
is_package_installed() {
    local package_name="$1"
    local package_type="${2:-formula}"
    
    case "$package_type" in
        "formula")
            brew list --formula | grep -q "^$package_name$"
            ;;
        "cask")
            brew list --cask | grep -q "^$package_name$"
            ;;
    esac
}

# Batch package installer (Strategy Pattern)
install_package_category() {
    local category="$1"
    
    log "INFO" "🎯 Installing $category packages"
    
    # Install formulas
    if [[ -n "${BREW_PACKAGES[$category]}" ]]; then
        local packages="${BREW_PACKAGES[$category]}"
        for package in $packages; do
            install_package "$package" "formula"
        done
    fi
    
    # Install casks
    if [[ -n "${BREW_CASKS[$category]}" ]]; then
        local casks="${BREW_CASKS[$category]}"
        for cask in $casks; do
            install_package "$cask" "cask"
        done
    fi
    
    log "INFO" "✅ $category packages installation complete"
}

# Service management (Command Pattern)
manage_brew_service() {
    local action="$1"
    local service_name="$2"
    
    log "INFO" "🔧 ${action^}ing service: $service_name"
    
    case "$action" in
        "start")
            if brew services start "$service_name"; then
                log "INFO" "✅ Service $service_name started"
            else
                log "ERROR" "❌ Failed to start service $service_name"
                return 1
            fi
            ;;
        "stop")
            if brew services stop "$service_name"; then
                log "INFO" "✅ Service $service_name stopped"
            else
                log "ERROR" "❌ Failed to stop service $service_name"
                return 1
            fi
            ;;
        "restart")
            if brew services restart "$service_name"; then
                log "INFO" "✅ Service $service_name restarted"
            else
                log "ERROR" "❌ Failed to restart service $service_name"
                return 1
            fi
            ;;
        "status")
            brew services list | grep "$service_name"
            ;;
        *)
            log "ERROR" "Unknown service action: $action"
            return 1
            ;;
    esac
}

# Development environment setup
setup_development_environment() {
    log "INFO" "🛠️ Setting up development environment"
    
    validate_homebrew
    init_package_definitions
    
    # Install development tools
    install_package_category "development"
    
    # Install CI/CD tools
    install_package_category "cicd"
    
    # Configure Git if not configured
    setup_git_config
    
    # Setup Node.js environment
    setup_nodejs_environment
    
    log "INFO" "✅ Development environment setup complete"
}

# Git configuration setup
setup_git_config() {
    if ! git config --global user.name > /dev/null 2>&1; then
        log "INFO" "⚙️ Configuring Git"
        
        read -p "Enter your Git username: " git_username
        read -p "Enter your Git email: " git_email
        
        git config --global user.name "$git_username"
        git config --global user.email "$git_email"
        git config --global init.defaultBranch main
        
        log "INFO" "✅ Git configured"
    else
        log "INFO" "✅ Git already configured"
    fi
}

# Node.js environment setup
setup_nodejs_environment() {
    log "INFO" "🟢 Setting up Node.js environment"
    
    # Check Node.js version
    if ! node --version | grep -E "v1[89]|v[2-9][0-9]" > /dev/null; then
        log "WARN" "Node.js version may be outdated"
        
        # Install latest LTS Node.js
        if brew install node; then
            log "INFO" "✅ Node.js updated"
        fi
    fi
    
    # Install global npm packages
    local global_packages=("npm@latest" "vercel" "pm2" "nodemon" "typescript")
    
    for package in "${global_packages[@]}"; do
        if npm list -g "$package" > /dev/null 2>&1; then
            log "INFO" "✅ $package already installed globally"
        else
            log "INFO" "📦 Installing global package: $package"
            npm install -g "$package"
        fi
    done
    
    log "INFO" "✅ Node.js environment ready"
}

# CI/CD environment setup
setup_cicd_environment() {
    log "INFO" "🔄 Setting up CI/CD environment"
    
    validate_homebrew
    init_package_definitions
    
    # Install CI/CD tools
    install_package_category "cicd"
    
    # Configure GitHub CLI
    if command -v gh &> /dev/null && ! gh auth status &> /dev/null; then
        log "INFO" "🔐 Configuring GitHub CLI"
        echo "Please run: gh auth login"
    fi
    
    # Configure Docker
    if command -v docker &> /dev/null; then
        log "INFO" "🐳 Starting Docker service"
        manage_brew_service "start" "docker" || true
    fi
    
    log "INFO" "✅ CI/CD environment setup complete"
}

# System maintenance
run_homebrew_maintenance() {
    log "INFO" "🧹 Running Homebrew maintenance"
    
    # Update package lists
    log "INFO" "📋 Updating package lists"
    brew update
    
    # Upgrade installed packages
    log "INFO" "⬆️ Upgrading installed packages"
    brew upgrade
    
    # Clean up old versions
    log "INFO" "🗑️ Cleaning up old versions"
    brew cleanup
    
    # Check system
    log "INFO" "🔍 Running system check"
    brew doctor
    
    # Show statistics
    log "INFO" "📊 Homebrew statistics"
    echo "Installed formulas: $(brew list --formula | wc -l)"
    echo "Installed casks: $(brew list --cask | wc -l)"
    echo "Running services: $(brew services list | grep started | wc -l)"
    
    log "INFO" "✅ Homebrew maintenance complete"
}

# Package search and info
search_package() {
    local search_term="$1"
    
    log "INFO" "🔍 Searching for packages matching: $search_term"
    
    echo "Formulas:"
    brew search --formula "$search_term"
    
    echo
    echo "Casks:"
    brew search --cask "$search_term"
}

# Package information display
show_package_info() {
    local package_name="$1"
    local package_type="${2:-formula}"
    
    case "$package_type" in
        "formula")
            brew info "$package_name"
            ;;
        "cask")
            brew info --cask "$package_name"
            ;;
    esac
}

# Environment status report
show_environment_status() {
    log "INFO" "📊 Environment Status Report"
    
    echo
    echo "=== System Information ==="
    echo "macOS Version: $(sw_vers -productVersion)"
    echo "Architecture: $(uname -m)"
    echo "Homebrew Version: $(brew --version | head -n1)"
    
    echo
    echo "=== Development Tools ==="
    command -v node && echo "Node.js: $(node --version)" || echo "Node.js: Not installed"
    command -v npm && echo "npm: $(npm --version)" || echo "npm: Not installed"
    command -v git && echo "Git: $(git --version)" || echo "Git: Not installed"
    command -v docker && echo "Docker: $(docker --version)" || echo "Docker: Not installed"
    
    echo
    echo "=== Package Counts ==="
    echo "Installed formulas: $(brew list --formula 2>/dev/null | wc -l)"
    echo "Installed casks: $(brew list --cask 2>/dev/null | wc -l)"
    
    echo
    echo "=== Running Services ==="
    brew services list | grep started || echo "No services running"
}

# Main function dispatcher
run_homebrew_command() {
    local command="$1"
    shift
    local args=("$@")
    
    init_package_definitions
    
    case "$command" in
        "install")
            install_package "${args[0]}" "${args[1]:-formula}"
            ;;
        "category")
            install_package_category "${args[0]}"
            ;;
        "service")
            manage_brew_service "${args[0]}" "${args[1]}"
            ;;
        "setup-dev")
            setup_development_environment
            ;;
        "setup-cicd")
            setup_cicd_environment
            ;;
        "maintenance")
            run_homebrew_maintenance
            ;;
        "search")
            search_package "${args[0]}"
            ;;
        "info")
            show_package_info "${args[0]}" "${args[1]:-formula}"
            ;;
        "status")
            show_environment_status
            ;;
        *)
            log "ERROR" "Unknown Homebrew command: $command"
            return 1
            ;;
    esac
}

# Export functions for external use
export -f validate_homebrew
export -f install_package
export -f install_package_category
export -f manage_brew_service
export -f setup_development_environment
export -f setup_cicd_environment
export -f run_homebrew_maintenance
export -f run_homebrew_command