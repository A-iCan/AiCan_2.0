#!/usr/bin/env bash
# Tu Orchestrator Local Cloud Development Setup
# Quick deployment for immediate Fly development work

set -euo pipefail

readonly GREEN='\033[0;32m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m'

log() {
  echo -e "${BLUE}[$(date +"%H:%M:%S")] $1${NC}"
}

success() {
  echo -e "${GREEN}[$(date +"%H:%M:%S")] ✅ $1${NC}"
}

main() {
  log "🚀 Starting Tu Orchestrator Local Cloud Setup"

  # Check if Docker is running
  if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
  fi

  cd "$(dirname "$0")"

  # Build and start services
  log "Building Tu Orchestrator container..."
  docker-compose build

  log "Starting Tu Orchestrator cloud services..."
  docker-compose up -d

  # Wait for services to be ready
  log "Waiting for services to initialize..."
  sleep 10

  # Check health
  local max_attempts=12
  local attempt=1

  while [[ $attempt -le $max_attempts ]]; do
    if curl -s http://localhost:8104/health >/dev/null 2>&1; then
      success "Tu Orchestrator is healthy!"
      break
    fi

    log "Waiting for Tu Orchestrator... (${attempt}/${max_attempts})"
    sleep 5
    attempt=$((attempt + 1))
  done

  if [[ $attempt -gt $max_attempts ]]; then
    echo "❌ Tu Orchestrator failed to start"
    echo "📋 Checking logs..."
    docker-compose logs tu-orchestrator
    exit 1
  fi

  # Show status
  success "🎉 Tu Orchestrator Local Cloud Ready!"
  echo ""
  echo "📊 Service Endpoints:"
  echo "  Health Check:     http://localhost:8104/health"
  echo "  LLM Orchestrator: http://localhost:8110/orchestrate"
  echo "  Code Quality:     http://localhost:8101/analyze"
  echo "  Agent Management: http://localhost:8104/agents"
  echo "  Load Balancer:    http://localhost/health"
  echo ""
  echo "🔧 Management Commands:"
  echo "  View logs:    docker-compose logs -f"
  echo "  Restart:      docker-compose restart"
  echo "  Stop:         docker-compose down"
  echo "  88/88 Tests:  docker-compose exec tu-orchestrator ./bin/tu test 88"
  echo ""

  # Test agent connectivity
  log "Testing agent connectivity..."

  if curl -s http://localhost:8104/health | grep -q "active"; then
    success "✅ General Purpose Agent: Online"
  fi

  if curl -s http://localhost:8110/health >/dev/null 2>&1; then
    success "✅ LLM Orchestrator: Online"
  fi

  if curl -s http://localhost:8101/health >/dev/null 2>&1; then
    success "✅ Code Quality Agent: Online"
  fi

  echo ""
  success "Tu Orchestrator is ready for Fly development work!"
  success "You can now integrate this with your Fly application."
}

# Function to show service logs
logs() {
  docker-compose logs -f "$@"
}

# Function to run 88/88 tests in cloud environment
test_88() {
  log "Running 88/88 test suite in cloud environment..."
  docker-compose exec tu-orchestrator ./bin/tu test 88
}

# Function to restart services
restart() {
  log "Restarting Tu Orchestrator services..."
  docker-compose restart
  success "Services restarted"
}

# Function to stop services
stop() {
  log "Stopping Tu Orchestrator services..."
  docker-compose down
  success "Services stopped"
}

# Function to show status
status() {
  docker-compose ps
  echo ""
  echo "Health checks:"
  curl -s http://localhost:8104/health && echo ""
  curl -s http://localhost/health && echo ""
}

# Handle command line arguments
case "${1:-start}" in
  start)
    main
    ;;
  logs)
    logs "${@:2}"
    ;;
  test)
    test_88
    ;;
  restart)
    restart
    ;;
  stop)
    stop
    ;;
  status)
    status
    ;;
  *)
    echo "Usage: $0 {start|logs|test|restart|stop|status}"
    exit 1
    ;;
esac
