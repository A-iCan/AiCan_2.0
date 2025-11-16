#!/bin/bash
# Bootstrap Script for Cloud Build Fallback Mechanism
# Creates initial fallback image for first deployment
#
# Usage: ./bootstrap-fallback-image.sh [PROJECT_ID] [COMMIT_SHA]

set -euo pipefail

# Configuration
PROJECT_ID="${1:-${GCP_PROJECT_ID:-}}"
COMMIT_SHA="${2:-$(git rev-parse HEAD)}"
IMAGE_NAME="aican-api"
DOCKERFILE="Dockerfile.production"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $*"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*" >&2
}

# Validate inputs
if [ -z "$PROJECT_ID" ]; then
    log_error "PROJECT_ID is required"
    log_error "Usage: $0 <PROJECT_ID> [COMMIT_SHA]"
    log_error "Or set GCP_PROJECT_ID environment variable"
    exit 1
fi

if [ -z "$COMMIT_SHA" ]; then
    log_error "COMMIT_SHA could not be determined and was not provided"
    exit 1
fi

log_info "================================================"
log_info "Cloud Build Fallback Bootstrap"
log_info "================================================"
log_info "Project ID: $PROJECT_ID"
log_info "Commit SHA: $COMMIT_SHA"
log_info "Image: gcr.io/$PROJECT_ID/$IMAGE_NAME"
log_info "================================================"

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    log_error "Docker is not installed or not in PATH"
    exit 1
fi

# Check if gcloud is available
if ! command -v gcloud &> /dev/null; then
    log_error "gcloud CLI is not installed or not in PATH"
    exit 1
fi

# Configure Docker for GCR
log_info "Configuring Docker authentication for GCR..."
gcloud auth configure-docker --quiet

# Check if Dockerfile exists
if [ ! -f "$DOCKERFILE" ]; then
    log_error "Dockerfile not found: $DOCKERFILE"
    exit 1
fi

# Build the Docker image
log_info "Building Docker image..."
if docker build \
    -f "$DOCKERFILE" \
    -t "gcr.io/$PROJECT_ID/$IMAGE_NAME:$COMMIT_SHA" \
    -t "gcr.io/$PROJECT_ID/$IMAGE_NAME:latest" \
    . 2>&1 | tee build.log; then
    log_info "✅ Docker build succeeded"
else
    log_error "❌ Docker build failed"
    log_error "See build.log for details"
    exit 1
fi

# Push the image to GCR
log_info "Pushing image to GCR..."
if docker push "gcr.io/$PROJECT_ID/$IMAGE_NAME:$COMMIT_SHA"; then
    log_info "✅ Image pushed successfully"
else
    log_error "❌ Image push failed"
    exit 1
fi

# Push latest tag
log_info "Pushing latest tag..."
docker push "gcr.io/$PROJECT_ID/$IMAGE_NAME:latest" || log_warn "Failed to push latest tag"

# Tag as latest-stable
log_info "Tagging as latest-stable..."
if gcloud container images add-tag \
    "gcr.io/$PROJECT_ID/$IMAGE_NAME:$COMMIT_SHA" \
    "gcr.io/$PROJECT_ID/$IMAGE_NAME:latest-stable" \
    --project="$PROJECT_ID" \
    --quiet; then
    log_info "✅ Tagged as latest-stable"
else
    log_error "❌ Failed to tag as latest-stable"
    exit 1
fi

# Verify the image exists
log_info "Verifying image..."
if gcloud container images describe \
    "gcr.io/$PROJECT_ID/$IMAGE_NAME:latest-stable" \
    --project="$PROJECT_ID" > /dev/null 2>&1; then
    log_info "✅ Image verified"
else
    log_error "❌ Image verification failed"
    exit 1
fi

# Summary
log_info "================================================"
log_info "✅ Bootstrap Complete!"
log_info "================================================"
log_info "Created images:"
log_info "  - gcr.io/$PROJECT_ID/$IMAGE_NAME:$COMMIT_SHA"
log_info "  - gcr.io/$PROJECT_ID/$IMAGE_NAME:latest"
log_info "  - gcr.io/$PROJECT_ID/$IMAGE_NAME:latest-stable"
log_info ""
log_info "The fallback mechanism is now ready to use."
log_info "Subsequent builds can fall back to this image if they fail."
log_info "================================================"

# Optional: Deploy to Cloud Run
read -p "Deploy this image to Cloud Run now? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log_info "Deploying to Cloud Run..."

    gcloud run deploy aican-api \
        --image="gcr.io/$PROJECT_ID/$IMAGE_NAME:$COMMIT_SHA" \
        --region=us-central1 \
        --platform=managed \
        --allow-unauthenticated \
        --port=8080 \
        --memory=2Gi \
        --cpu=2 \
        --timeout=300 \
        --concurrency=80 \
        --max-instances=10 \
        --min-instances=0 \
        --set-env-vars="ENVIRONMENT=production,LOG_LEVEL=INFO,DEPLOYMENT_TYPE=bootstrap" \
        --project="$PROJECT_ID"

    if [ $? -eq 0 ]; then
        log_info "✅ Deployment successful"

        SERVICE_URL=$(gcloud run services describe aican-api \
            --region=us-central1 \
            --project="$PROJECT_ID" \
            --format='value(status.url)')

        log_info "Service URL: $SERVICE_URL"

        if command -v curl &> /dev/null; then
            log_info "Testing health endpoint..."
            if curl -f "$SERVICE_URL/health" 2>/dev/null; then
                log_info "✅ Health check passed"
            else
                log_warn "⚠️  Health check failed (service may still be starting)"
            fi
        fi
    else
        log_error "❌ Deployment failed"
    fi
else
    log_info "Skipping deployment. You can deploy later with:"
    log_info "  gcloud run deploy aican-api --image=gcr.io/$PROJECT_ID/$IMAGE_NAME:latest-stable ..."
fi

log_info "Bootstrap complete!"
