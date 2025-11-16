#!/bin/bash
# AiCan Supervisor-based Docker Deployment Script
# Purpose: Deploy AiCan agents using Supervisor in Docker containers
# Usage: ./deployment/docker/deploy_supervisor.sh [start|stop|restart|status|logs]
#
# Best Practices:
# - Google Cloud Run / AWS ECS compatible
# - Health check endpoint for orchestrators
# - Zero-downtime deployment support
# - Graceful shutdown handling

set -euo pipefail

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
IMAGE_NAME="aican/master-agents"
IMAGE_TAG="${IMAGE_TAG:-latest}"
CONTAINER_NAME="aican-master-agents"
HEALTH_PORT=8080
API_PORT=8000

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

# Build Docker image
build_image() {
    log "Building Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"

    cd "${PROJECT_ROOT}"

    # Use multi-stage Dockerfile for optimized build
    docker build \
        -f deployment/docker/Dockerfile.persistence \
        -t "${IMAGE_NAME}:${IMAGE_TAG}" \
        --build-arg BUILD_DATE="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
        --build-arg VCS_REF="$(git rev-parse --short HEAD 2>/dev/null || echo 'unknown')" \
        .

    log "✓ Image built successfully"
}

# Start container
start_container() {
    log "Starting AiCan agent container..."

    # Check if container already exists
    if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        warn "Container ${CONTAINER_NAME} already exists. Removing..."
        docker rm -f "${CONTAINER_NAME}"
    fi

    # Run container with Supervisor
    docker run -d \
        --name "${CONTAINER_NAME}" \
        --restart unless-stopped \
        -p "${HEALTH_PORT}:8080" \
        -p "${API_PORT}:8000" \
        -v "${PROJECT_ROOT}/.aican:/app/.aican" \
        -v "${PROJECT_ROOT}/logs:/app/logs" \
        -e PYTHONUNBUFFERED=1 \
        -e LOG_LEVEL=INFO \
        --health-cmd="curl -f http://localhost:8080/health/ready || exit 1" \
        --health-interval=30s \
        --health-timeout=10s \
        --health-retries=3 \
        --health-start-period=40s \
        "${IMAGE_NAME}:${IMAGE_TAG}"

    log "✓ Container started: ${CONTAINER_NAME}"

    # Wait for health check
    log "Waiting for container to be healthy..."
    sleep 10

    if docker inspect --format='{{.State.Health.Status}}' "${CONTAINER_NAME}" | grep -q "healthy"; then
        log "✓ Container is healthy!"
    else
        warn "Container may not be fully healthy yet. Check logs with: $0 logs"
    fi
}

# Stop container
stop_container() {
    log "Stopping AiCan agent container..."

    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        # Graceful shutdown (30s timeout)
        docker stop -t 30 "${CONTAINER_NAME}"
        log "✓ Container stopped"
    else
        warn "Container ${CONTAINER_NAME} is not running"
    fi
}

# Restart container
restart_container() {
    stop_container
    start_container
}

# Show status
show_status() {
    log "AiCan Agent Container Status:"
    echo ""

    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        docker ps --filter "name=${CONTAINER_NAME}" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
        echo ""

        log "Health status:"
        docker inspect --format='{{.State.Health.Status}}' "${CONTAINER_NAME}" || echo "No health check configured"
        echo ""

        log "Resource usage:"
        docker stats --no-stream "${CONTAINER_NAME}"
        echo ""

        log "Supervisor status (inside container):"
        docker exec "${CONTAINER_NAME}" supervisorctl status || true
    else
        warn "Container ${CONTAINER_NAME} is not running"
    fi
}

# Show logs
show_logs() {
    if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        log "Streaming logs from ${CONTAINER_NAME} (Ctrl+C to exit)..."
        docker logs -f "${CONTAINER_NAME}"
    else
        error "Container ${CONTAINER_NAME} does not exist"
        exit 1
    fi
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Main script
case "${1:-start}" in
    build)
        build_image
        ;;
    start)
        build_image
        start_container
        show_status
        ;;
    stop)
        stop_container
        ;;
    restart)
        restart_container
        show_status
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    *)
        echo "Usage: $0 [build|start|stop|restart|status|logs]"
        echo ""
        echo "Commands:"
        echo "  build   - Build Docker image only"
        echo "  start   - Build and start container"
        echo "  stop    - Stop container gracefully"
        echo "  restart - Restart container"
        echo "  status  - Show container and service status"
        echo "  logs    - Stream container logs"
        exit 1
        ;;
esac
