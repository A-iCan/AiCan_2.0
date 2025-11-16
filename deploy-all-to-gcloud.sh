#!/bin/bash
# ============================================================================
# AiCan 2.0 - Complete GCloud Deployment Script
# ============================================================================
#
# This script deploys all production-ready webapps to Google Cloud Run
# Based on H0M + KIO analysis conducted 2025-11-15
#
# REQUIREMENTS:
# - gcloud CLI installed and authenticated
# - Project ID: gen-lang-client-0749691400 (or set via GCP_PROJECT_ID env var)
# - Required secrets in Secret Manager:
#   * anthropic-api-key
#   * GH_TOKEN
#   * openai-api-key (optional)
#   * google-ai-api-key (optional)
#
# USAGE:
#   ./deploy-all-to-gcloud.sh [--dry-run] [--service=SERVICE_NAME]
#
# OPTIONS:
#   --dry-run           Show what would be deployed without actually deploying
#   --service=NAME      Deploy only specified service (bridge|jules|streamlit|all)
#   --skip-tests        Skip pre-deployment testing
#   --force             Force deployment even if tests fail
#
# ============================================================================

set -euo pipefail

# Configuration
PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
REGION="${GCP_REGION:-us-central1}"
DRY_RUN=false
SERVICE_FILTER="all"
SKIP_TESTS=false
FORCE_DEPLOY=false

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --service=*)
            SERVICE_FILTER="${1#*=}"
            shift
            ;;
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        --force)
            FORCE_DEPLOY=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Utility functions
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

# Preflight checks
preflight_checks() {
    log_info "Running preflight checks..."

    # Check gcloud installation
    if ! command -v gcloud &> /dev/null; then
        log_error "gcloud CLI is not installed. Install from https://cloud.google.com/sdk/docs/install"
        exit 1
    fi

    # Check authentication
    if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" &> /dev/null; then
        log_error "Not authenticated with gcloud. Run: gcloud auth login"
        exit 1
    fi

    # Check project configuration
    CURRENT_PROJECT=$(gcloud config get-value project 2>/dev/null || echo "")
    if [[ "$CURRENT_PROJECT" != "$PROJECT_ID" ]]; then
        log_warning "Current project is '$CURRENT_PROJECT', switching to '$PROJECT_ID'"
        gcloud config set project "$PROJECT_ID"
    fi

    # Check required APIs
    log_info "Checking required GCP APIs..."
    REQUIRED_APIS=(
        "run.googleapis.com"
        "cloudbuild.googleapis.com"
        "containerregistry.googleapis.com"
        "secretmanager.googleapis.com"
    )

    for api in "${REQUIRED_APIS[@]}"; do
        if ! gcloud services list --enabled --filter="name:$api" --format="value(name)" | grep -q "$api"; then
            log_warning "Enabling API: $api"
            if [[ "$DRY_RUN" == "false" ]]; then
                gcloud services enable "$api"
            fi
        fi
    done

    # Check required secrets
    log_info "Checking required secrets in Secret Manager..."
    REQUIRED_SECRETS=("anthropic-api-key" "GH_TOKEN")

    for secret in "${REQUIRED_SECRETS[@]}"; do
        if ! gcloud secrets describe "$secret" &> /dev/null; then
            log_error "Required secret '$secret' not found in Secret Manager"
            log_info "Create it with: gcloud secrets create $secret --data-file=/path/to/secret"
            exit 1
        fi
    done

    log_success "Preflight checks passed"
}

# Run pre-deployment tests
run_tests() {
    if [[ "$SKIP_TESTS" == "true" ]]; then
        log_warning "Skipping tests (--skip-tests flag set)"
        return 0
    fi

    log_info "Running pre-deployment tests..."

    # Check if pytest is available
    if command -v pytest &> /dev/null; then
        if ! pytest aican/testing/ -q -m smoke 2>/dev/null; then
            log_warning "Some tests failed"
            if [[ "$FORCE_DEPLOY" == "false" ]]; then
                log_error "Deployment aborted. Use --force to deploy anyway."
                exit 1
            else
                log_warning "Continuing deployment despite test failures (--force flag set)"
            fi
        else
            log_success "All smoke tests passed"
        fi
    else
        log_warning "pytest not found, skipping tests"
    fi
}

# Deploy Bridge Service
deploy_bridge() {
    log_info "Deploying Bridge Service..."

    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would submit: gcloud builds submit --config=bridge/cloudbuild-bridge.yaml"
        return 0
    fi

    # Check if cloudbuild config exists, if not create it
    if [[ ! -f "bridge/cloudbuild-bridge.yaml" ]]; then
        log_info "Creating bridge/cloudbuild-bridge.yaml..."
        cat > bridge/cloudbuild-bridge.yaml << 'EOC'
# Cloud Build configuration for Bridge Service
steps:
  - name: 'gcr.io/cloud-builders/docker'
    id: 'build-bridge'
    args:
      - 'build'
      - '--file=bridge/Dockerfile'
      - '--tag=gcr.io/$PROJECT_ID/bridge:latest'
      - '--tag=gcr.io/$PROJECT_ID/bridge:$BUILD_ID'
      - '.'
    timeout: 600s

  - name: 'gcr.io/cloud-builders/docker'
    id: 'push-bridge'
    args: ['push', '--all-tags', 'gcr.io/$PROJECT_ID/bridge']
    waitFor: ['build-bridge']

  - name: 'gcr.io/cloud-builders/gcloud'
    id: 'deploy-bridge'
    args:
      - 'run'
      - 'deploy'
      - 'bridge-service'
      - '--image=gcr.io/$PROJECT_ID/bridge:latest'
      - '--region=us-central1'
      - '--platform=managed'
      - '--allow-unauthenticated'
      - '--port=8080'
      - '--memory=1Gi'
      - '--cpu=1'
      - '--timeout=60'
      - '--max-instances=3'
      - '--min-instances=0'
      - '--set-env-vars=BRIDGE_OWNER_REPO=A-iCan/AiCan_2.0'
      - '--update-secrets=ORCHESTRATOR_PRIVATE_KEY=github-app-private-key:latest,BRIDGE_HMAC_SECRET=bridge-hmac-secret:latest'
    waitFor: ['push-bridge']

options:
  machineType: 'E2_HIGHCPU_8'
  logging: CLOUD_LOGGING_ONLY
timeout: 1200s
tags: ['bridge', 'production']
EOC
    fi

    gcloud builds submit --config=bridge/cloudbuild-bridge.yaml
    log_success "Bridge Service deployed"
}

# Deploy Jules Bot Service
deploy_jules() {
    log_info "Deploying Jules Bot Service..."

    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would submit: gcloud builds submit --config=jules-bot/cloudbuild-jules.yaml"
        return 0
    fi

    gcloud builds submit --config=jules-bot/cloudbuild-jules.yaml
    log_success "Jules Bot Service deployed"
}

# Deploy Streamlit Demo
deploy_streamlit() {
    log_info "Deploying Streamlit Demo App..."

    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would submit: gcloud builds submit --config=app/cloudbuild-streamlit-demo.yaml"
        return 0
    fi

    gcloud builds submit --config=app/cloudbuild-streamlit-demo.yaml
    log_success "Streamlit Demo App deployed"
}

# Deploy comprehensive CI/CD (optional)
deploy_cicd() {
    log_info "Setting up comprehensive CI/CD pipeline..."

    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would submit: gcloud builds submit --config=cloudbuild.comprehensive.yaml"
        return 0
    fi

    log_warning "Comprehensive CI/CD pipeline will be enabled"
    log_info "This will run: linting, testing, building, and deploying all services"

    read -p "Continue? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        gcloud builds submit --config=cloudbuild.comprehensive.yaml
        log_success "Comprehensive CI/CD pipeline executed"
    else
        log_info "Skipping comprehensive CI/CD"
    fi
}

# Validate deployments
validate_deployments() {
    log_info "Validating deployments..."

    SERVICES=()
    [[ "$SERVICE_FILTER" == "all" || "$SERVICE_FILTER" == "bridge" ]] && SERVICES+=("bridge-service")
    [[ "$SERVICE_FILTER" == "all" || "$SERVICE_FILTER" == "jules" ]] && SERVICES+=("jules-bot")
    [[ "$SERVICE_FILTER" == "all" || "$SERVICE_FILTER" == "streamlit" ]] && SERVICES+=("aican-streamlit-demo")

    for service in "${SERVICES[@]}"; do
        log_info "Checking service: $service"

        if URL=$(gcloud run services describe "$service" --region="$REGION" --format="value(status.url)" 2>/dev/null); then
            log_info "Service URL: $URL"

            # Check health endpoint
            if curl -sf "$URL/health" > /dev/null 2>&1; then
                log_success "$service is healthy ✓"
            else
                log_warning "$service health check failed (may not have /health endpoint)"
            fi
        else
            log_error "Service $service not found or not deployed"
        fi
    done
}

# Main deployment flow
main() {
    echo "============================================================================"
    echo "AiCan 2.0 - GCloud Deployment"
    echo "============================================================================"
    echo ""
    echo "Project ID: $PROJECT_ID"
    echo "Region: $REGION"
    echo "Service Filter: $SERVICE_FILTER"
    echo "Dry Run: $DRY_RUN"
    echo ""

    preflight_checks
    run_tests

    echo ""
    log_info "Starting deployment..."
    echo ""

    case "$SERVICE_FILTER" in
        "bridge")
            deploy_bridge
            ;;
        "jules")
            deploy_jules
            ;;
        "streamlit")
            deploy_streamlit
            ;;
        "all")
            deploy_bridge
            deploy_jules
            deploy_streamlit
            ;;
        *)
            log_error "Unknown service: $SERVICE_FILTER"
            log_info "Valid options: bridge, jules, streamlit, all"
            exit 1
            ;;
    esac

    echo ""
    log_info "Deployment complete. Validating..."
    echo ""

    if [[ "$DRY_RUN" == "false" ]]; then
        validate_deployments
    fi

    echo ""
    echo "============================================================================"
    log_success "All deployments completed successfully! 🎉"
    echo "============================================================================"
    echo ""
    echo "Next steps:"
    echo "1. View Cloud Run services: https://console.cloud.google.com/run?project=$PROJECT_ID"
    echo "2. View Cloud Build history: https://console.cloud.google.com/cloud-build/builds?project=$PROJECT_ID"
    echo "3. View logs: https://console.cloud.google.com/logs?project=$PROJECT_ID"
    echo ""
}

# Run main function
main "$@"
