#!/usr/bin/env bash
# Start Real-time S² Dashboard API Server
set -euo pipefail

REPO_ROOT="${REPO_ROOT:-$(pwd)}"
cd "$REPO_ROOT"

echo "🚀 Starting S² Real-time Dashboard API Server..."
echo "📁 Repository Root: $REPO_ROOT"
echo "🌐 API Server: http://localhost:8080"
echo "📊 Dashboard: http://localhost:8080"

# Set environment variables
export REPO_ROOT="$REPO_ROOT"
export PYTHONPATH="$REPO_ROOT:$PYTHONPATH"

# Install required dependencies if missing
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "📦 Installing FastAPI..."
    pip3 install fastapi uvicorn websockets
fi

# Start the API server
echo "🔄 Starting API server on port 8080..."
cd "$REPO_ROOT"
python3 -m uvicorn api.dashboard_api:app \
    --host 0.0.0.0 \
    --port 8080 \
    --reload \
    --log-level info \
    --access-log