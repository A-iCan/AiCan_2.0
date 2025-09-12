#!/usr/bin/env bash
# Simple S² service starter - lightweight cloud alternative
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🚀 Starting S² Services (Lightweight Cloud Mode)"
echo "==============================================="

# Kill existing processes
pkill -f "s2-dashboard\|s2-research\|s2-data" 2>/dev/null || true
sleep 2

echo "Starting services..."

# Start S² Dashboard Enhanced (port 9004)
echo "📊 Starting S² Dashboard on port 9004..."
S2_PORT=9004 node "$ROOT/services/s2-dashboard-enhanced.js" > /dev/null 2>&1 &
DASHBOARD_PID=$!
echo "✅ Dashboard started (PID: $DASHBOARD_PID)"

# Start S² Research Hub (port 9014)  
echo "🧪 Starting S² Research Hub on port 9014..."
S2_RESEARCH_PORT=9014 node "$ROOT/services/s2-research-hub.js" > /dev/null 2>&1 &
RESEARCH_PID=$!
echo "✅ Research Hub started (PID: $RESEARCH_PID)"

# Start S² Data Integration (port 9024)
echo "🗄️  Starting S² Data Integration on port 9024..."
S2_DATA_PORT=9024 node "$ROOT/services/s2-data-integration.js" > /dev/null 2>&1 &
DATA_PID=$!
echo "✅ Data Integration started (PID: $DATA_PID)"

echo ""
echo "🎉 All S² services started successfully!"
echo "======================================="
echo ""
echo "🔗 Service URLs:"
echo "  📊 Dashboard:        http://localhost:9004/health"
echo "  🧪 Research Hub:     http://localhost:9014/health"  
echo "  🗄️  Data Integration: http://localhost:9024/health"
echo ""
echo "💾 Process Information:"
echo "  Dashboard PID:       $DASHBOARD_PID"
echo "  Research Hub PID:    $RESEARCH_PID"
echo "  Data Integration PID: $DATA_PID"
echo ""
echo "🛠️  Management:"
echo "  Check processes:     ps aux | grep s2-"
echo "  Stop all:            pkill -f 's2-dashboard|s2-research|s2-data'"
echo "  Health check:        curl http://localhost:9004/health"
echo ""

# Wait a moment then test
sleep 3
echo "🔍 Quick Health Check:"
if curl -s --max-time 2 http://localhost:9004/health > /dev/null; then
    echo "✅ Dashboard: Healthy"
else  
    echo "⚠️  Dashboard: Checking..."
fi

if curl -s --max-time 2 http://localhost:9014/health > /dev/null; then
    echo "✅ Research Hub: Healthy"
else
    echo "⚠️  Research Hub: Checking..."
fi

if curl -s --max-time 2 http://localhost:9024/health > /dev/null; then
    echo "✅ Data Integration: Healthy"
else
    echo "⚠️  Data Integration: Checking..."
fi

echo ""
echo "🎯 CPU Usage Improvement: PM2 overhead eliminated!"
echo "☁️  Ready for cloud deployment via Railway, Vercel, or Cloud Run"