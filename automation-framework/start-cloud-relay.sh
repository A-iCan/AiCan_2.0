#!/bin/bash

# AiCan Cloud Relay Automation Startup Script
# Launches the complete automation pipeline

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
PID_DIR="$PROJECT_ROOT/.pids"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1" >&2
}

success() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')] SUCCESS:${NC} $1"
}

warning() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"
}

# Create necessary directories
mkdir -p "$LOG_DIR" "$PID_DIR"

log "🚀 Starting AiCan Cloud Relay Automation System..."

# Check prerequisites
log "🔍 Checking prerequisites..."

# Check Node.js
if ! command -v node &> /dev/null; then
    error "Node.js is required but not installed"
    exit 1
fi

NODE_VERSION=$(node -v)
log "✅ Node.js version: $NODE_VERSION"

# Check npm packages
if [ ! -d "$PROJECT_ROOT/node_modules" ]; then
    warning "Node modules not found. Installing..."
    cd "$PROJECT_ROOT"
    npm install express ws
    cd "$SCRIPT_DIR"
fi

# Check Python packages for LangGraph
if ! python3 -c "import langgraph" &> /dev/null; then
    warning "LangGraph not found. Installing..."
    pip3 install langgraph httpx pydantic
fi

# Function to start a service
start_service() {
    local service_name=$1
    local start_command=$2
    local log_file="$LOG_DIR/$service_name.log"
    local pid_file="$PID_DIR/$service_name.pid"
    
    log "Starting $service_name..."
    
    # Kill existing process if running
    if [ -f "$pid_file" ]; then
        local existing_pid=$(cat "$pid_file")
        if kill -0 "$existing_pid" 2>/dev/null; then
            warning "$service_name is already running (PID: $existing_pid). Stopping..."
            kill "$existing_pid" || true
            sleep 2
        fi
        rm -f "$pid_file"
    fi
    
    # Start the service
    eval "$start_command" > "$log_file" 2>&1 &
    local service_pid=$!
    echo "$service_pid" > "$pid_file"
    
    # Verify it started
    sleep 2
    if kill -0 "$service_pid" 2>/dev/null; then
        success "$service_name started successfully (PID: $service_pid)"
        log "📋 Logs: tail -f $log_file"
    else
        error "$service_name failed to start. Check logs: $log_file"
        return 1
    fi
}

# Function to check service health
check_service_health() {
    local service_name=$1
    local health_url=$2
    local max_attempts=10
    local attempt=1
    
    log "🏥 Checking $service_name health..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s -f "$health_url" > /dev/null 2>&1; then
            success "$service_name is healthy"
            return 0
        fi
        
        warning "$service_name health check failed (attempt $attempt/$max_attempts)"
        sleep 3
        ((attempt++))
    done
    
    error "$service_name failed health checks"
    return 1
}

# Start MCP Cloud Relay Server
log "🌐 Starting MCP Cloud Relay Server..."
start_service "mcp-relay" "cd '$SCRIPT_DIR' && node mcp-cloud-relay.js"

# Wait for MCP server to be ready
check_service_health "MCP Relay" "http://localhost:8888/health"

# Check if n8n is running
log "🔄 Checking n8n status..."
if ! pgrep -f "n8n" > /dev/null; then
    warning "n8n is not running. Please start it manually:"
    echo "   cd $PROJECT_ROOT && DB_TYPE=sqlite DB_SQLITE_DATABASE=database.sqlite n8n start"
    echo
    echo "Then import the workflow:"
    echo "   1. Open n8n at http://localhost:5678"
    echo "   2. Import workflow from: $SCRIPT_DIR/n8n-aican-workflows.json"
    echo
else
    success "n8n is already running"
fi

# Test the system
log "🧪 Testing the automation system..."

# Test MCP relay health
if curl -s "http://localhost:8888/health" | jq -e '.status == "healthy"' > /dev/null 2>&1; then
    success "MCP Relay health check passed"
else
    error "MCP Relay health check failed"
fi

# Test a simple command
log "Testing simple command execution..."
TEST_RESPONSE=$(curl -s -X POST "http://localhost:8888/execute" \
    -H "Content-Type: application/json" \
    -d '{"command": "echo \"Cloud Relay Test Successful\""}')

if echo "$TEST_RESPONSE" | jq -e '.success == true' > /dev/null 2>&1; then
    success "Command execution test passed"
    log "Response: $(echo "$TEST_RESPONSE" | jq -r '.output // .command')"
else
    warning "Command execution test failed or needs terminal focus"
    log "Response: $TEST_RESPONSE"
fi

# Display system status
log "📊 System Status Summary:"
echo
echo "🔧 Services:"
echo "   MCP Cloud Relay: http://localhost:8888"
echo "   n8n Workflows:   http://localhost:5678"
echo
echo "📁 Important Files:"
echo "   Logs:     $LOG_DIR/"
echo "   PIDs:     $PID_DIR/"
echo "   Workflows: $SCRIPT_DIR/n8n-aican-workflows.json"
echo
echo "🌐 API Endpoints:"
echo "   Health:    GET  http://localhost:8888/health"
echo "   Execute:   POST http://localhost:8888/execute"
echo "   Scaffold:  POST http://localhost:8888/aican/scaffold"
echo "   Deploy:    POST http://localhost:8888/aican/deploy"
echo "   Test:      POST http://localhost:8888/aican/test"
echo "   Output:    GET  http://localhost:8888/output/20"
echo
echo "🧪 Test Commands:"
echo "   curl http://localhost:8888/health"
echo "   curl -X POST http://localhost:8888/execute -H 'Content-Type: application/json' -d '{\"command\": \"echo Hello\"}'"
echo
echo "📖 Usage Examples:"
echo "   # Scaffold a new feature"
echo "   curl -X POST http://localhost:8888/aican/scaffold \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"params\": {\"featureName\": \"user-auth\"}}'"
echo
echo "   # Run tests"
echo "   curl -X POST http://localhost:8888/aican/test \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"params\": {\"testSuite\": \"all\"}}'"

# Create stop script
cat > "$SCRIPT_DIR/stop-cloud-relay.sh" << 'EOF'
#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_DIR="$PROJECT_ROOT/.pids"

echo "🛑 Stopping AiCan Cloud Relay services..."

for pid_file in "$PID_DIR"/*.pid; do
    if [ -f "$pid_file" ]; then
        service_name=$(basename "$pid_file" .pid)
        pid=$(cat "$pid_file")
        
        if kill -0 "$pid" 2>/dev/null; then
            echo "Stopping $service_name (PID: $pid)..."
            kill "$pid"
            sleep 2
            
            # Force kill if still running
            if kill -0 "$pid" 2>/dev/null; then
                echo "Force stopping $service_name..."
                kill -9 "$pid"
            fi
        fi
        
        rm -f "$pid_file"
    fi
done

echo "✅ All services stopped"
EOF

chmod +x "$SCRIPT_DIR/stop-cloud-relay.sh"

success "🎉 AiCan Cloud Relay Automation System is ready!"
log "To stop all services: $SCRIPT_DIR/stop-cloud-relay.sh"