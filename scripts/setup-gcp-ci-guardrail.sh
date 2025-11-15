#!/bin/bash
#
# AiCan Platform: GCP CI/CD Guardrail Setup
#
# This script creates Cloud Build triggers for the AiCan 2.0 platform:
# 1. PR Guardrail Trigger - Runs tests on all PRs targeting main
# 2. Deployment Trigger - Deploys to Cloud Run on main branch merges
#
# Prerequisites:
# - GCP_PROJECT_ID environment variable must be set
# - GCP_ENCODED_KEY environment variable must be set (base64-encoded service account key)
# - gcloud CLI must be installed
# - GitHub repository must be connected to Cloud Build
#
# Usage:
#   export GCP_PROJECT_ID="your-project-id"
#   export GCP_ENCODED_KEY="base64-encoded-service-account-key"
#   bash scripts/setup-gcp-ci-guardrail.sh

set -e  # Exit immediately if any command fails
set -u  # Exit if undefined variable is used
set -o pipefail  # Exit if any command in pipeline fails

# ============================================================================
# CONFIGURATION
# ============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check environment variables
    if [ -z "${GCP_PROJECT_ID:-}" ]; then
        log_error "GCP_PROJECT_ID environment variable is not set"
        exit 1
    fi

    if [ -z "${GCP_ENCODED_KEY:-}" ]; then
        log_error "GCP_ENCODED_KEY environment variable is not set"
        exit 1
    fi

    # Check gcloud CLI
    if ! command -v gcloud &> /dev/null; then
        log_error "gcloud CLI is not installed"
        log_info "Install from: https://cloud.google.com/sdk/docs/install"
        exit 1
    fi

    log_success "Prerequisites check passed"
}

authenticate_gcp() {
    log_info "Authenticating with GCP..."

    # Decode and save service account key
    echo "$GCP_ENCODED_KEY" | base64 -d > /tmp/gcp-key.json

    # Activate service account
    gcloud auth activate-service-account --key-file=/tmp/gcp-key.json

    # Set project
    gcloud config set project "$GCP_PROJECT_ID"

    log_success "Authenticated as: $(gcloud config get-value account)"
    log_success "Project: $GCP_PROJECT_ID"
}

create_pr_guardrail_trigger() {
    log_info "Creating PR Guardrail Trigger..."

    # Check if trigger already exists
    if gcloud builds triggers describe "aican-pr-guardrail" --project="$GCP_PROJECT_ID" &> /dev/null; then
        log_warning "Trigger 'aican-pr-guardrail' already exists"
        read -p "Do you want to delete and recreate it? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            log_info "Deleting existing trigger..."
            gcloud builds triggers delete "aican-pr-guardrail" \
                --project="$GCP_PROJECT_ID" \
                --quiet
        else
            log_info "Skipping PR Guardrail Trigger creation"
            return 0
        fi
    fi

    # Determine repository connection method
    log_info "Detecting repository connection type..."

    # Try GitHub App connection first (recommended)
    if gcloud builds repositories list --connection=github --region=us-central1 --project="$GCP_PROJECT_ID" 2>/dev/null | grep -q "A-iCan/AiCan_2.0"; then
        log_info "Using GitHub App connection"

        gcloud builds triggers create github \
            --name="aican-pr-guardrail" \
            --project="$GCP_PROJECT_ID" \
            --region=us-central1 \
            --repo-name="AiCan_2.0" \
            --repo-owner="A-iCan" \
            --pull-request-pattern="^main$" \
            --build-config="cloudbuild-pr.yaml" \
            --comment-control="COMMENTS_ENABLED" \
            --description="AiCan 2.0 PR Guardrail - Scientific Method Framework. Runs comprehensive tests on all PRs targeting main branch."

    # Fallback to Cloud Source Repositories mirroring
    elif gcloud source repos list --project="$GCP_PROJECT_ID" 2>/dev/null | grep -q "aican-platform"; then
        log_info "Using Cloud Source Repositories"

        gcloud builds triggers create cloud-source-repositories \
            --name="aican-pr-guardrail" \
            --project="$GCP_PROJECT_ID" \
            --repo="aican-platform" \
            --pull-request-pattern="^main$" \
            --build-config="cloudbuild-pr.yaml" \
            --description="AiCan 2.0 PR Guardrail - Scientific Method Framework"

    else
        log_error "No repository connection found"
        log_info "Please connect your GitHub repository to Cloud Build:"
        log_info "  1. Go to: https://console.cloud.google.com/cloud-build/triggers"
        log_info "  2. Click 'Connect Repository'"
        log_info "  3. Follow the GitHub App authentication flow"
        log_info "  4. Re-run this script"
        exit 1
    fi

    log_success "PR Guardrail Trigger created successfully"
}

create_deployment_trigger() {
    log_info "Creating Deployment Trigger for main branch..."

    # Check if trigger already exists
    if gcloud builds triggers describe "aican-deploy-main" --project="$GCP_PROJECT_ID" &> /dev/null; then
        log_warning "Trigger 'aican-deploy-main' already exists"
        read -p "Do you want to delete and recreate it? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            log_info "Deleting existing trigger..."
            gcloud builds triggers delete "aican-deploy-main" \
                --project="$GCP_PROJECT_ID" \
                --quiet
        else
            log_info "Skipping Deployment Trigger creation"
            return 0
        fi
    fi

    # Determine repository connection method
    if gcloud builds repositories list --connection=github --region=us-central1 --project="$GCP_PROJECT_ID" 2>/dev/null | grep -q "A-iCan/AiCan_2.0"; then
        log_info "Using GitHub App connection"

        gcloud builds triggers create github \
            --name="aican-deploy-main" \
            --project="$GCP_PROJECT_ID" \
            --region=us-central1 \
            --repo-name="AiCan_2.0" \
            --repo-owner="A-iCan" \
            --branch-pattern="^main$" \
            --build-config="cloudbuild.yaml" \
            --description="AiCan 2.0 Deployment - Triggered on merges to main branch"

    elif gcloud source repos list --project="$GCP_PROJECT_ID" 2>/dev/null | grep -q "aican-platform"; then
        log_info "Using Cloud Source Repositories"

        gcloud builds triggers create cloud-source-repositories \
            --name="aican-deploy-main" \
            --project="$GCP_PROJECT_ID" \
            --repo="aican-platform" \
            --branch-pattern="^main$" \
            --build-config="cloudbuild.yaml" \
            --description="AiCan 2.0 Deployment - Triggered on merges to main branch"
    fi

    log_success "Deployment Trigger created successfully"
}

display_summary() {
    echo ""
    echo "============================================================================"
    log_success "GCP CI/CD GUARDRAIL SETUP COMPLETE"
    echo "============================================================================"
    echo ""
    log_info "Created triggers:"
    echo "  1. aican-pr-guardrail  - Runs on PRs targeting main (cloudbuild-pr.yaml)"
    echo "  2. aican-deploy-main   - Deploys on main branch pushes (cloudbuild.yaml)"
    echo ""
    log_info "Next steps:"
    echo "  1. Create a Pull Request targeting main branch"
    echo "  2. The PR Guardrail will automatically trigger and run tests"
    echo "  3. Upon successful merge, deployment trigger will deploy to Cloud Run"
    echo ""
    log_info "View triggers at:"
    echo "  https://console.cloud.google.com/cloud-build/triggers?project=$GCP_PROJECT_ID"
    echo ""
    echo "============================================================================"
}

cleanup() {
    log_info "Cleaning up temporary files..."
    rm -f /tmp/gcp-key.json
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================

main() {
    log_info "Starting AiCan GCP CI/CD Guardrail Setup..."
    echo ""

    # Setup trap for cleanup on exit
    trap cleanup EXIT

    # Execute setup steps
    check_prerequisites
    authenticate_gcp

    echo ""
    create_pr_guardrail_trigger

    echo ""
    create_deployment_trigger

    # Display summary
    display_summary
}

# Execute main function
main "$@"
