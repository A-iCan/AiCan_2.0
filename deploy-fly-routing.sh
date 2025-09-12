#!/bin/bash

# Deploy Fly.io Routing Gateway with Compromise Detection
# This script sets up the complete routing system

set -e

echo "🚀 Deploying Fly.io Routing Gateway with Compromise Detection..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Fly CLI is installed
check_fly_cli() {
    if ! command -v fly &> /dev/null; then
        print_error "Fly CLI is not installed. Please install it first:"
        echo "curl -L https://fly.io/install.sh | sh"
        exit 1
    fi
    print_success "Fly CLI is installed"
}

# Check if Node.js is installed
check_node() {
    if ! command -v node &> /dev/null; then
        print_error "Node.js is not installed. Please install it first."
        exit 1
    fi
    print_success "Node.js is installed"
}

# Install required npm packages
install_dependencies() {
    print_status "Installing required dependencies..."
    
    if [ ! -f "package.json" ]; then
        print_status "Creating package.json..."
        cat > package.json << EOF
{
  "name": "aican-fly-routing-gateway",
  "version": "1.0.0",
  "description": "Fly.io Routing Gateway with Compromise Detection",
  "main": "fly-routing-gateway.js",
  "scripts": {
    "start": "node fly-routing-gateway.js",
    "dev": "node fly-routing-gateway.js",
    "deploy": "fly deploy"
  },
  "dependencies": {
    "express": "^4.18.2",
    "http-proxy-middleware": "^2.0.6"
  },
  "engines": {
    "node": ">=18.0.0"
  }
}
EOF
    fi
    
    npm install express http-proxy-middleware
    print_success "Dependencies installed"
}

# Create logs directory
create_logs_directory() {
    print_status "Creating logs directory..."
    mkdir -p logs
    print_success "Logs directory created"
}

# Deploy to Fly.io
deploy_to_fly() {
    print_status "Deploying to Fly.io..."
    
    # Check if app exists
    if fly apps list | grep -q "aican-s2"; then
        print_status "App exists, updating..."
        fly deploy
    else
        print_status "Creating new app..."
        fly launch --no-deploy
        fly deploy
    fi
    
    print_success "Deployed to Fly.io"
}

# Start local routing gateway
start_local_gateway() {
    print_status "Starting local routing gateway..."
    
    # Kill existing processes
    pkill -f "fly-routing-gateway.js" || true
    
    # Start the gateway
    nohup node fly-routing-gateway.js > logs/gateway.log 2>&1 &
    GATEWAY_PID=$!
    
    # Start compromise detection
    nohup node compromise-detection.js > logs/compromise-detection.log 2>&1 &
    DETECTION_PID=$!
    
    echo $GATEWAY_PID > logs/gateway.pid
    echo $DETECTION_PID > logs/detection.pid
    
    print_success "Local routing gateway started (PID: $GATEWAY_PID)"
    print_success "Compromise detection started (PID: $DETECTION_PID)"
}

# Test the routing system
test_routing() {
    print_status "Testing routing system..."
    
    # Wait for services to start
    sleep 5
    
    # Test health endpoint
    if curl -s http://localhost:3000/health > /dev/null; then
        print_success "Health endpoint is responding"
    else
        print_error "Health endpoint is not responding"
        return 1
    fi
    
    # Test compromise status
    if curl -s http://localhost:3000/compromise-status > /dev/null; then
        print_success "Compromise detection is working"
    else
        print_error "Compromise detection is not working"
        return 1
    fi
    
    print_success "Routing system tests passed"
}

# Create monitoring script
create_monitoring_script() {
    print_status "Creating monitoring script..."
    
    cat > monitor-routing.sh << 'EOF'
#!/bin/bash

# Monitor Fly.io Routing Gateway
echo "🔍 Monitoring Fly.io Routing Gateway..."

# Check if gateway is running
if pgrep -f "fly-routing-gateway.js" > /dev/null; then
    echo "✅ Gateway is running"
else
    echo "❌ Gateway is not running"
    exit 1
fi

# Check if compromise detection is running
if pgrep -f "compromise-detection.js" > /dev/null; then
    echo "✅ Compromise detection is running"
else
    echo "❌ Compromise detection is not running"
    exit 1
fi

# Check health
HEALTH=$(curl -s http://localhost:3000/health | jq -r '.status' 2>/dev/null)
if [ "$HEALTH" = "healthy" ]; then
    echo "✅ System is healthy"
else
    echo "❌ System is not healthy"
    exit 1
fi

# Check compromise status
COMPROMISE=$(curl -s http://localhost:3000/compromise-status | jq -r '.compromised' 2>/dev/null)
if [ "$COMPROMISE" = "false" ]; then
    echo "✅ No compromise detected"
else
    echo "⚠️  Compromise detected - using local fallback"
fi

echo "🎯 Monitoring complete"
EOF

    chmod +x monitor-routing.sh
    print_success "Monitoring script created"
}

# Create management script
create_management_script() {
    print_status "Creating management script..."
    
    cat > manage-routing.sh << 'EOF'
#!/bin/bash

# Manage Fly.io Routing Gateway
case "$1" in
    start)
        echo "🚀 Starting routing gateway..."
        node fly-routing-gateway.js &
        node compromise-detection.js &
        echo "✅ Started"
        ;;
    stop)
        echo "🛑 Stopping routing gateway..."
        pkill -f "fly-routing-gateway.js"
        pkill -f "compromise-detection.js"
        echo "✅ Stopped"
        ;;
    restart)
        echo "🔄 Restarting routing gateway..."
        $0 stop
        sleep 2
        $0 start
        ;;
    status)
        echo "📊 Routing gateway status:"
        if pgrep -f "fly-routing-gateway.js" > /dev/null; then
            echo "✅ Gateway: Running"
        else
            echo "❌ Gateway: Stopped"
        fi
        
        if pgrep -f "compromise-detection.js" > /dev/null; then
            echo "✅ Detection: Running"
        else
            echo "❌ Detection: Stopped"
        fi
        
        curl -s http://localhost:3000/health | jq . 2>/dev/null || echo "❌ Health check failed"
        ;;
    logs)
        echo "📋 Recent logs:"
        tail -n 20 logs/gateway.log
        echo ""
        tail -n 20 logs/compromise-detection.log
        ;;
    force-compromise)
        echo "⚠️  Forcing compromise mode..."
        curl -X POST http://localhost:3000/force-compromise
        echo ""
        ;;
    reset-compromise)
        echo "🔄 Resetting compromise mode..."
        curl -X POST http://localhost:3000/reset-compromise
        echo ""
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|logs|force-compromise|reset-compromise}"
        exit 1
        ;;
esac
EOF

    chmod +x manage-routing.sh
    print_success "Management script created"
}

# Main deployment function
main() {
    print_status "Starting Fly.io Routing Gateway deployment..."
    
    check_fly_cli
    check_node
    install_dependencies
    create_logs_directory
    start_local_gateway
    create_monitoring_script
    create_management_script
    
    # Test the system
    if test_routing; then
        print_success "🎉 Fly.io Routing Gateway deployed successfully!"
        echo ""
        echo "📋 Management commands:"
        echo "  ./manage-routing.sh status    - Check status"
        echo "  ./manage-routing.sh logs      - View logs"
        echo "  ./manage-routing.sh restart   - Restart services"
        echo ""
        echo "🔍 Monitoring:"
        echo "  ./monitor-routing.sh          - Run health checks"
        echo ""
        echo "🌐 Access points:"
        echo "  http://localhost:3000/health           - Health check"
        echo "  http://localhost:3000/compromise-status - Compromise status"
        echo ""
        echo "⚠️  Compromise testing:"
        echo "  ./manage-routing.sh force-compromise   - Force compromise mode"
        echo "  ./manage-routing.sh reset-compromise   - Reset compromise mode"
        echo ""
        
        # Optional: Deploy to Fly.io
        read -p "Deploy to Fly.io? (y/n): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            deploy_to_fly
        fi
    else
        print_error "❌ Deployment failed. Check logs for details."
        exit 1
    fi
}

# Run main function
main "$@"
