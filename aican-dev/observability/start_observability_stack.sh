#!/usr/bin/env bash
# Start Full SRE Observability Stack

echo "🚀 Starting SRE-Grade Observability Stack..."

# Clear any old Promtail position files (your recommendation)
echo "🔧 Clearing Promtail position file to force log re-ingestion..."
rm -f /tmp/positions.yaml

# Start Netdata if not running
if ! pgrep -x "netdata" > /dev/null; then
    echo "📊 Starting Netdata..."
    netdata -D &
fi

# Start Docker observability stack
if command -v docker &> /dev/null; then
    echo "🐳 Starting Docker observability stack..."
    cd "$(dirname "$0")"
    docker-compose up -d

    # Wait for services to be ready
    echo "⏳ Waiting for services to be ready..."
    sleep 30

    # Test connections
    echo "🔍 Testing service connections..."
    echo "  Netdata: $(curl -s http://localhost:19999/api/v1/info | jq -r .version 2>/dev/null || echo 'Not ready')"
    echo "  Prometheus: $(curl -s http://localhost:9090/-/ready && echo 'Ready' || echo 'Not ready')"
    echo "  Grafana: $(curl -s http://localhost:3001/api/health | jq -r .database 2>/dev/null || echo 'Not ready')"
    echo "  Loki: $(curl -s http://localhost:3100/ready && echo 'Ready' || echo 'Not ready')"
else
    echo "⚠️ Docker not available, skipping containerized stack"
fi

echo
echo "✅ SRE Observability Stack Started!"
echo
echo "📊 Access Points:"
echo "   System Health (Netdata): http://localhost:19999"
echo "   Metrics (Prometheus): http://localhost:9090"
echo "   Dashboards (Grafana): http://localhost:3001 (admin/aicandev2025)"
echo "   Logs (Loki): http://localhost:3100"
echo "   Node Metrics: http://localhost:9100"
echo
echo "🎯 Next Steps:"
echo "   1. Create Grafana dashboards for AiCan metrics"
echo "   2. Set up alerting rules in Prometheus"
echo "   3. Configure log-based alerts in Loki"
echo
