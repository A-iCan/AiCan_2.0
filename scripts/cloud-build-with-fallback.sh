#!/bin/bash
# Cloud Build with Fallback Mechanism
# Implements robust error handling and fallback to last successful build
#
# Usage: ./cloud-build-with-fallback.sh [PROJECT_ID] [COMMIT_SHA]

set -euo pipefail

# Configuration
PROJECT_ID="${1:-${GCP_PROJECT_ID:-}}"
COMMIT_SHA="${2:-${COMMIT_SHA:-latest}}"
IMAGE_NAME="aican-api"
REGION="us-central1"
SERVICE_NAME="aican-api"
DOCKERFILE="Dockerfile.production"

# Fallback configuration
LAST_SUCCESSFUL_BUILD="${LAST_SUCCESSFUL_BUILD:-latest-stable}"
FALLBACK_IMAGE="gcr.io/${PROJECT_ID}/${IMAGE_NAME}:${LAST_SUCCESSFUL_BUILD}"
CURRENT_IMAGE="gcr.io/${PROJECT_ID}/${IMAGE_NAME}:${COMMIT_SHA}"

# Logging functions
log_info() {
    echo "[INFO] $(date '+%Y-%m-%d %H:%M:%S') - $*"
}

log_error() {
    echo "[ERROR] $(date '+%Y-%m-%d %H:%M:%S') - $*" >&2
}

log_warning() {
    echo "[WARNING] $(date '+%Y-%m-%d %H:%M:%S') - $*" >&2
}

# Validate inputs
if [ -z "$PROJECT_ID" ]; then
    log_error "PROJECT_ID is required. Set GCP_PROJECT_ID environment variable or pass as first argument"
    exit 1
fi

# Function to build Docker image
build_image() {
    local image_tag="$1"
    log_info "Starting Docker build for ${image_tag}"

    if docker build \
        -f "${DOCKERFILE}" \
        -t "${image_tag}" \
        -t "gcr.io/${PROJECT_ID}/${IMAGE_NAME}:latest" \
        . 2>&1 | tee build.log; then
        log_info "✅ Docker build succeeded for ${image_tag}"
        return 0
    else
        log_error "❌ Docker build failed for ${image_tag}"
        log_error "Build log saved to build.log"

        # Extract and display relevant error information
        if [ -f build.log ]; then
            log_error "Last 50 lines of build output:"
            tail -n 50 build.log >&2
        fi
        return 1
    fi
}

# Function to push image to GCR
push_image() {
    local image_tag="$1"
    log_info "Pushing image ${image_tag} to Google Container Registry"

    if docker push "${image_tag}" 2>&1 | tee push.log; then
        log_info "✅ Image push succeeded for ${image_tag}"
        return 0
    else
        log_error "❌ Image push failed for ${image_tag}"
        if [ -f push.log ]; then
            log_error "Push errors:"
            cat push.log >&2
        fi
        return 1
    fi
}

# Function to check if image exists in GCR
check_image_exists() {
    local image_tag="$1"
    log_info "Checking if image exists: ${image_tag}"

    if gcloud container images describe "${image_tag}" --project="${PROJECT_ID}" >/dev/null 2>&1; then
        log_info "✅ Image exists: ${image_tag}"
        return 0
    else
        log_warning "⚠️  Image does not exist: ${image_tag}"
        return 1
    fi
}

# Function to tag current build as stable
tag_as_stable() {
    local image_tag="$1"
    log_info "Tagging ${image_tag} as latest-stable"

    if gcloud container images add-tag "${image_tag}" \
        "gcr.io/${PROJECT_ID}/${IMAGE_NAME}:latest-stable" \
        --project="${PROJECT_ID}" --quiet 2>&1 | tee tag.log; then
        log_info "✅ Successfully tagged as latest-stable"
        return 0
    else
        log_error "❌ Failed to tag as latest-stable"
        return 1
    fi
}

# Function to deploy to Cloud Run
deploy_to_cloud_run() {
    local image_tag="$1"
    local deployment_type="$2"  # "primary" or "fallback"

    log_info "Deploying to Cloud Run (${deployment_type}): ${image_tag}"

    if gcloud run deploy "${SERVICE_NAME}" \
        --image="${image_tag}" \
        --region="${REGION}" \
        --platform=managed \
        --allow-unauthenticated \
        --port=8080 \
        --memory=2Gi \
        --cpu=2 \
        --timeout=300 \
        --concurrency=80 \
        --max-instances=10 \
        --min-instances=0 \
        --set-env-vars="ENVIRONMENT=production,LOG_LEVEL=INFO,DEPLOYMENT_TYPE=${deployment_type}" \
        --project="${PROJECT_ID}" 2>&1 | tee deploy.log; then

        log_info "✅ Deployment succeeded (${deployment_type})"

        # Get service URL
        SERVICE_URL=$(gcloud run services describe "${SERVICE_NAME}" \
            --region="${REGION}" \
            --project="${PROJECT_ID}" \
            --format='value(status.url)')
        log_info "Service URL: ${SERVICE_URL}"

        # Test health endpoint
        if command -v curl &> /dev/null; then
            log_info "Testing health endpoint..."
            if curl -f "${SERVICE_URL}/health" -o health_response.json 2>&1; then
                log_info "✅ Health check passed"
                cat health_response.json
            else
                log_warning "⚠️  Health check failed (service may still be starting)"
            fi
        fi

        return 0
    else
        log_error "❌ Deployment failed (${deployment_type})"
        if [ -f deploy.log ]; then
            log_error "Deployment errors:"
            tail -n 50 deploy.log >&2
        fi
        return 1
    fi
}

# Main execution flow
main() {
    log_info "=== Cloud Build with Fallback Mechanism ==="
    log_info "Project ID: ${PROJECT_ID}"
    log_info "Commit SHA: ${COMMIT_SHA}"
    log_info "Current Image: ${CURRENT_IMAGE}"
    log_info "Fallback Image: ${FALLBACK_IMAGE}"
    log_info "============================================="

    # Configure Docker for GCR
    log_info "Configuring Docker authentication for GCR"
    gcloud auth configure-docker --quiet

    # Attempt to build current image
    BUILD_SUCCESS=false
    if build_image "${CURRENT_IMAGE}"; then
        BUILD_SUCCESS=true

        # Push the newly built image
        if push_image "${CURRENT_IMAGE}"; then
            # Also push latest tag
            docker push "gcr.io/${PROJECT_ID}/${IMAGE_NAME}:latest" || log_warning "Failed to push latest tag"

            # Tag as stable after successful build and push
            tag_as_stable "${CURRENT_IMAGE}" || log_warning "Failed to tag as stable"

            DEPLOY_IMAGE="${CURRENT_IMAGE}"
            DEPLOYMENT_TYPE="primary"
        else
            log_warning "Build succeeded but push failed, falling back to stable image"
            BUILD_SUCCESS=false
        fi
    fi

    # If build or push failed, use fallback
    if [ "$BUILD_SUCCESS" = false ]; then
        log_warning "=========================================="
        log_warning "PRIMARY BUILD FAILED - USING FALLBACK"
        log_warning "=========================================="

        # Check if fallback image exists
        if check_image_exists "${FALLBACK_IMAGE}"; then
            DEPLOY_IMAGE="${FALLBACK_IMAGE}"
            DEPLOYMENT_TYPE="fallback"
            log_info "Using fallback image: ${FALLBACK_IMAGE}"
        else
            log_error "Fallback image does not exist: ${FALLBACK_IMAGE}"
            log_error "Attempting to use latest tag instead"

            LATEST_IMAGE="gcr.io/${PROJECT_ID}/${IMAGE_NAME}:latest"
            if check_image_exists "${LATEST_IMAGE}"; then
                DEPLOY_IMAGE="${LATEST_IMAGE}"
                DEPLOYMENT_TYPE="fallback-latest"
                log_info "Using latest image: ${LATEST_IMAGE}"
            else
                log_error "No fallback images available. Cannot proceed with deployment."
                log_error "Please fix the build issues or manually specify a valid image."
                exit 1
            fi
        fi
    fi

    # Deploy to Cloud Run
    log_info "Proceeding with deployment..."
    if deploy_to_cloud_run "${DEPLOY_IMAGE}" "${DEPLOYMENT_TYPE}"; then
        log_info "============================================="
        log_info "✅ DEPLOYMENT COMPLETED SUCCESSFULLY"
        log_info "Deployment Type: ${DEPLOYMENT_TYPE}"
        log_info "Image Used: ${DEPLOY_IMAGE}"
        log_info "============================================="

        if [ "${DEPLOYMENT_TYPE}" != "primary" ]; then
            log_warning ""
            log_warning "⚠️  NOTE: Deployment used fallback image"
            log_warning "⚠️  Please investigate and fix the build issues"
            log_warning "⚠️  Review build.log for details"
            log_warning ""
        fi

        exit 0
    else
        log_error "============================================="
        log_error "❌ DEPLOYMENT FAILED"
        log_error "Deployment Type: ${DEPLOYMENT_TYPE}"
        log_error "Image Attempted: ${DEPLOY_IMAGE}"
        log_error "============================================="
        exit 1
    fi
}

# Run main function
main
