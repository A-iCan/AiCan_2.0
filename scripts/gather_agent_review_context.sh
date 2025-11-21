#!/usr/bin/env bash
# Safe Agent Review context gathering wrapper
# Prevents errors like: "fatal: 'aicanfly/.git' not recognized as a git repository"
#
# Usage:
#   gather_agent_review_context.sh [--base REVISION] [--paths PATH1 PATH2 ...]
#
# This wrapper:
#   1. Filters problematic paths (.git directories, etc.)
#   2. Calls git_context_gatherer.py with safe paths
#   3. Provides helpful error messages

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Source the filter utility if it exists
if [ -f "$SCRIPT_DIR/filter_git_paths_safe.py" ]; then
    FILTER_SCRIPT="$SCRIPT_DIR/filter_git_paths_safe.py"
else
    echo "Warning: filter_git_paths_safe.py not found" >&2
    FILTER_SCRIPT=""
fi

# Parse arguments
BASE_REVISION="HEAD"
PATHS=()
CWD=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --base)
            BASE_REVISION="$2"
            shift 2
            ;;
        --paths)
            shift
            while [[ $# -gt 0 ]] && [[ ! "$1" =~ ^-- ]]; do
                PATHS+=("$1")
                shift
            done
            ;;
        --cwd)
            CWD="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

# Filter paths if filter script exists
SAFE_PATHS=()
if [ "${#PATHS[@]}" -gt 0 ] && [ -n "$FILTER_SCRIPT" ]; then
    # Filter problematic paths
    while IFS= read -r path; do
        if [ -n "$path" ]; then
            SAFE_PATHS+=("$path")
        fi
    done < <(printf '%s\n' "${PATHS[@]}" | python3 "$FILTER_SCRIPT")
else
    # Manual filtering as fallback
    for path in "${PATHS[@]}"; do
        # Reject paths containing .git
        if [[ "$path" =~ /\.git ]] || [[ "$path" =~ /\.git/ ]] || [[ "$path" == .git ]] || [[ "$path" =~ /\.git$ ]]; then
            echo "Warning: Filtered problematic path: $path" >&2
            continue
        fi
        SAFE_PATHS+=("$path")
    done
fi

# Call Python gatherer
cd "$ROOT_DIR" || exit 1

if [ -n "$CWD" ]; then
    export CWD_PATH="$CWD"
    python3 "$SCRIPT_DIR/git_context_gatherer.py" \
        --base "$BASE_REVISION" \
        --paths "${SAFE_PATHS[@]}" \
        --cwd "$CWD"
else
    python3 "$SCRIPT_DIR/git_context_gatherer.py" \
        --base "$BASE_REVISION" \
        --paths "${SAFE_PATHS[@]}"
fi

