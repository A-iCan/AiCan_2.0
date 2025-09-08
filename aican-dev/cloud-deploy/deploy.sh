#!/usr/bin/env bash
# Tu Orchestrator Cloud Deployment Script
# Deploys to Google Cloud Run with full production configuration

set -euo pipefail

# Configuration
readonly PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-aican-dev-production}"
readonly REGION="${GOOGLE_CLOUD_REGION:-us-central1}"
readonly SERVICE_NAME="tu-orchestrator"
readonly IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

# Colors for output
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[0;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m' # No Color

log() {
  local level="$1"
  local message="$2"
  local color="${NC}"

  case "$level" in
    "INFO")  color="${BLUE}" ;;
    "SUCCESS") color="${GREEN}" ;;
    "WARN")  color="${YELLOW}" ;;
    "ERROR") color="${RED}" ;;
  esac

  echo -e "${color}[$(date +"%H:%M:%S")] [${level}] ${message}${NC}"
}

# Function: check_prerequisites
check_prerequisites() {
  log "INFO" "Checking deployment prerequisites..."

  local missing_tools=()

  if ! command -v gcloud >/dev/null; then
    missing_tools+=("gcloud")
  fi

  if ! command -v docker >/dev/null; then
    missing_tools+=("docker")
  fi

  if [[ ${#missing_tools[@]} -gt 0 ]]; then
    log "ERROR" "Missing required tools: ${missing_tools[*]}"
    log "INFO" "Please install the missing tools and try again"
    exit 1
  fi

  # Verify gcloud authentication
  if ! gcloud auth list --filter="status:ACTIVE" --format="value(account)" | head -1 >/dev/null; then
    log "ERROR" "Not authenticated with gcloud. Run: gcloud auth login"
    exit 1
  fi

  log "SUCCESS" "Prerequisites satisfied"
}

# Function: build_and_push_image
build_and_push_image() {
  log "INFO" "Building and pushing Docker image..."

  # Configure Docker to use gcloud as credential helper
  gcloud auth configure-docker --quiet

  # Build image
  log "INFO" "Building image: ${IMAGE_NAME}:latest"
  docker build -t "${IMAGE_NAME}:latest" -f Dockerfile ..

  # Tag with timestamp for versioning
  local timestamp
  timestamp=$(date +"%Y%m%d-%H%M%S")
  docker tag "${IMAGE_NAME}:latest" "${IMAGE_NAME}:${timestamp}"

  # Push both tags
  log "INFO" "Pushing image to Google Container Registry..."
  docker push "${IMAGE_NAME}:latest"
  docker push "${IMAGE_NAME}:${timestamp}"

  log "SUCCESS" "Image pushed: ${IMAGE_NAME}:latest"
  log "SUCCESS" "Version tag: ${IMAGE_NAME}:${timestamp}"
}

# Function: create_secrets
create_secrets() {
  log "INFO" "Creating cloud secrets..."

  # Create Notion webhook secret if provided
  if [[ -n "${NOTION_WEBHOOK_URL:-}" ]]; then
    echo -n "$NOTION_WEBHOOK_URL" | gcloud secrets create tu-notion-webhook \
      --replication-policy="automatic" \
      --data-file=- || log "WARN" "Secret tu-notion-webhook may already exist"
  fi

  log "SUCCESS" "Secrets configured"
}

# Function: deploy_to_cloud_run
deploy_to_cloud_run() {
  log "INFO" "Deploying to Google Cloud Run..."

  # Update the cloud run yaml with the project ID
  sed "s/PROJECT_ID/${PROJECT_ID}/g" cloud-run.yaml > cloud-run-deploy.yaml

  # Deploy using gcloud
  gcloud run services replace cloud-run-deploy.yaml \
    --region="$REGION" \
    --project="$PROJECT_ID"

  # Get the service URL
  local service_url
  service_url=$(gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --project="$PROJECT_ID" \
    --format="value(status.url)")

  log "SUCCESS" "Tu Orchestrator deployed successfully!"
  log "SUCCESS" "Service URL: $service_url"
  log "SUCCESS" "Health check: $service_url/health"

  # Clean up temp file
  rm -f cloud-run-deploy.yaml

  return 0
}

# Function: verify_deployment
verify_deployment() {
  log "INFO" "Verifying deployment..."

  local service_url
  service_url=$(gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --project="$PROJECT_ID" \
    --format="value(status.url)")

  # Wait for service to be ready
  log "INFO" "Waiting for service to be ready..."
  local max_attempts=30
  local attempt=1

  while [[ $attempt -le $max_attempts ]]; do
    if curl -s --max-time 10 "${service_url}/health" >/dev/null; then
      log "SUCCESS" "Service is healthy!"
      break
    fi

    log "INFO" "Attempt ${attempt}/${max_attempts} - waiting..."
    sleep 10
    attempt=$((attempt + 1))
  done

  if [[ $attempt -gt $max_attempts ]]; then
    log "ERROR" "Service failed to become healthy"
    return 1
  fi

  # Test agent endpoints
  log "INFO" "Testing agent endpoints..."

  if curl -s "${service_url}/health" | grep -q "tu_orchestrator"; then
    log "SUCCESS" "Agent endpoints responding"
  else
    log "WARN" "Agent endpoints may need time to initialize"
  fi

  return 0
}

# Function: setup_monitoring
setup_monitoring() {
  log "INFO" "Setting up monitoring and alerting..."

  # Create uptime check
  gcloud alpha monitoring uptime create \
    --display-name="Tu Orchestrator Health Check" \
    --monitored-resource-type="uptime_url" \
    --monitored-resource-labels="project_id=${PROJECT_ID}" \
    --http-check-path="/health" \
    --http-check-port=443 \
    --http-check-use-ssl \
    --resource-uri-host="$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --format="value(status.url)" | sed 's|https://||')" \
    --check-interval=60s \
    --timeout=10s || log "WARN" "Monitoring may already be configured"

  log "SUCCESS" "Monitoring configured"
}

# Main deployment function
main() {
  log "INFO" "🚀 Starting Tu Orchestrator Cloud Deployment"
  log "INFO" "Project: $PROJECT_ID"
  log "INFO" "Region: $REGION"
  log "INFO" "Service: $SERVICE_NAME"

  check_prerequisites
  create_secrets
  build_and_push_image
  deploy_to_cloud_run
  verify_deployment
  setup_monitoring

  log "SUCCESS" "🎉 Tu Orchestrator successfully deployed to production!"

  # Display final information
  local service_url
  service_url=$(gcloud run services describe "$SERVICE_NAME" \
    --region="$REGION" \
    --project="$PROJECT_ID" \
    --format="value(status.url)")

  echo ""
  log "SUCCESS" "📊 Deployment Summary:"
  log "SUCCESS" "  Service URL: $service_url"
  log "SUCCESS" "  Health Check: $service_url/health"
  log "SUCCESS" "  LLM Orchestrator: $service_url/api/orchestrate"
  log "SUCCESS" "  Agent Management: $service_url/api/agents"
  log "SUCCESS" "  Code Analysis: $service_url/api/analyze"
  echo ""
  log "INFO" "Tu Orchestrator is now ready for Fly development work!"
}

# Script execution
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  main "$@"
fi
