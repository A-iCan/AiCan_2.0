#!/bin/bash
#
# Git Wrapper - Intercepts git commands to prevent aicanfly/.git errors
#
# This wrapper can be used as a git alias or PATH override to automatically
# filter problematic paths from git operations.
#
# Usage:
#   # As git alias
#   git config --global alias.safe '!f() { scripts/git_wrapper.sh "$@"; }; f'
#
#   # As PATH override (put in PATH before system git)
#   export PATH="$PWD/scripts:$PATH"
#   ln -s git_wrapper.sh scripts/git
#

set -euo pipefail

# Known problematic paths
PROBLEMATIC_PATHS=(
    "aicanfly/.git"
    "aicanfly"
    "devlab-sandbox/.git"
    "DevAge/archive/AiDP_repo_20251010"
)

# Filter problematic paths from arguments
filter_paths() {
    local filtered=()
    local in_paths=false
    
    for arg in "$@"; do
        # Check if we're past -- separator (in paths section)
        if [[ "$arg" == "--" ]]; then
            in_paths=true
            filtered+=("$arg")
            continue
        fi
        
        # If in paths section, validate each path
        if [[ "$in_paths" == "true" ]]; then
            local is_problematic=false
            for problematic in "${PROBLEMATIC_PATHS[@]}"; do
                if [[ "$arg" == "$problematic" ]] || [[ "$arg" == *"/$problematic"* ]]; then
                    echo "⚠️  Filtering problematic path: $arg" >&2
                    is_problematic=true
                    break
                fi
            done
            
            # Also check for .git in path
            if [[ "$arg" == *"/.git" ]] || [[ "$arg" == ".git" ]]; then
                echo "⚠️  Filtering .git path: $arg" >&2
                is_problematic=true
            fi
            
            if [[ "$is_problematic" != "true" ]]; then
                filtered+=("$arg")
            fi
        else
            filtered+=("$arg")
        fi
    done
    
    echo "${filtered[@]}"
}

# Main: Filter and execute
ORIGINAL_GIT="${GIT_BINARY:-git}"
FILTERED_ARGS=($(filter_paths "$@"))

# Execute git with filtered arguments
exec "$ORIGINAL_GIT" "${FILTERED_ARGS[@]}"

