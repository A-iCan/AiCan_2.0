#!/bin/bash
#
# guard-github-integration.sh
#
# GitHub Integration Preflight Guard
# Framework: SOP v25.2 + F²S² (Fast, Safe, Simple, Scalable)
# Authority: GitHub Integration Best Practices (2025-11-18)
#
# Purpose: Validate GitHub integration prerequisites before executing workflows
#
# Exit Codes:
#   0 - All checks passed
#   1 - Critical check failed (gh CLI not installed/authenticated)
#   2 - Warning (optional dependency missing)
#
# Usage:
#   ./scripts/guard-github-integration.sh
#   ./scripts/guard-github-integration.sh --strict   # Fail on warnings
#   ./scripts/guard-github-integration.sh --diagnostic  # Detailed report
#

set -euo pipefail

# ==============================================
# § 1. Configuration
# ==============================================

SCRIPT_NAME="guard-github-integration.sh"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
STRICT_MODE=false
DIAGNOSTIC_MODE=false

# Colors (for terminal output)
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ==============================================
# § 2. Logging Functions
# ==============================================

log_info() {
    echo -e "${BLUE}ℹ️  [INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}✅ [PASS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}⚠️  [WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}❌ [FAIL]${NC} $1"
}

# ==============================================
# § 3. Check Functions
# ==============================================

check_gh_cli_installed() {
    log_info "Checking GitHub CLI (gh) installation..."

    if command -v gh &> /dev/null; then
        GH_VERSION=$(gh --version | head -n1)
        log_success "GitHub CLI installed: $GH_VERSION"
        return 0
    else
        log_error "GitHub CLI not installed"
        echo ""
        echo "📦 Install GitHub CLI:"
        echo "   macOS:   brew install gh"
        echo "   Ubuntu:  sudo apt install gh"
        echo "   Fedora:  sudo dnf install gh"
        echo "   Docker:  RUN apt-get update && apt-get install -y gh"
        echo ""
        echo "   Docs: https://cli.github.com"
        echo ""
        return 1
    fi
}

check_gh_authenticated() {
    log_info "Checking GitHub CLI authentication..."

    if gh auth status &> /dev/null; then
        GH_USER=$(gh auth status 2>&1 | grep "Logged in to github.com as" | awk '{print $NF}' || echo "unknown")
        log_success "GitHub CLI authenticated as: $GH_USER"
        return 0
    else
        log_error "GitHub CLI not authenticated"
        echo ""
        echo "🔑 Authenticate GitHub CLI:"
        echo "   gh auth login"
        echo "   (Follow interactive prompts)"
        echo ""
        return 1
    fi
}

check_github_token() {
    log_info "Checking GITHUB_TOKEN environment variable..."

    if [ -z "${GITHUB_TOKEN:-}" ]; then
        log_warning "GITHUB_TOKEN not set (optional for API fallback)"
        echo "   Set: export GITHUB_TOKEN=ghp_your_token_here"
        echo ""
        return 2
    fi

    # Validate token format
    if [[ "$GITHUB_TOKEN" =~ ^(ghp_|github_pat_|ghu_|ghs_|gho_) ]]; then
        TOKEN_PREFIX="${GITHUB_TOKEN:0:10}"
        log_success "GITHUB_TOKEN configured ($TOKEN_PREFIX***)"
        return 0
    else
        log_warning "GITHUB_TOKEN has invalid format (should start with ghp_, github_pat_, etc.)"
        echo ""
        return 2
    fi
}

check_network_connectivity() {
    log_info "Checking network connectivity to GitHub API..."

    if command -v curl &> /dev/null; then
        if curl -s --max-time 5 https://api.github.com > /dev/null; then
            log_success "GitHub API reachable"
            return 0
        else
            log_error "Cannot reach GitHub API (network issue?)"
            echo "   Check internet connection and firewall settings"
            echo ""
            return 1
        fi
    else
        log_warning "curl not available (cannot check network)"
        echo "   Install: sudo apt install curl"
        echo ""
        return 2
    fi
}

check_python_dependencies() {
    log_info "Checking Python dependencies..."

    MISSING_DEPS=()

    if ! python3 -c "import requests" 2>/dev/null; then
        MISSING_DEPS+=("requests")
    fi

    if ! python3 -c "import github" 2>/dev/null; then
        MISSING_DEPS+=("PyGithub")
    fi

    if [ ${#MISSING_DEPS[@]} -eq 0 ]; then
        log_success "All Python dependencies available"
        return 0
    else
        log_warning "Optional Python dependencies missing: ${MISSING_DEPS[*]}"
        echo "   Install: pip install ${MISSING_DEPS[*]}"
        echo "   (Required for API fallback when gh CLI fails)"
        echo ""
        return 2
    fi
}

check_git_repository() {
    log_info "Checking Git repository..."

    if git rev-parse --git-dir > /dev/null 2>&1; then
        GIT_BRANCH=$(git branch --show-current 2>/dev/null || echo "unknown")
        log_success "Git repository detected (branch: $GIT_BRANCH)"
        return 0
    else
        log_warning "Not in a Git repository"
        echo ""
        return 2
    fi
}

check_repo_env_vars() {
    log_info "Checking repository environment variables..."

    if [ -n "${GITHUB_REPO_OWNER:-}" ] && [ -n "${GITHUB_REPO_NAME:-}" ]; then
        log_success "Repository configured: $GITHUB_REPO_OWNER/$GITHUB_REPO_NAME"
        return 0
    else
        log_warning "GITHUB_REPO_OWNER and GITHUB_REPO_NAME not set"
        echo "   Set: export GITHUB_REPO_OWNER=your-org"
        echo "        export GITHUB_REPO_NAME=your-repo"
        echo "   (Required for REST API fallback)"
        echo ""
        return 2
    fi
}

# ==============================================
# § 4. Diagnostic Report
# ==============================================

generate_diagnostic_report() {
    echo ""
    echo "═══════════════════════════════════════════════════════════════════"
    echo "  GitHub Integration Diagnostic Report"
    echo "═══════════════════════════════════════════════════════════════════"
    echo "Timestamp: $TIMESTAMP"
    echo ""
    echo "## System Information"
    echo "  OS:       $(uname -s) $(uname -r)"
    echo "  Hostname: $(hostname)"
    echo "  User:     $(whoami)"
    echo "  Shell:    $SHELL"
    echo "  PWD:      $(pwd)"
    echo ""

    echo "## GitHub CLI"
    if command -v gh &> /dev/null; then
        echo "  Installed: ✅ $(gh --version | head -n1)"
        if gh auth status &> /dev/null; then
            echo "  Auth:      ✅ $(gh auth status 2>&1 | grep 'Logged in' || echo 'Unknown')"
        else
            echo "  Auth:      ❌ Not authenticated"
        fi
    else
        echo "  Installed: ❌ Not found"
    fi
    echo ""

    echo "## Environment Variables"
    echo "  GITHUB_TOKEN:      ${GITHUB_TOKEN:+✅ Set ($( echo ${GITHUB_TOKEN:0:10}***))}"
    echo "  GITHUB_TOKEN:      ${GITHUB_TOKEN:-❌ Not set}"
    echo "  GITHUB_REPO_OWNER: ${GITHUB_REPO_OWNER:-❌ Not set}"
    echo "  GITHUB_REPO_NAME:  ${GITHUB_REPO_NAME:-❌ Not set}"
    echo ""

    echo "## Network Connectivity"
    if command -v curl &> /dev/null; then
        if curl -s --max-time 5 https://api.github.com > /dev/null; then
            echo "  GitHub API: ✅ Reachable"
        else
            echo "  GitHub API: ❌ Not reachable"
        fi
    else
        echo "  GitHub API: ⚠️  curl not available"
    fi
    echo ""

    echo "## Python Dependencies"
    if command -v python3 &> /dev/null; then
        echo "  Python:    ✅ $(python3 --version)"

        if python3 -c "import requests" 2>/dev/null; then
            REQUESTS_VER=$(python3 -c "import requests; print(requests.__version__)" 2>/dev/null || echo "unknown")
            echo "  requests:  ✅ $REQUESTS_VER"
        else
            echo "  requests:  ❌ Not installed"
        fi

        if python3 -c "import github" 2>/dev/null; then
            PYGITHUB_VER=$(python3 -c "import github; print(github.__version__)" 2>/dev/null || echo "unknown")
            echo "  PyGithub:  ✅ $PYGITHUB_VER"
        else
            echo "  PyGithub:  ❌ Not installed"
        fi
    else
        echo "  Python:    ❌ Not found"
    fi
    echo ""

    echo "## Git Repository"
    if git rev-parse --git-dir > /dev/null 2>&1; then
        echo "  Type:      ✅ Git repository"
        echo "  Branch:    $(git branch --show-current 2>/dev/null || echo 'unknown')"
        echo "  Remote:    $(git remote get-url origin 2>/dev/null || echo 'not configured')"
    else
        echo "  Type:      ❌ Not a Git repository"
    fi
    echo ""

    echo "═══════════════════════════════════════════════════════════════════"
    echo ""
}

# ==============================================
# § 5. Main Execution
# ==============================================

main() {
    # Parse arguments
    for arg in "$@"; do
        case $arg in
            --strict)
                STRICT_MODE=true
                ;;
            --diagnostic)
                DIAGNOSTIC_MODE=true
                ;;
            --help|-h)
                echo "Usage: $SCRIPT_NAME [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --strict       Fail on warnings (default: fail only on critical errors)"
                echo "  --diagnostic   Generate detailed diagnostic report"
                echo "  --help, -h     Show this help message"
                echo ""
                exit 0
                ;;
        esac
    done

    # Print header
    echo ""
    echo "🔒 GitHub Integration Preflight Check"
    echo "───────────────────────────────────────────────────────────────────"
    echo ""

    # Diagnostic mode
    if [ "$DIAGNOSTIC_MODE" = true ]; then
        generate_diagnostic_report
        exit 0
    fi

    # Run checks
    CRITICAL_FAILURES=0
    WARNINGS=0

    check_gh_cli_installed || CRITICAL_FAILURES=$((CRITICAL_FAILURES + 1))
    check_gh_authenticated || CRITICAL_FAILURES=$((CRITICAL_FAILURES + 1))
    check_network_connectivity || CRITICAL_FAILURES=$((CRITICAL_FAILURES + 1))
    check_git_repository || WARNINGS=$((WARNINGS + 1))

    check_github_token || WARNINGS=$((WARNINGS + 1))
    check_repo_env_vars || WARNINGS=$((WARNINGS + 1))
    check_python_dependencies || WARNINGS=$((WARNINGS + 1))

    echo "───────────────────────────────────────────────────────────────────"

    # Final verdict
    if [ $CRITICAL_FAILURES -gt 0 ]; then
        echo ""
        log_error "Preflight checks failed ($CRITICAL_FAILURES critical failures)"
        echo ""
        echo "💡 Tip: Run with --diagnostic for detailed environment info"
        echo ""
        exit 1
    elif [ $WARNINGS -gt 0 ]; then
        if [ "$STRICT_MODE" = true ]; then
            echo ""
            log_error "Preflight checks failed in strict mode ($WARNINGS warnings)"
            echo ""
            exit 1
        else
            echo ""
            log_success "Preflight checks passed with warnings ($WARNINGS warnings)"
            echo ""
            exit 0
        fi
    else
        echo ""
        log_success "All preflight checks passed ✅"
        echo ""
        exit 0
    fi
}

# ==============================================
# Execute
# ==============================================

main "$@"
