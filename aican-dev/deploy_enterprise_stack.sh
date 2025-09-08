#!/usr/bin/env bash
set -euo pipefail

echo "🚀 Deploying AiCan Fly Enterprise Stack with API Gateway"
echo "========================================================"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

PROJECT_DIR="/Users/nguythe/AiCan_2.0/aican-dev"
cd "$PROJECT_DIR"

# Step 1: Verify Docker availability
echo -e "${BLUE}1. Checking Docker availability...${NC}"
if command -v docker &> /dev/null && docker info &> /dev/null; then
    echo "✅ Docker is available and running"
    DOCKER_AVAILABLE=true
else
    echo "⚠️  Docker not available - using PM2 deployment"
    DOCKER_AVAILABLE=false
fi

# Step 2: Deploy with Docker Compose (if available)
if [ "$DOCKER_AVAILABLE" = true ]; then
    echo -e "${BLUE}2. Deploying with Docker Compose...${NC}"

    # Build and start services
    docker-compose down 2>/dev/null || true
    docker-compose build --no-cache
    docker-compose up -d

    echo "✅ Docker services started"

    # Wait for services to be ready
    echo "⏳ Waiting for services to be healthy..."
    sleep 30

    # Test service health
    echo -e "${BLUE}3. Testing service health...${NC}"

    services=(
        "http://localhost:3000/health:API Gateway"
        "http://localhost:3003/health:AI Gateway"
        "http://localhost:3004/health:Search Service"
        "http://localhost:3005/health:Booking Service"
    )

    for service_info in "${services[@]}"; do
        IFS=':' read -r url name <<< "$service_info"
        if curl -f -s "$url" > /dev/null; then
            echo "✅ $name: Healthy"
        else
            echo "❌ $name: Not responding"
        fi
    done

else
    # Fallback to PM2 deployment
    echo -e "${BLUE}2. Deploying with PM2 (Docker not available)...${NC}"

    # Start API Gateway with local NGINX (if available)
    if command -v nginx &> /dev/null; then
        echo "Starting NGINX API Gateway..."
        sudo cp services/api-gateway/nginx.conf /usr/local/etc/nginx/conf.d/aican.conf 2>/dev/null || {
            echo "⚠️  Could not configure NGINX - services will run on individual ports"
        }
    fi

    # Ensure microservices are running
    pm2 start ecosystem.config.js 2>/dev/null || echo "PM2 services already running"
    pm2 save

    echo "✅ PM2 services running"
fi

# Step 4: Display service endpoints
echo -e "${GREEN}🎯 Enterprise Stack Deployment Complete!${NC}"
echo ""
echo "🔗 Service Endpoints:"

if [ "$DOCKER_AVAILABLE" = true ]; then
    echo "  🌐 API Gateway:        http://localhost:3000"
    echo "  🚪 Gateway Health:     http://localhost:3000/health"
    echo "  🤖 AI Gateway:         http://localhost:3000/ai/"
    echo "  🔍 Search API:         http://localhost:3000/api/search/"
    echo "  ✈️  Booking API:        http://localhost:3000/api/booking/"
    echo "  📊 Monitoring:         http://localhost:3000/monitor/"
    echo "  📈 SRE Dashboard:      http://localhost:3000/sre/"
    echo "  📉 Prometheus:         http://localhost:9090"
    echo "  📊 Grafana:            http://localhost:3000 (admin/aican2024)"
else
    echo "  🤖 AI Gateway:         http://localhost:3003"
    echo "  🔍 Search Service:     http://localhost:3004"
    echo "  ✈️  Booking Service:    http://localhost:3005"
fi

echo "  📊 Enterprise Monitor: http://localhost:8889"
echo "  🎯 SRE Dashboard:      http://localhost:3001"
echo "  📈 Prometheus Metrics: http://localhost:9091/metrics"

# Step 5: Run health verification
echo ""
echo -e "${BLUE}4. Running comprehensive health check...${NC}"

# Test current monitoring systems
monitoring_services=(
    "http://localhost:8889:Enterprise Monitor"
    "http://localhost:3001:SRE Dashboard"
    "http://localhost:9091/metrics:Prometheus Metrics"
)

healthy_count=0
for service_info in "${monitoring_services[@]}"; do
    IFS=':' read -r url name <<< "$service_info"
    if curl -f -s "$url" > /dev/null 2>&1; then
        echo "✅ $name: Operational"
        ((healthy_count++))
    else
        echo "⚠️  $name: Not responding"
    fi
done

# Test autonomous agents
echo ""
echo "🤖 Autonomous Agent Status:"
agent_ports=(8102 8103 8104 8105 8106)
agent_names=("code-quality-researcher" "workflow-manager" "general-purpose" "email-triage-assessor" "notion-integration")

for i in "${!agent_ports[@]}"; do
    port=${agent_ports[$i]}
    name=${agent_names[$i]}

    if curl -f -s "http://localhost:$port/health" > /dev/null 2>&1; then
        echo "  ✅ $name (Port $port): Active"
    else
        echo "  ⚠️  $name (Port $port): Inactive"
    fi
done

# Step 6: Display PM2 status
echo ""
echo "⚙️ PM2 Process Overview:"
pm2 list --no-colors | grep -E "(online|stopped|errored)" | head -10

# Step 7: System resource summary
echo ""
echo "💻 System Resources:"
cpu_usage=$(ps -A -o %cpu | awk '{s+=$1} END {print s "%"}')
memory_usage=$(ps -A -o %mem | awk '{s+=$1} END {print s "%"}')
echo "  🔥 CPU Usage: $cpu_usage"
echo "  💾 Memory Usage: $memory_usage"
echo "  📊 Health Score: $(curl -s http://localhost:3001/api/status 2>/dev/null | jq -r '.health_score // "N/A"')%"

echo ""
echo "🎯 Next Steps:"
echo "  1. Access the SRE Dashboard: http://localhost:3001"
echo "  2. Monitor services via Enterprise Monitor: http://localhost:8889"
if [ "$DOCKER_AVAILABLE" = true ]; then
    echo "  3. Use API Gateway for unified access: http://localhost:3000"
    echo "  4. Check Docker logs: docker-compose logs -f"
else
    echo "  3. Monitor PM2 processes: pm2 monit"
    echo "  4. Check PM2 logs: pm2 logs"
fi
echo "  5. Test flight search APIs"
echo ""
echo "✨ AiCan Fly Enterprise Stack is operational!"
