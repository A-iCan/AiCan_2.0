#!/bin/bash
# ==============================================================================
# Deploy AiCan Workflow API to Google Cloud Run
# ==============================================================================
#
# Purpose:
#   Automated deployment script for the Master TAA Orchestration API to GCP.
#
# Prerequisites:
#   - gcloud CLI installed and authenticated
#   - Docker installed
#   - Sufficient GCP permissions (Cloud Run Admin, Service Account User)
#
# Usage:
#   ./infra/gcp/deploy-api.sh [OPTIONS]
#
# Options:
#   --project PROJECT_ID    GCP project ID (required)
#   --region REGION        Deployment region (default: us-central1)
#   --service-name NAME    Cloud Run service name (default: aican-api)
#   --env ENV              Environment: dev, staging, prod (default: dev)
#   --build-only           Only build Docker image, don't deploy
#   --deploy-only          Deploy existing image, don't build
#
# Examples:
#   # Full deployment (build + deploy)
#   ./infra/gcp/deploy-api.sh --project my-project --env prod
#
#   # Build only
#   ./infra/gcp/deploy-api.sh --project my-project --build-only
#
#   # Deploy existing image
#   ./infra/gcp/deploy-api.sh --project my-project --deploy-only
#
# SOP Compliance: v25.1
# Industry Best Practices: Google Cloud Run Deployment 2025
# ==============================================================================

set -euo pipefail  # Exit on error, undefined vars, pipe failures

# ==============================================================================
# Configuration
# ==============================================================================

# Default values
PROJECT_ID="${GCP_PROJECT_ID:-}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="aican-api"
ENVIRONMENT="dev"
BUILD_ONLY=false
DEPLOY_ONLY=false

# Derived values
IMAGE_NAME="aican-workflow-api"
IMAGE_TAG="latest"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ==============================================================================
# Helper Functions
# ==============================================================================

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

check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "$1 is not installed. Please install it first."
        exit 1
    fi
}

# ==============================================================================
# Parse Arguments
# ==============================================================================

while [[ $# -gt 0 ]]; do
    case $1 in
        --project)
            PROJECT_ID="$2"
            shift 2
            ;;
        --region)
            REGION="$2"
            shift 2
            ;;
        --service-name)
            SERVICE_NAME="$2"
            shift 2
            ;;
        --env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --build-only)
            BUILD_ONLY=true
            shift
            ;;
        --deploy-only)
            DEPLOY_ONLY=true
            shift
            ;;
        *)
            log_error "Unknown option: $1"
            echo "Usage: $0 --project PROJECT_ID [OPTIONS]"
            exit 1
            ;;
    esac
done

# ==============================================================================
# Validation
# ==============================================================================

if [ -z "$PROJECT_ID" ]; then
    log_error "Project ID is required. Use --project PROJECT_ID or set GCP_PROJECT_ID env var."
    exit 1
fi

check_command "gcloud"
check_command "docker"

# ==============================================================================
# Main Deployment Flow
# ==============================================================================

log_info "🚀 Starting AiCan Workflow API Deployment"
log_info "   Project: $PROJECT_ID"
log_info "   Region: $REGION"
log_info "   Service: $SERVICE_NAME"
log_info "   Environment: $ENVIRONMENT"
echo ""

# Set GCP project
log_info "Setting GCP project..."
gcloud config set project "$PROJECT_ID"
log_success "GCP project set to $PROJECT_ID"

# ==============================================================================
# Build Phase
# ==============================================================================

if [ "$DEPLOY_ONLY" = false ]; then
    log_info "📦 Building Docker image..."

    # Build the Docker image
    FULL_IMAGE_NAME="gcr.io/${PROJECT_ID}/${IMAGE_NAME}:${IMAGE_TAG}"
    DOCKERFILE_PATH="infra/docker/Dockerfile.api"

    log_info "   Image: $FULL_IMAGE_NAME"
    log_info "   Dockerfile: $DOCKERFILE_PATH"

    docker build \
        -f "$DOCKERFILE_PATH" \
        -t "$FULL_IMAGE_NAME" \
        --build-arg ENVIRONMENT="$ENVIRONMENT" \
        .

    log_success "Docker image built successfully"

    # Push to Google Container Registry
    log_info "📤 Pushing image to GCR..."
    docker push "$FULL_IMAGE_NAME"
    log_success "Image pushed to GCR"

    if [ "$BUILD_ONLY" = true ]; then
        log_success "✅ Build complete (build-only mode)"
        exit 0
    fi
fi

# ==============================================================================
# Deploy Phase
# ==============================================================================

if [ "$BUILD_ONLY" = false ]; then
    FULL_IMAGE_NAME="gcr.io/${PROJECT_ID}/${IMAGE_NAME}:${IMAGE_TAG}"

    log_info "🚢 Deploying to Cloud Run..."

    # Determine environment-specific configuration
    if [ "$ENVIRONMENT" = "prod" ]; then
        MEMORY="2Gi"
        CPU="2"
        MAX_INSTANCES="10"
        MIN_INSTANCES="1"
    else
        MEMORY="1Gi"
        CPU="1"
        MAX_INSTANCES="5"
        MIN_INSTANCES="0"
    fi

    # Deploy to Cloud Run
    gcloud run deploy "$SERVICE_NAME" \
        --image "$FULL_IMAGE_NAME" \
        --region "$REGION" \
        --platform managed \
        --allow-unauthenticated \
        --memory "$MEMORY" \
        --cpu "$CPU" \
        --timeout 300 \
        --max-instances "$MAX_INSTANCES" \
        --min-instances "$MIN_INSTANCES" \
        --set-env-vars "ENVIRONMENT=$ENVIRONMENT" \
        --quiet

    log_success "Deployment to Cloud Run complete"

    # Get service URL
    SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
        --region "$REGION" \
        --format="value(status.url)")

    log_success "✅ Deployment Complete!"
    echo ""
    log_info "🌐 Service URL: $SERVICE_URL"
    log_info "📚 API Docs: $SERVICE_URL/docs"
    log_info "🏥 Health Check: $SERVICE_URL/health"
    echo ""

    # Test health endpoint
    log_info "🔍 Testing health endpoint..."
    if curl -sf "$SERVICE_URL/health" > /dev/null; then
        log_success "Health check passed ✅"
    else
        log_warning "Health check failed - service may still be starting"
    fi
fi

# ==============================================================================
# Post-Deployment Instructions
# ==============================================================================

log_info "📋 Next Steps:"
echo "   1. Set up Cloud Scheduler:"
echo "      gcloud scheduler jobs create http master-taa-daily \\"
echo "        --location=$REGION \\"
echo "        --schedule='0 6 * * *' \\"
echo "        --uri='$SERVICE_URL/api/trigger/master-taa-loop' \\"
echo "        --http-method=POST \\"
echo "        --headers='Content-Type=application/json' \\"
echo "        --message-body='{\"trigger_source\":\"scheduler\"}'"
echo ""
echo "   2. Test the endpoint:"
echo "      curl -X POST '$SERVICE_URL/api/trigger/master-taa-loop' \\"
echo "        -H 'Content-Type: application/json' \\"
echo "        -d '{\"trigger_source\":\"manual\"}'"
echo ""
echo "   3. Monitor logs:"
echo "      gcloud run logs tail $SERVICE_NAME --region $REGION"

log_success "🎉 Deployment script complete!"
