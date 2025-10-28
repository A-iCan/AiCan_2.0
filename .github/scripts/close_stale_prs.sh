#!/usr/bin/env bash
#
# close_stale_prs.sh - Safe automated cleanup of stale SVC/test PRs
#
# This script implements a two-step flow:
#   1. Label: Create/verify "stale-pr" label exists
#   2. Backup: Create backup branch refs/heads/backup/pr-<number>-<title-slug> on origin
#   3. Close: Add label to PR and close it
#
# Usage:
#   close_stale_prs.sh [OPTIONS]
#
# Options:
#   --dry-run           Show what would be done without making changes
#   --pr-range START:END  Close PRs in numeric range (e.g., 1:10)
#   --label LABEL       Close PRs with specific label (e.g., "test-pr")
#   --age-days DAYS     Close PRs older than DAYS (requires --label)
#   --help              Show this help message
#
# Environment Variables:
#   GITHUB_TOKEN        Required: GitHub token with repo and PR permissions
#   GITHUB_REPOSITORY   Required: Repository in format owner/repo
#
# Exit Codes:
#   0 - Success
#   1 - Invalid arguments or missing required environment
#   2 - GitHub API error
#
set -euo pipefail

# Default values
DRY_RUN=false
PR_RANGE=""
FILTER_LABEL=""
AGE_DAYS=""
STALE_LABEL="stale-pr"
GITHUB_API="https://api.github.com"

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}ℹ${NC} $*"
}

log_success() {
    echo -e "${GREEN}✓${NC} $*"
}

log_warning() {
    echo -e "${YELLOW}⚠${NC} $*"
}

log_error() {
    echo -e "${RED}✗${NC} $*" >&2
}

show_help() {
    sed -n '2,/^$/p' "$0" | sed 's/^# \?//'
    exit 0
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --pr-range)
            PR_RANGE="$2"
            shift 2
            ;;
        --label)
            FILTER_LABEL="$2"
            shift 2
            ;;
        --age-days)
            AGE_DAYS="$2"
            shift 2
            ;;
        --help)
            show_help
            ;;
        *)
            log_error "Unknown option: $1"
            echo "Run with --help for usage information"
            exit 1
            ;;
    esac
done

# Validate required environment
if [[ -z "${GITHUB_TOKEN:-}" ]]; then
    log_error "GITHUB_TOKEN environment variable is required"
    exit 1
fi

if [[ -z "${GITHUB_REPOSITORY:-}" ]]; then
    log_error "GITHUB_REPOSITORY environment variable is required (format: owner/repo)"
    exit 1
fi

# Validate arguments
if [[ -n "$AGE_DAYS" && -z "$FILTER_LABEL" ]]; then
    log_error "--age-days requires --label to be specified"
    exit 1
fi

if [[ -z "$PR_RANGE" && -z "$FILTER_LABEL" ]]; then
    log_error "Either --pr-range or --label must be specified"
    exit 1
fi

# Parse repository
IFS='/' read -r REPO_OWNER REPO_NAME <<< "$GITHUB_REPOSITORY"

# GitHub API headers
AUTH_HEADER="Authorization: token $GITHUB_TOKEN"
ACCEPT_HEADER="Accept: application/vnd.github+json"

log_info "Starting stale PR cleanup for $GITHUB_REPOSITORY"
if [[ "$DRY_RUN" == "true" ]]; then
    log_warning "DRY RUN MODE - No changes will be made"
fi

# Step 1: Ensure stale label exists
ensure_label() {
    local label_name="$1"
    local label_color="cccccc"
    local label_description="Stale PR marked for cleanup"
    
    log_info "Checking if label '$label_name' exists..."
    
    if curl -sf -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
        "$GITHUB_API/repos/$GITHUB_REPOSITORY/labels/$label_name" > /dev/null 2>&1; then
        log_success "Label '$label_name' already exists"
        return 0
    fi
    
    log_info "Creating label '$label_name'..."
    if [[ "$DRY_RUN" == "true" ]]; then
        log_warning "[DRY-RUN] Would create label: $label_name"
        return 0
    fi
    
    if curl -sf -X POST -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
        -d "{\"name\":\"$label_name\",\"color\":\"$label_color\",\"description\":\"$label_description\"}" \
        "$GITHUB_API/repos/$GITHUB_REPOSITORY/labels" > /dev/null; then
        log_success "Created label '$label_name'"
    else
        log_error "Failed to create label '$label_name'"
        return 2
    fi
}

# Get list of PRs to process
get_prs_list() {
    local prs_json
    
    if [[ -n "$PR_RANGE" ]]; then
        # Range mode: PR_RANGE format is START:END
        IFS=':' read -r START_PR END_PR <<< "$PR_RANGE"
        log_info "Fetching PRs in range $START_PR to $END_PR..."
        
        local pr_numbers=()
        for pr_num in $(seq "$START_PR" "$END_PR"); do
            # Check if PR exists
            if curl -sf -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
                "$GITHUB_API/repos/$GITHUB_REPOSITORY/pulls/$pr_num" > /dev/null 2>&1; then
                pr_numbers+=("$pr_num")
            fi
        done
        
        printf '%s\n' "${pr_numbers[@]}"
    else
        # Label mode: fetch all open PRs with the label
        log_info "Fetching PRs with label '$FILTER_LABEL'..."
        
        prs_json=$(curl -sf -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
            "$GITHUB_API/repos/$GITHUB_REPOSITORY/issues?labels=$FILTER_LABEL&state=open&per_page=100")
        
        # Filter by age if specified
        if [[ -n "$AGE_DAYS" ]]; then
            local cutoff_date
            cutoff_date=$(date -u -d "$AGE_DAYS days ago" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || \
                         date -u -v-"${AGE_DAYS}d" +%Y-%m-%dT%H:%M:%SZ)
            log_info "Filtering PRs older than $cutoff_date..."
            
            echo "$prs_json" | jq -r \
                --arg cutoff "$cutoff_date" \
                '.[] | select(.pull_request != null and .created_at < $cutoff) | .number'
        else
            echo "$prs_json" | jq -r '.[] | select(.pull_request != null) | .number'
        fi
    fi
}

# Create backup branch for a PR
backup_pr_branch() {
    local pr_number="$1"
    local pr_data
    
    log_info "Fetching PR #$pr_number details..."
    pr_data=$(curl -sf -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
        "$GITHUB_API/repos/$GITHUB_REPOSITORY/pulls/$pr_number")
    
    if [[ -z "$pr_data" ]]; then
        log_error "Failed to fetch PR #$pr_number"
        return 2
    fi
    
    local pr_title pr_head_ref pr_head_sha pr_state
    pr_title=$(echo "$pr_data" | jq -r '.title')
    pr_head_ref=$(echo "$pr_data" | jq -r '.head.ref')
    pr_head_sha=$(echo "$pr_data" | jq -r '.head.sha')
    pr_state=$(echo "$pr_data" | jq -r '.state')
    
    if [[ "$pr_state" != "open" ]]; then
        log_warning "PR #$pr_number is already $pr_state, skipping"
        return 0
    fi
    
    # Create safe backup branch name
    local title_slug
    title_slug=$(echo "$pr_title" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g' | sed 's/--*/-/g' | cut -c1-50)
    local backup_branch="backup/pr-${pr_number}-${title_slug}"
    
    log_info "PR #$pr_number: '$pr_title'"
    log_info "  Head ref: $pr_head_ref"
    log_info "  Head SHA: $pr_head_sha"
    log_info "  Backup branch: $backup_branch"
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_warning "[DRY-RUN] Would create backup branch: $backup_branch at $pr_head_sha"
    else
        # Create backup branch via GitHub API
        log_info "Creating backup branch on remote..."
        if curl -sf -X POST -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
            -d "{\"ref\":\"refs/heads/$backup_branch\",\"sha\":\"$pr_head_sha\"}" \
            "$GITHUB_API/repos/$GITHUB_REPOSITORY/git/refs" > /dev/null; then
            log_success "Created backup branch: $backup_branch"
        else
            # Branch might already exist - verify it points to the same SHA
            local existing_sha
            existing_sha=$(curl -sf -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
                "$GITHUB_API/repos/$GITHUB_REPOSITORY/git/refs/heads/$backup_branch" | jq -r '.object.sha' || echo "")
            
            if [[ "$existing_sha" == "$pr_head_sha" ]]; then
                log_success "Backup branch already exists with correct SHA: $backup_branch"
            else
                log_warning "Backup branch exists but with different SHA. Skipping PR #$pr_number"
                return 1
            fi
        fi
    fi
    
    echo "$pr_number"
}

# Add label and close PR
close_pr() {
    local pr_number="$1"
    
    log_info "Adding label '$STALE_LABEL' to PR #$pr_number..."
    if [[ "$DRY_RUN" == "true" ]]; then
        log_warning "[DRY-RUN] Would add label '$STALE_LABEL' to PR #$pr_number"
        log_warning "[DRY-RUN] Would close PR #$pr_number"
    else
        # Add label
        if curl -sf -X POST -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
            -d "{\"labels\":[\"$STALE_LABEL\"]}" \
            "$GITHUB_API/repos/$GITHUB_REPOSITORY/issues/$pr_number/labels" > /dev/null; then
            log_success "Added label to PR #$pr_number"
        else
            log_error "Failed to add label to PR #$pr_number"
            return 2
        fi
        
        # Close PR
        log_info "Closing PR #$pr_number..."
        if curl -sf -X PATCH -H "$AUTH_HEADER" -H "$ACCEPT_HEADER" \
            -d '{"state":"closed"}' \
            "$GITHUB_API/repos/$GITHUB_REPOSITORY/pulls/$pr_number" > /dev/null; then
            log_success "Closed PR #$pr_number"
        else
            log_error "Failed to close PR #$pr_number"
            return 2
        fi
    fi
}

# Main execution
main() {
    # Ensure label exists
    ensure_label "$STALE_LABEL"
    
    # Get list of PRs to process
    log_info "Building list of PRs to process..."
    mapfile -t pr_list < <(get_prs_list)
    
    if [[ ${#pr_list[@]} -eq 0 ]]; then
        log_warning "No PRs found matching criteria"
        return 0
    fi
    
    log_info "Found ${#pr_list[@]} PR(s) to process"
    
    local success_count=0
    local skip_count=0
    local error_count=0
    
    for pr_num in "${pr_list[@]}"; do
        echo ""
        log_info "Processing PR #$pr_num..."
        
        # Create backup
        if backup_pr_branch "$pr_num"; then
            # Close PR
            if close_pr "$pr_num"; then
                ((success_count++))
            else
                log_error "Failed to close PR #$pr_num"
                ((error_count++))
            fi
        else
            log_warning "Skipped PR #$pr_num (backup failed or already closed)"
            ((skip_count++))
        fi
    done
    
    echo ""
    log_info "========================================="
    log_info "Summary:"
    log_success "  Successfully processed: $success_count"
    if [[ $skip_count -gt 0 ]]; then
        log_warning "  Skipped: $skip_count"
    fi
    if [[ $error_count -gt 0 ]]; then
        log_error "  Errors: $error_count"
    fi
    log_info "========================================="
    
    if [[ $error_count -gt 0 ]]; then
        return 2
    fi
}

main "$@"
