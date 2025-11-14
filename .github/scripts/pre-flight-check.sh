#!/bin/bash
# Pre-Flight Verification Script for Agent Actions
# Purpose: Validate system state before executing directives
# Prevents false fixes based on stale intelligence or system conflation
#
# Usage: .github/scripts/pre-flight-check.sh [--directive "description"]
#
# Exit Codes:
#   0 - All checks passed, safe to proceed
#   1 - Critical failure, do not proceed
#   2 - Warnings present, review required

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
LOG_FILE="${REPO_ROOT}/.github/scripts/pre-flight-$(date +%Y%m%d-%H%M%S).log"

# Initialize counters
PASSED=0
FAILED=0
WARNINGS=0

# Directive context (optional)
DIRECTIVE="${1:-No directive specified}"

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1" | tee -a "$LOG_FILE"
    ((PASSED++))
}

log_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1" | tee -a "$LOG_FILE"
    ((WARNINGS++))
}

log_error() {
    echo -e "${RED}[✗]${NC} $1" | tee -a "$LOG_FILE"
    ((FAILED++))
}

log_section() {
    echo -e "\n${BLUE}═══════════════════════════════════════════════════${NC}" | tee -a "$LOG_FILE"
    echo -e "${BLUE}  $1${NC}" | tee -a "$LOG_FILE"
    echo -e "${BLUE}═══════════════════════════════════════════════════${NC}\n" | tee -a "$LOG_FILE"
}

# Start pre-flight check
log_section "PRE-FLIGHT VERIFICATION"
log_info "Timestamp: $TIMESTAMP"
log_info "Directive: $DIRECTIVE"
log_info "Repository: $REPO_ROOT"
log_info "Log: $LOG_FILE"

# CHECK 1: Git Repository State
log_section "CHECK 1: Git Repository State"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    log_success "Git repository detected"

    # Check current branch
    CURRENT_BRANCH=$(git branch --show-current)
    log_info "Current branch: $CURRENT_BRANCH"

    # Check for uncommitted changes
    if [[ -z $(git status --porcelain) ]]; then
        log_success "Working directory clean"
    else
        log_warning "Uncommitted changes detected:"
        git status --short | tee -a "$LOG_FILE"
    fi

    # Check if branch is up to date with remote (if remote exists)
    if git rev-parse --abbrev-ref --symbolic-full-name @{u} >/dev/null 2>&1; then
        UPSTREAM=$(git rev-parse --abbrev-ref --symbolic-full-name @{u})
        LOCAL=$(git rev-parse @)
        REMOTE=$(git rev-parse @{u})
        BASE=$(git merge-base @ @{u})

        if [ "$LOCAL" = "$REMOTE" ]; then
            log_success "Branch up to date with $UPSTREAM"
        elif [ "$LOCAL" = "$BASE" ]; then
            log_warning "Branch behind $UPSTREAM - consider pulling"
        elif [ "$REMOTE" = "$BASE" ]; then
            log_info "Branch ahead of $UPSTREAM - unpushed commits"
        else
            log_warning "Branch diverged from $UPSTREAM"
        fi
    else
        log_info "No upstream branch configured (OK for new branches)"
    fi

    # Show recent commits
    log_info "Recent commits (last 5):"
    git log --oneline -5 | tee -a "$LOG_FILE"

else
    log_error "Not a git repository"
fi

# CHECK 2: CI System Identification
log_section "CHECK 2: CI System Boundary Verification"

declare -A CI_SYSTEMS

# Detect GitHub Actions workflows
if [[ -d ".github/workflows" ]]; then
    WORKFLOW_COUNT=$(find .github/workflows -name "*.yml" -o -name "*.yaml" | wc -l)
    CI_SYSTEMS["GitHub Actions"]="$WORKFLOW_COUNT workflows"
    log_success "GitHub Actions detected: $WORKFLOW_COUNT workflows"

    # List key workflows
    log_info "Key workflows:"
    find .github/workflows -name "*.yml" -exec basename {} \; | head -5 | tee -a "$LOG_FILE"
fi

# Detect Cloud Build
if [[ -f "cloudbuild.yaml" ]]; then
    CI_SYSTEMS["Google Cloud Build"]="cloudbuild.yaml"
    log_success "Google Cloud Build detected: cloudbuild.yaml"

    # Analyze Cloud Build config
    if grep -q "gcr.io/cloud-builders/docker" cloudbuild.yaml; then
        log_info "Cloud Build type: Docker-based (Python/Container)"
    fi
    if grep -q "npm\|pnpm" cloudbuild.yaml; then
        log_info "Cloud Build uses: npm/pnpm"
    else
        log_info "Cloud Build uses: Docker (no npm/pnpm)"
    fi
fi

# Detect other CI systems
[[ -f ".travis.yml" ]] && CI_SYSTEMS["Travis CI"]=".travis.yml" && log_info "Travis CI detected"
[[ -f "circle.yml" || -f ".circleci/config.yml" ]] && CI_SYSTEMS["CircleCI"]="config.yml" && log_info "CircleCI detected"
[[ -f "azure-pipelines.yml" ]] && CI_SYSTEMS["Azure Pipelines"]="azure-pipelines.yml" && log_info "Azure Pipelines detected"

if [[ ${#CI_SYSTEMS[@]} -eq 0 ]]; then
    log_warning "No CI systems detected"
else
    log_success "Detected ${#CI_SYSTEMS[@]} CI system(s)"
fi

# CHECK 3: Recent PR/Merge Activity
log_section "CHECK 3: Recent Merge Activity (Intelligence Freshness)"

# Check if gh CLI is available
if command -v gh &> /dev/null; then
    # Check recent PRs
    log_info "Recent merged PRs (last 5):"
    if gh pr list --state merged --limit 5 --json number,title,mergedAt 2>/dev/null; then
        log_success "PR history retrieved"
    else
        log_warning "Unable to retrieve PR history (may need authentication)"
    fi
else
    log_warning "gh CLI not available - cannot verify recent PR activity"
fi

# Fallback: Check git log for merge commits
log_info "Recent merge commits (git log):"
git log --merges --oneline -5 | tee -a "$LOG_FILE"

# CHECK 4: CI Health Status
log_section "CHECK 4: CI Health Status"

# Check GitHub Actions status
if command -v gh &> /dev/null; then
    log_info "Recent workflow runs:"
    if gh run list --limit 5 --json conclusion,name,createdAt 2>/dev/null | head -20 | tee -a "$LOG_FILE"; then

        # Count failures
        FAILED_RUNS=$(gh run list --limit 10 --json conclusion 2>/dev/null | grep -c "failure" || echo "0")
        SUCCESS_RUNS=$(gh run list --limit 10 --json conclusion 2>/dev/null | grep -c "success" || echo "0")
        TOTAL_RUNS=$((FAILED_RUNS + SUCCESS_RUNS))

        if [[ $TOTAL_RUNS -gt 0 ]]; then
            FAILURE_RATE=$((FAILED_RUNS * 100 / TOTAL_RUNS))
            log_info "Failure rate: ${FAILURE_RATE}% ($FAILED_RUNS/$TOTAL_RUNS last 10 runs)"

            if [[ $FAILURE_RATE -gt 50 ]]; then
                log_error "CI failure rate >50% - investigate before proceeding"
            elif [[ $FAILURE_RATE -gt 20 ]]; then
                log_warning "CI failure rate >20% - review recent failures"
            else
                log_success "CI health: Good (${FAILURE_RATE}% failure rate)"
            fi
        fi
    else
        log_warning "Unable to retrieve workflow run status"
    fi
else
    log_warning "gh CLI not available - cannot check GitHub Actions status"
fi

# Check for Cloud Build health monitoring
if [[ -f ".github/workflows/monitor-cloud-build-health.yml" ]]; then
    log_success "Cloud Build health monitoring configured"
else
    log_warning "No Cloud Build health monitoring detected"
fi

# CHECK 5: Package Manager Detection
log_section "CHECK 5: Package Manager Configuration"

declare -A PACKAGE_MANAGERS

# Detect npm
if [[ -f "package.json" ]] || [[ -f "package-lock.json" ]]; then
    PACKAGE_MANAGERS["npm"]="detected"
    log_info "npm detected: package.json found"
fi

# Detect pnpm
if [[ -f "pnpm-lock.yaml" ]] || [[ -f "pnpm-workspace.yaml" ]]; then
    PACKAGE_MANAGERS["pnpm"]="detected"
    log_success "pnpm detected: pnpm-lock.yaml found"
fi

# Detect yarn
if [[ -f "yarn.lock" ]]; then
    PACKAGE_MANAGERS["yarn"]="detected"
    log_info "yarn detected: yarn.lock found"
fi

# Detect Python
if [[ -f "requirements.txt" ]] || [[ -f "pyproject.toml" ]] || [[ -f "setup.py" ]]; then
    PACKAGE_MANAGERS["pip/poetry"]="detected"
    log_success "Python detected: requirements.txt or pyproject.toml found"
fi

if [[ ${#PACKAGE_MANAGERS[@]} -eq 0 ]]; then
    log_warning "No package managers detected"
else
    log_success "Detected ${#PACKAGE_MANAGERS[@]} package manager(s)"
fi

# CHECK 6: Dockerfile Analysis
log_section "CHECK 6: Dockerfile Configuration"

DOCKERFILES=$(find . -maxdepth 2 -name "Dockerfile*" -type f 2>/dev/null)

if [[ -n "$DOCKERFILES" ]]; then
    log_success "Dockerfiles detected:"
    echo "$DOCKERFILES" | while read -r dockerfile; do
        log_info "  - $dockerfile"

        # Analyze base image
        BASE_IMAGE=$(grep "^FROM" "$dockerfile" | head -1 | awk '{print $2}')
        log_info "    Base: $BASE_IMAGE"

        # Check for npm/pnpm usage
        if grep -q "npm install\|pnpm install" "$dockerfile"; then
            log_info "    Uses: npm/pnpm"
        fi

        # Check for pip usage
        if grep -q "pip install" "$dockerfile"; then
            log_info "    Uses: pip (Python)"
        fi
    done
else
    log_info "No Dockerfiles in root or immediate subdirectories"
fi

# CHECK 7: Verify Claims Against Reality
log_section "CHECK 7: Claim Verification (Anti-Hallucination)"

# Parse directive for claims to verify
log_info "Analyzing directive for verifiable claims..."

# Common false claim patterns
if [[ "$DIRECTIVE" =~ "main branch".*(broken|fail) ]]; then
    log_info "Directive claims main branch is broken - verifying..."

    # Check if main branch exists and recent commits
    if git rev-parse --verify main >/dev/null 2>&1; then
        MAIN_LAST_COMMIT=$(git log main --oneline -1)
        log_info "Main branch last commit: $MAIN_LAST_COMMIT"

        # Check if main has recent successful merges
        RECENT_MERGES=$(git log main --merges --oneline -5 | wc -l)
        if [[ $RECENT_MERGES -gt 0 ]]; then
            log_success "Main branch has $RECENT_MERGES recent merges - appears active"
            log_warning "Directive claims 'broken' but recent merges suggest otherwise - VERIFY"
        fi
    fi
fi

if [[ "$DIRECTIVE" =~ "cloudbuild".*(npm|pnpm) ]]; then
    log_info "Directive mentions cloudbuild.yaml and npm/pnpm - verifying..."

    if [[ -f "cloudbuild.yaml" ]]; then
        if grep -q "npm\|pnpm" cloudbuild.yaml; then
            log_success "Verified: cloudbuild.yaml uses npm/pnpm"
        else
            log_error "CLAIM MISMATCH: cloudbuild.yaml does NOT use npm/pnpm"
            log_info "Actual build type:"
            grep "gcr.io/cloud-builders" cloudbuild.yaml | head -3 | tee -a "$LOG_FILE"
        fi
    fi
fi

# CHECK 8: Required Tools Availability
log_section "CHECK 8: Required Tools Availability"

declare -A TOOLS=(
    ["git"]="Version control"
    ["gh"]="GitHub CLI"
    ["gcloud"]="Google Cloud SDK"
    ["docker"]="Container runtime"
    ["node"]="Node.js runtime"
    ["npm"]="Node package manager"
    ["pnpm"]="Fast node package manager"
    ["python3"]="Python runtime"
    ["pip"]="Python package manager"
)

for tool in "${!TOOLS[@]}"; do
    if command -v "$tool" &> /dev/null; then
        VERSION=$($tool --version 2>&1 | head -1 || echo "version unknown")
        log_success "$tool available: ${TOOLS[$tool]} ($VERSION)"
    else
        log_warning "$tool not available: ${TOOLS[$tool]}"
    fi
done

# FINAL SUMMARY
log_section "PRE-FLIGHT CHECK SUMMARY"

echo -e "${BLUE}Results:${NC}" | tee -a "$LOG_FILE"
echo -e "  ${GREEN}✓ Passed:${NC}    $PASSED" | tee -a "$LOG_FILE"
echo -e "  ${YELLOW}⚠ Warnings:${NC}  $WARNINGS" | tee -a "$LOG_FILE"
echo -e "  ${RED}✗ Failed:${NC}    $FAILED" | tee -a "$LOG_FILE"

# Intelligence freshness check
COMMIT_TIME=$(git log -1 --format=%ct)
CURRENT_TIME=$(date +%s)
TIME_DIFF=$((CURRENT_TIME - COMMIT_TIME))
HOURS_SINCE_COMMIT=$((TIME_DIFF / 3600))

log_info "Intelligence freshness: Last commit $HOURS_SINCE_COMMIT hours ago"

if [[ $HOURS_SINCE_COMMIT -lt 1 ]]; then
    log_success "Intelligence: FRESH (<1 hour old)"
elif [[ $HOURS_SINCE_COMMIT -lt 24 ]]; then
    log_info "Intelligence: Recent (<24 hours old)"
else
    log_warning "Intelligence: May be stale (${HOURS_SINCE_COMMIT}h old) - verify current state"
fi

# Exit code logic
if [[ $FAILED -gt 0 ]]; then
    echo -e "\n${RED}❌ PRE-FLIGHT CHECK FAILED${NC}" | tee -a "$LOG_FILE"
    echo -e "${RED}Do not proceed with directive execution.${NC}" | tee -a "$LOG_FILE"
    echo -e "${YELLOW}Review log: $LOG_FILE${NC}" | tee -a "$LOG_FILE"
    exit 1
elif [[ $WARNINGS -gt 3 ]]; then
    echo -e "\n${YELLOW}⚠️  PRE-FLIGHT CHECK PASSED WITH WARNINGS${NC}" | tee -a "$LOG_FILE"
    echo -e "${YELLOW}Review warnings before proceeding.${NC}" | tee -a "$LOG_FILE"
    echo -e "${YELLOW}Review log: $LOG_FILE${NC}" | tee -a "$LOG_FILE"
    exit 2
else
    echo -e "\n${GREEN}✅ PRE-FLIGHT CHECK PASSED${NC}" | tee -a "$LOG_FILE"
    echo -e "${GREEN}Safe to proceed with directive execution.${NC}" | tee -a "$LOG_FILE"
    echo -e "${BLUE}Review log: $LOG_FILE${NC}" | tee -a "$LOG_FILE"
    exit 0
fi
