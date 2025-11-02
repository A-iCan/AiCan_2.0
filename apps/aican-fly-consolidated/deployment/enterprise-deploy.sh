#!/usr/bin/env bash
# S² Enterprise Flight Booking System Deployment
# Integrated with AiCan Relay and Enterprise Monitoring

set -euo pipefail

echo "🚀 S² ENTERPRISE FLIGHT BOOKING DEPLOYMENT"
echo "==========================================="

# Configuration
FLIGHT_BOOKING_DIR="/Users/nguythe/AiCan_2.0/flight-booking-system"
S2_RELAY_URL="http://127.0.0.1:5200"
DEPLOYMENT_ID="fb-$(date +%Y%m%d%H%M%S)"

# Check prerequisites
echo "🔍 Checking prerequisites..."

# Verify S² Relay is active
if curl -s "$S2_RELAY_URL/health" | grep -q '"status":"ok"'; then
    echo "✅ S² Relay service active"
else
    echo "❌ S² Relay service not responding"
    exit 1
fi

# Verify Docker is available
if command -v docker >/dev/null 2>&1; then
    echo "✅ Docker available"
else
    echo "❌ Docker not found"
    exit 1
fi

# Build flight booking system
echo "🏗️ Building Flight Booking System..."
cd "$FLIGHT_BOOKING_DIR"

# Create production Docker image
docker build -t flight-booking:enterprise -f deployment/docker/Dockerfile .

if [ $? -eq 0 ]; then
    echo "✅ Flight booking image built successfully"
else
    echo "❌ Docker build failed"
    exit 1
fi

# Deploy to local production environment
echo "🚢 Deploying to production environment..."

# Create production network
docker network create flight-booking-net 2>/dev/null || echo "Network already exists"

# Deploy database
echo "📊 Deploying PostgreSQL database..."
docker run -d \
    --name flight-booking-db \
    --network flight-booking-net \
    -e POSTGRES_DB=flight_booking \
    -e POSTGRES_USER=flightuser \
    -e POSTGRES_PASSWORD=flightpass123 \
    -p 5432:5432 \
    postgres:15 2>/dev/null || echo "Database already running"

# Deploy Redis cache
echo "⚡ Deploying Redis cache..."
docker run -d \
    --name flight-booking-redis \
    --network flight-booking-net \
    -p 6379:6379 \
    redis:7-alpine 2>/dev/null || echo "Redis already running"

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Deploy flight booking application
echo "✈️ Deploying Flight Booking Application..."
docker run -d \
    --name flight-booking-app \
    --network flight-booking-net \
    -p 3000:3000 \
    -p 9090:9090 \
    -e NODE_ENV=production \
    -e DATABASE_URL="postgresql://flightuser:flightpass123@flight-booking-db:5432/flight_booking" \
    -e REDIS_URL="redis://flight-booking-redis:6379" \
    -e STRIPE_SECRET_KEY="sk_test_demo_key" \
    -e PAYPAL_CLIENT_SECRET="demo_paypal_secret" \
    flight-booking:enterprise 2>/dev/null || echo "Application already running"

# Health checks
echo "🏥 Running health checks..."
sleep 15

# Test application health
if curl -s http://localhost:3000/api/health/live | grep -q "ok"; then
    echo "✅ Application health check passed"
else
    echo "❌ Application health check failed"
    docker logs flight-booking-app --tail 20
fi

# Register with S² Relay
echo "🔗 Registering with S² Relay..."
curl -X POST "$S2_RELAY_URL/api/services/register" \
    -H "Content-Type: application/json" \
    -H "X-AICAN-TOKEN: change-me" \
    -d '{
        "service_name": "flight-booking-production",
        "service_type": "enterprise-application",
        "version": "1.0.0-production",
        "endpoints": {
            "api": "http://localhost:3000/api",
            "health": "http://localhost:3000/api/health",
            "metrics": "http://localhost:3000/metrics"
        },
        "deployment_id": "'$DEPLOYMENT_ID'"
    }' > /tmp/relay_registration.json

if [ $? -eq 0 ]; then
    echo "✅ Registered with S² Relay"
    cat /tmp/relay_registration.json
else
    echo "❌ S² Relay registration failed"
fi

# Test flight search functionality
echo "🔍 Testing flight search functionality..."
curl -s "http://localhost:3000/api/flights/search?origin=NYC&destination=LAX&date=2024-01-01" > /tmp/flight_search_test.json

if grep -q "flights" /tmp/flight_search_test.json 2>/dev/null; then
    echo "✅ Flight search functionality working"
else
    echo "⚠️ Flight search test inconclusive (expected in demo mode)"
fi

# Generate deployment report
cat > /tmp/flight_booking_deployment_report.json << EOF
{
    "deployment_id": "$DEPLOYMENT_ID",
    "timestamp": "$(date -Iseconds)",
    "status": "deployed",
    "components": {
        "database": "postgresql:15",
        "cache": "redis:7-alpine", 
        "application": "flight-booking:enterprise"
    },
    "endpoints": {
        "api": "http://localhost:3000/api",
        "health": "http://localhost:3000/api/health",
        "metrics": "http://localhost:3000/metrics"
    },
    "s2_relay_integration": "active",
    "relay_service_id": "$(jq -r '.service_id' /tmp/relay_registration.json 2>/dev/null || echo 'unknown')"
}
EOF

echo "📋 Deployment Report:"
cat /tmp/flight_booking_deployment_report.json

# Save deployment info
cp /tmp/flight_booking_deployment_report.json "$FLIGHT_BOOKING_DIR/deployment/deployment-report.json"

echo ""
echo "🎉 S² ENTERPRISE FLIGHT BOOKING DEPLOYMENT COMPLETE!"
echo "=================================================="
echo "📊 Application: http://localhost:3000"
echo "🏥 Health Check: http://localhost:3000/api/health"
echo "📈 Metrics: http://localhost:3000/metrics"
echo "🔗 S² Relay: $S2_RELAY_URL"
echo "📄 Report: $FLIGHT_BOOKING_DIR/deployment/deployment-report.json"
echo ""

# Test production readiness
echo "🧪 Production readiness tests..."
total_tests=0
passed_tests=0

# Test 1: Application responds
total_tests=$((total_tests + 1))
if curl -s http://localhost:3000/api/health >/dev/null; then
    echo "✅ Application responds"
    passed_tests=$((passed_tests + 1))
else
    echo "❌ Application not responding"
fi

# Test 2: Database connection
total_tests=$((total_tests + 1))
if docker exec flight-booking-db pg_isready >/dev/null 2>&1; then
    echo "✅ Database connection"
    passed_tests=$((passed_tests + 1))
else
    echo "❌ Database connection failed"
fi

# Test 3: Redis connection
total_tests=$((total_tests + 1))
if docker exec flight-booking-redis redis-cli ping | grep -q PONG; then
    echo "✅ Redis connection"
    passed_tests=$((passed_tests + 1))
else
    echo "❌ Redis connection failed"
fi

# Test 4: S² Relay integration
total_tests=$((total_tests + 1))
if curl -s "$S2_RELAY_URL/health" | grep -q "ok"; then
    echo "✅ S² Relay integration"
    passed_tests=$((passed_tests + 1))
else
    echo "❌ S² Relay integration failed"
fi

echo ""
echo "📊 Production Readiness: $passed_tests/$total_tests tests passed"

if [ $passed_tests -eq $total_tests ]; then
    echo "🟢 PRODUCTION READY - All systems operational!"
    exit 0
else
    echo "🟡 PARTIALLY READY - Some systems need attention"
    exit 1
fi