#!/usr/bin/env bash
# git_diff_safe.sh - Safe git diff wrapper with guards against common errors
# Prevents: "fatal: 'path/.git' not recognized as a git repository"
# Usage: git_diff_safe.sh [git diff args...]

set -euo pipefail

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging
log_error() { echo -e "${RED}❌ ERROR:${NC} $*" >&2; }
log_warn() { echo -e "${YELLOW}⚠️  WARN:${NC} $*" >&2; }
log_info() { echo -e "${GREEN}ℹ️  INFO:${NC} $*" >&2; }

# Guard 1: Check if we're in a git repository
if ! git rev-parse --git-dir >/dev/null 2>&1; then
    log_error "Not in a git repository"
    exit 128
fi

# Guard 2: Validate arguments - detect problematic patterns
PROBLEMATIC_PATTERNS=(
    "/\.git$"           # Paths ending in .git
    "^.*/\.git/"        # Paths containing .git/
    "^\.git$"           # Just .git
)

# Extract paths from arguments (after -- separator or as positional args)
ARGS=("$@")
PATHS=()
IN_DOUBLE_DASH=false

for i in "${!ARGS[@]}"; do
    arg="${ARGS[$i]}"
    
    # Track if we've seen -- separator
    if [[ "$arg" == "--" ]]; then
        IN_DOUBLE_DASH=true
        continue
    fi
    
    # After --, all remaining args are paths
    if [[ "$IN_DOUBLE_DASH" == true ]]; then
        PATHS+=("$arg")
        continue
    fi
    
    # Before --, check if this looks like a path (not a flag)
    if [[ ! "$arg" =~ ^- ]]; then
        # Check if it's a revision (contains .. or ^) or a known git ref
        if [[ "$arg" =~ \.\.|^[^/]+\.\.|^\^ ]] || git rev-parse --verify "$arg" >/dev/null 2>&1; then
            continue  # It's a revision, not a path
        fi
        
        # Might be a path - validate it
        PATHS+=("$arg")
    fi
done

# Guard 3: Validate each path
for path in "${PATHS[@]}"; do
    # Check for problematic patterns
    for pattern in "${PROBLEMATIC_PATTERNS[@]}"; do
        if [[ "$path" =~ $pattern ]]; then
            log_error "Invalid path detected: '$path'"
            log_error "Paths ending in .git or containing .git/ are not valid git diff targets"
            log_info "Hint: Use 'git diff -- <path>' to explicitly separate paths from revisions"
            exit 128
        fi
    done
    
    # Guard 4: Check if path exists and is valid
    if [[ -n "$path" ]] && [[ ! "$path" =~ ^\.\./ ]] && [[ ! "$path" =~ ^/ ]]; then
        # Relative path - check if it exists
        if [[ ! -e "$path" ]] && [[ ! -d "$path" ]]; then
            # Check if it's tracked by git
            if ! git ls-files --error-unmatch "$path" >/dev/null 2>&1; then
                log_warn "Path '$path' does not exist and is not tracked by git"
                # Don't exit - git diff will handle this gracefully
            fi
        fi
        
        # Guard 5: Check if path is a submodule (common source of errors)
        if [[ -d "$path" ]] && [[ -f "$path/.git" ]] || [[ -d "$path/.git" ]]; then
            log_warn "Path '$path' appears to be a submodule or contains .git"
            log_info "Submodules should be diffed with 'git diff --submodule' or by their parent path"
        fi
    fi
done

# Guard 6: Ensure -- separator is used if paths are provided
if [[ ${#PATHS[@]} -gt 0 ]] && [[ "$IN_DOUBLE_DASH" != true ]]; then
    # Check if first path-like arg could be confused with a revision
    FIRST_PATH="${PATHS[0]}"
    if [[ -n "$FIRST_PATH" ]] && ! git rev-parse --verify "$FIRST_PATH" >/dev/null 2>&1; then
        # Not a valid revision, but we don't have -- separator
        # This is OK - git diff can handle it, but log a warning
        log_info "Consider using '--' separator: git diff [revisions] -- <paths>"
    fi
done

# Execute git diff with all original arguments
log_info "Executing: git diff ${ARGS[*]}"
if git diff "${ARGS[@]}"; then
    exit 0
else
    EXIT_CODE=$?
    log_error "git diff failed with exit code: $EXIT_CODE"
    
    # Guard 7: Provide helpful error messages for common issues
    if [[ $EXIT_CODE -eq 128 ]]; then
        log_error "Git error detected. Common causes:"
        log_error "  - Invalid revision or path"
        log_error "  - Submodule issues (use 'git submodule status' to check)"
        log_error "  - Path contains .git directory (not a valid diff target)"
        log_info "Try: git diff -- <path> (with explicit path separator)"
    fi
    
    exit $EXIT_CODE
fi

