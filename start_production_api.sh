#!/usr/bin/env bash
# Production API Startup Script
# Starts the Blackjack REST API with gunicorn (production WSGI)

set -euo pipefail

echo "════════════════════════════════════════════════════════════"
echo "🚀 BLACKJACK REST API - PRODUCTION SERVER"
echo "════════════════════════════════════════════════════════════"
echo ""

# Configuration
export PORT="${PORT:-5001}"
export WORKERS="${WORKERS:-$(($(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4) * 2 + 1))}"

echo "Configuration:"
echo "  Port: $PORT"
echo "  Workers: $WORKERS"
echo "  WSGI Server: gunicorn"
echo ""

# Check if gunicorn is installed
if ! command -v gunicorn &> /dev/null; then
    echo "❌ gunicorn not found. Installing..."
    pip3 install gunicorn
fi

# Kill any existing process on the port
if lsof -ti:$PORT > /dev/null 2>&1; then
    echo "⚠️  Port $PORT in use. Killing existing process..."
    lsof -ti:$PORT | xargs kill -9 2>/dev/null || true
    sleep 2
fi

echo "Starting gunicorn..."
echo ""

# Start gunicorn with configuration (using python3 -m to avoid interpreter issues)
exec python3 -m gunicorn \
    --config gunicorn.conf.py \
    --bind "0.0.0.0:$PORT" \
    --workers "$WORKERS" \
    --worker-class sync \
    --timeout 30 \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    api_server:app

