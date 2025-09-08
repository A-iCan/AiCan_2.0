#!/bin/bash
# Enterprise-Grade Platform Conflict Prevention Script
# Following best practices from Google, AWS, Microsoft, Salesforce, and Keizu LTD

set -euo pipefail

PROJECT_ROOT="/Users/nguythe/AiCan_2.0"
PLATFORM_DIR="$PROJECT_ROOT/platform"
AICAN_PLATFORM_DIR="$PROJECT_ROOT/aican_platform"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if platform conflict exists
check_platform_conflict() {
    if [[ -d "$PLATFORM_DIR" && -f "$PLATFORM_DIR/__init__.py" ]]; then
        return 0  # Conflict exists
    fi
    return 1  # No conflict
}

# Function to resolve platform conflict
resolve_platform_conflict() {
    log_warn "Platform conflict detected. Resolving..."

    # Create backup with timestamp
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_dir="$PROJECT_ROOT/platform_backup_$timestamp"

    # Move conflicting directory to backup
    if [[ -d "$PLATFORM_DIR" ]]; then
        mv "$PLATFORM_DIR" "$backup_dir"
        log_info "Moved conflicting platform directory to $backup_dir"
    fi

    # Restore aican_platform if it exists
    if [[ -d "$AICAN_PLATFORM_DIR" ]]; then
        cp -r "$AICAN_PLATFORM_DIR" "$PLATFORM_DIR"
        # Remove the __init__.py to prevent conflicts
        if [[ -f "$PLATFORM_DIR/__init__.py" ]]; then
            rm "$PLATFORM_DIR/__init__.py"
            log_info "Removed conflicting __init__.py"
        fi
        log_info "Restored aican_platform content"
    fi

    return 0
}

# Function to test platform module
test_platform_module() {
    if python3 -c "import platform; print(platform.machine())" >/dev/null 2>&1; then
        log_info "✅ Standard library platform module works correctly"
        return 0
    else
        log_error "❌ Standard library platform module still has issues"
        return 1
    fi
}

# Function to test pre-commit
test_pre_commit() {
    if pre-commit --version >/dev/null 2>&1; then
        log_info "✅ Pre-commit works correctly"
        return 0
    else
        log_error "❌ Pre-commit still has issues"
        return 1
    fi
}

# Main function
main() {
    log_info "Starting platform conflict prevention..."

    # Check for conflicts
    if check_platform_conflict; then
        log_warn "Platform conflict detected"
        resolve_platform_conflict
    else
        log_info "No platform conflict detected"
    fi

    # Test the fix
    if test_platform_module; then
        if test_pre_commit; then
            log_info "✅ All systems working correctly!"
            echo "✅ Platform conflict resolved! Pre-commit should now work in GitHub Desktop."
            return 0
        else
            log_error "Pre-commit still has issues"
            return 1
        fi
    else
        log_error "Platform module still has issues"
        return 1
    fi
}

# Run main function
main "$@"
