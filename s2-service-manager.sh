#!/usr/bin/env bash
# S² Service Manager - lightweight alternative to PM2
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

case "${1:-help}" in
  "start")
    echo "🚀 Starting S² services (lightweight mode)..."
    "$ROOT/lightweight-s2-runner.sh" s2-dashboard 9004
    sleep 2
    "$ROOT/lightweight-s2-runner.sh" s2-research 9014
    sleep 2
    "$ROOT/lightweight-s2-runner.sh" s2-data 9024
    echo ""
    echo "✅ All S² services started!"
    echo "📊 Dashboard: http://localhost:9004/health"
    echo "🧪 Research:  http://localhost:9014/health"
    echo "🗄️  Data:      http://localhost:9024/health"
    ;;
  "stop")
    echo "🛑 Stopping S² services..."
    for service in s2-dashboard s2-research s2-data; do
      if [[ -f "/tmp/$service.pid" ]]; then
        PID=$(cat "/tmp/$service.pid")
        if kill -0 "$PID" 2>/dev/null; then
          kill "$PID"
          echo "✅ Stopped $service (PID: $PID)"
        fi
        rm -f "/tmp/$service.pid"
      fi
    done
    ;;
  "status")
    echo "📊 S² Services Status:"
    echo "===================="
    for service in s2-dashboard s2-research s2-data; do
      if [[ -f "/tmp/$service.pid" ]]; then
        PID=$(cat "/tmp/$service.pid")
        if kill -0 "$PID" 2>/dev/null; then
          echo "✅ $service: Running (PID: $PID)"
        else
          echo "❌ $service: Stopped (stale PID)"
          rm -f "/tmp/$service.pid"
        fi
      else
        echo "❌ $service: Not running"
      fi
    done
    ;;
  "health")
    echo "🔍 S² Services Health Check:"
    echo "============================"
    
    # Dashboard
    if curl -s --max-time 3 http://localhost:9004/health >/dev/null; then
      echo "✅ Dashboard (9004): Healthy"
    else
      echo "❌ Dashboard (9004): Unhealthy"
    fi
    
    # Research Hub  
    if curl -s --max-time 3 http://localhost:9014/health >/dev/null; then
      echo "✅ Research Hub (9014): Healthy"
    else
      echo "❌ Research Hub (9014): Unhealthy"
    fi
    
    # Data Integration
    if curl -s --max-time 3 http://localhost:9024/health >/dev/null; then
      echo "✅ Data Integration (9024): Healthy"
    else
      echo "❌ Data Integration (9024): Unhealthy"
    fi
    ;;
  "test")
    echo "🧪 Running S² Health Tests..."
    if [[ -f "$ROOT/s2-health-tests.js" ]]; then
      node "$ROOT/s2-health-tests.js"
    else
      echo "❌ Health test suite not found"
    fi
    ;;
  *)
    cat <<USAGE
S² Service Manager - Lightweight Cloud Migration
===============================================
Usage: $0 <command>

Commands:
  start   - Start all S² services (lightweight mode)
  stop    - Stop all S² services  
  status  - Show service status
  health  - Check service health
  test    - Run comprehensive health tests
  
Cloud Benefits:
  • No PM2 overhead (reduced CPU usage)
  • Direct process management
  • Lower memory footprint
  • Faster startup times
  • Easier debugging and monitoring
USAGE
    ;;
esac
