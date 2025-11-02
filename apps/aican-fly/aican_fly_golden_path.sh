#!/usr/bin/env bash
# AiCan Fly Golden Path CLI - Flight Booking Platform Automation
# Following industry best practices from Google, AWS, Microsoft, Salesforce, Amadeus
# Implements self-service Golden Path workflows for AiCan Fly platform with Duffel API integration

set -euo pipefail  # Fail fast on errors

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly LOG_DIR="$HOME/.aican_sessions"
readonly LOG_FILE="$LOG_DIR/aican_fly_golden_path.log"
readonly NOTION_MCP_TOKEN="${NOTION_MCP_TOKEN:-}"
readonly NOTION_DB_ID="${NOTION_DB_ID:-}"
readonly CLI_MODEL="claude-sonnet-4"
readonly FLY_PORT="${FLY_PORT:-3007}"
readonly HEALTH_ENDPOINT="http://localhost:$FLY_PORT/api/health"
readonly DUFFEL_ACCESS_TOKEN="${DUFFEL_ACCESS_TOKEN:-}"
readonly DUFFEL_ENV="${DUFFEL_ENV:-test}"

# AiCan Fly specific configuration
readonly CURRENT_PORT=$(lsof -ti:3003 >/dev/null 2>&1 && echo "3003" || echo "$FLY_PORT")
readonly ACTIVE_HEALTH_ENDPOINT="http://localhost:$CURRENT_PORT/api/health"

# Colors for output
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m' # No Color

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Enhanced logging function with structured format
log_to_notion() {
  local stage="$1"
  local detail="$2"
  local status="${3:-INFO}"
  local ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  
  # Local logging
  echo "$ts | $status | $stage | $detail" >> "$LOG_FILE"
  
  # Console output with colors
  case "$status" in
    "SUCCESS") echo -e "${GREEN}✅ $stage: $detail${NC}" ;;
    "ERROR")   echo -e "${RED}❌ $stage: $detail${NC}" ;;
    "WARNING") echo -e "${YELLOW}⚠️  $stage: $detail${NC}" ;;
    *)         echo -e "${BLUE}ℹ️  $stage: $detail${NC}" ;;
  esac
  
  # Notion logging (if configured)
  if [[ -n "$NOTION_MCP_TOKEN" && -n "$NOTION_DB_ID" ]]; then
    local notion_payload
    notion_payload=$(jq -n \
      --arg ts "$ts" \
      --arg stage "$stage" \
      --arg detail "$detail" \
      --arg status "$status" \
      '{
        parent: { database_id: env.NOTION_DB_ID },
        properties: {
          Timestamp: { date: { start: $ts }},
          Stage: { select: { name: $stage }},
          Status: { select: { name: $status }},
          Details: { rich_text: [{ text: { content: $detail } }] }
        }
      }')
    
    # Attempt to log to Notion (non-blocking)
    timeout 5s claude --model="$CLI_MODEL" --output-format=json \
      --permission-prompt-tool notion <<< "$notion_payload" 2>/dev/null || true
  fi
}

# Health check with retry logic for AiCan Fly
check_health() {
  local retries=5
  local delay=2
  local endpoint="${ACTIVE_HEALTH_ENDPOINT}"
  
  for ((i=1; i<=retries; i++)); do
    if curl -sf "$endpoint" >/dev/null 2>&1; then
      log_to_notion "HealthCheck" "AiCan Fly health endpoint responding on port $CURRENT_PORT" "SUCCESS"
      return 0
    fi
    
    if [[ $i -eq $retries ]]; then
      log_to_notion "HealthCheck" "Health endpoint failed after $retries attempts" "ERROR"
      return 1
    fi
    
    log_to_notion "HealthCheck" "Attempt $i/$retries failed, retrying in ${delay}s" "WARNING"
    sleep $delay
  done
}

# Enhanced start command with dependency checks
start_devapp() {
  log_to_notion "StartDevApp" "Initializing DevApp development server" "INFO"
  
  # Dependency checks
  if ! command -v npm >/dev/null 2>&1; then
    log_to_notion "StartDevApp" "npm not found - please install Node.js" "ERROR"
    exit 1
  fi
  
  if [[ ! -f "package.json" ]]; then
    log_to_notion "StartDevApp" "package.json not found - are you in the DevApp directory?" "ERROR"
    exit 1
  fi
  
  # Kill existing processes on port
  if lsof -ti:$DEVAPP_PORT >/dev/null 2>&1; then
    log_to_notion "StartDevApp" "Killing existing process on port $DEVAPP_PORT" "WARNING"
    lsof -ti:$DEVAPP_PORT | xargs kill -9 2>/dev/null || true
    sleep 2
  fi
  
  # Clean build cache
  rm -rf .next 2>/dev/null || true
  
  # Start development server
  log_to_notion "StartDevApp" "Starting Next.js development server on port $DEVAPP_PORT" "INFO"
  PORT=$DEVAPP_PORT npm run dev > "$LOG_DIR/devapp_server.log" 2>&1 &
  local server_pid=$!
  
  # Wait for server to be ready
  local ready=false
  for ((i=1; i<=30; i++)); do
    if check_health 2>/dev/null; then
      ready=true
      break
    fi
    sleep 1
  done
  
  if [[ "$ready" == "true" ]]; then
    echo $server_pid > "$LOG_DIR/devapp.pid"
    log_to_notion "StartDevApp" "DevApp server started successfully (PID: $server_pid)" "SUCCESS"
    echo -e "${GREEN}🚀 DevApp running at http://localhost:$DEVAPP_PORT${NC}"
  else
    kill $server_pid 2>/dev/null || true
    log_to_notion "StartDevApp" "DevApp server failed to start within 30 seconds" "ERROR"
    exit 1
  fi
}

# Stop DevApp server
stop_devapp() {
  log_to_notion "StopDevApp" "Stopping DevApp development server" "INFO"
  
  if [[ -f "$LOG_DIR/devapp.pid" ]]; then
    local pid=$(cat "$LOG_DIR/devapp.pid")
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid"
      log_to_notion "StopDevApp" "DevApp server stopped (PID: $pid)" "SUCCESS"
    else
      log_to_notion "StopDevApp" "DevApp server was not running" "WARNING"
    fi
    rm -f "$LOG_DIR/devapp.pid"
  else
    # Fallback: kill by port
    if lsof -ti:$DEVAPP_PORT >/dev/null 2>&1; then
      lsof -ti:$DEVAPP_PORT | xargs kill -9
      log_to_notion "StopDevApp" "Killed processes on port $DEVAPP_PORT" "SUCCESS"
    else
      log_to_notion "StopDevApp" "No DevApp server running on port $DEVAPP_PORT" "WARNING"
    fi
  fi
}

# Enhanced testing with coverage reporting
test_devapp() {
  log_to_notion "TestStart" "Executing DevApp test suite" "INFO"
  
  local start_time=$(date +%s)
  local test_output_file="$LOG_DIR/test_results.log"
  
  # Run tests with timeout
  if timeout 300 npm test > "$test_output_file" 2>&1; then
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    local test_count=$(grep -c "✓" "$test_output_file" || echo "0")
    
    log_to_notion "TestEnd" "Tests completed: $test_count passed in ${duration}s" "SUCCESS"
    
    # Display test summary
    echo -e "${GREEN}Test Results Summary:${NC}"
    grep -E "(passing|failing|pending)" "$test_output_file" || echo "Test summary not available"
  else
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    log_to_notion "TestEnd" "Tests failed or timed out after ${duration}s" "ERROR"
    echo -e "${RED}Tests failed. Check $test_output_file for details.${NC}"
    exit 1
  fi
}

# Enhanced health check with detailed reporting
health_devapp() {
  log_to_notion "HealthCheck" "Performing comprehensive DevApp health check" "INFO"
  
  echo -e "${BLUE}DevApp Health Status:${NC}"
  
  # Server health
  if check_health; then
    echo -e "${GREEN}✅ Server: Healthy${NC}"
    
    # Get health details
    local health_data=$(curl -s "$HEALTH_ENDPOINT" | jq -r '.' 2>/dev/null || echo "{}")
    echo "   Status: $(echo "$health_data" | jq -r '.status // "unknown"')"
    echo "   Uptime: $(echo "$health_data" | jq -r '.uptime // "unknown"')s"
    echo "   Memory: $(echo "$health_data" | jq -r '.memory.used // "unknown"')MB used"
  else
    echo -e "${RED}❌ Server: Unhealthy${NC}"
  fi
  
  # Flight booking API endpoints check
  local endpoints=("/api/health" "/api/flights" "/api/bookings")
  for endpoint in "${endpoints[@]}"; do
    if curl -sf "http://localhost:$CURRENT_PORT$endpoint" >/dev/null 2>&1; then
      echo -e "${GREEN}✅ API $endpoint: OK${NC}"
    else
      echo -e "${RED}❌ API $endpoint: Failed${NC}"
    fi
  done
  
  # Duffel API integration check
  if [[ -n "$DUFFEL_ACCESS_TOKEN" ]]; then
    if curl -sf "https://api.duffel.com/air/airlines" \
      -H "Authorization: Bearer $DUFFEL_ACCESS_TOKEN" \
      -H "Accept: application/json" >/dev/null 2>&1; then
      echo -e "${GREEN}✅ Duffel API: Connected${NC}"
    else
      echo -e "${RED}❌ Duffel API: Connection failed${NC}"
    fi
  else
    echo -e "${YELLOW}⚠️  Duffel API: Token not configured${NC}"
  fi
  
  # Static assets check
  if curl -sf "http://localhost:$CURRENT_PORT/manifest.json" >/dev/null 2>&1; then
    echo -e "${GREEN}✅ PWA Manifest: OK${NC}"
  else
    echo -e "${RED}❌ PWA Manifest: Failed${NC}"
  fi
  
  log_to_notion "HealthCheck" "Health check completed" "SUCCESS"
}

# Enhanced deployment with pre-checks
deploy_devapp() {
  log_to_notion "DeployStart" "Starting DevApp deployment to Vercel" "INFO"
  
  # Pre-deployment checks
  if ! command -v vercel >/dev/null 2>&1; then
    log_to_notion "DeployStart" "Vercel CLI not found - installing..." "WARNING"
    npm install -g vercel
  fi
  
  # Check git status
  if [[ -n "$(git status --porcelain 2>/dev/null)" ]]; then
    log_to_notion "DeployStart" "Uncommitted changes detected - committing..." "WARNING"
    git add .
    git commit -m "DevApp deployment - $(date)"
  fi
  
  # Run tests before deployment
  log_to_notion "DeployStart" "Running pre-deployment tests" "INFO"
  if ! npm test >/dev/null 2>&1; then
    log_to_notion "DeployStart" "Pre-deployment tests failed - aborting deployment" "ERROR"
    exit 1
  fi
  
  # Deploy to Vercel
  local deploy_output_file="$LOG_DIR/deploy_results.log"
  if vercel --prod --yes > "$deploy_output_file" 2>&1; then
    local deploy_url=$(tail -n 1 "$deploy_output_file" | grep -o 'https://[^[:space:]]*' || echo "URL not found")
    log_to_notion "DeployEnd" "Deployment successful: $deploy_url" "SUCCESS"
    echo -e "${GREEN}🚀 Deployment successful!${NC}"
    echo -e "${GREEN}URL: $deploy_url${NC}"
  else
    log_to_notion "DeployEnd" "Deployment failed - check logs" "ERROR"
    echo -e "${RED}Deployment failed. Check $deploy_output_file for details.${NC}"
    exit 1
  fi
}

# Status overview
status_devapp() {
  echo -e "${BLUE}DevApp Status Overview:${NC}"
  
  # Server status
  if [[ -f "$LOG_DIR/devapp.pid" ]] && kill -0 "$(cat "$LOG_DIR/devapp.pid")" 2>/dev/null; then
    echo -e "${GREEN}✅ Server: Running (PID: $(cat "$LOG_DIR/devapp.pid"))${NC}"
  else
    echo -e "${RED}❌ Server: Not running${NC}"
  fi
  
  # Port status
  if lsof -ti:$DEVAPP_PORT >/dev/null 2>&1; then
    echo -e "${GREEN}✅ Port $DEVAPP_PORT: In use${NC}"
  else
    echo -e "${YELLOW}⚠️  Port $DEVAPP_PORT: Available${NC}"
  fi
  
  # Recent logs
  echo -e "${BLUE}Recent Activity:${NC}"
  if [[ -f "$LOG_FILE" ]]; then
    tail -n 5 "$LOG_FILE" | while IFS='|' read -r timestamp status stage detail; do
      case "$status" in
        *SUCCESS*) echo -e "${GREEN}$timestamp | $stage:${NC} $detail" ;;
        *ERROR*)   echo -e "${RED}$timestamp | $stage:${NC} $detail" ;;
        *WARNING*) echo -e "${YELLOW}$timestamp | $stage:${NC} $detail" ;;
        *)         echo -e "${BLUE}$timestamp | $stage:${NC} $detail" ;;
      esac
    done
  else
    echo "No recent activity"
  fi
}

# Help documentation
show_help() {
  echo -e "${BLUE}AiCan Fly Golden Path CLI${NC}"
  echo "Enterprise development automation for AiCan Fly Flight Booking Platform"
  echo
  echo -e "${YELLOW}Usage:${NC} $0 {start|stop|test|health|deploy|status|help}"
  echo
  echo -e "${YELLOW}Commands:${NC}"
  echo "  start   - Start DevApp development server with health checks"
  echo "  stop    - Stop DevApp development server gracefully"
  echo "  test    - Run comprehensive test suite with reporting"
  echo "  health  - Perform detailed health check of all services"
  echo "  deploy  - Deploy to Vercel with pre-deployment validation"
  echo "  status  - Show current DevApp status and recent activity"
  echo "  help    - Show this help message"
  echo
  echo -e "${YELLOW}Environment Variables:${NC}"
  echo "  PORT                - DevApp server port (default: 3000)"
  echo "  NOTION_MCP_TOKEN   - Notion integration token (optional)"
  echo "  NOTION_DB_ID       - Notion database ID (optional)"
  echo
  echo -e "${YELLOW}Logs:${NC}"
  echo "  Golden Path: $LOG_FILE"
  echo "  Server Output: $LOG_DIR/devapp_server.log"
  echo "  Test Results: $LOG_DIR/test_results.log"
  echo "  Deploy Results: $LOG_DIR/deploy_results.log"
}

# Main command dispatcher
main() {
  case "${1:-help}" in
    start)
      start_devapp
      ;;
    stop)
      stop_devapp
      ;;
    test)
      test_devapp
      ;;
    health)
      health_devapp
      ;;
    deploy)
      deploy_devapp
      ;;
    status)
      status_devapp
      ;;
    help|--help|-h)
      show_help
      ;;
    *)
      echo -e "${RED}Error: Unknown command '$1'${NC}"
      echo "Run '$0 help' for usage information."
      exit 1
      ;;
  esac
}

# Initialize logging
log_to_notion "GoldenPathCLI" "DevApp Golden Path CLI initialized" "INFO"

# Execute main function with all arguments
main "$@"