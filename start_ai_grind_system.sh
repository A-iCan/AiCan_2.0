#!/bin/bash
# AiCan 2.0 - 80% AI Grind Startup Script
# =======================================

echo "🚀 Starting AiCan 2.0 - 80% AI Grind System..."

# Load environment variables
export $(grep -v '^#' .env.ai_grind | xargs)

# Start API server in background
echo "Starting API server..."
python -m uvicorn aican_ai_grind_api:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!

# Wait for API to start
sleep 5

# Start dashboard in background
echo "Starting dashboard..."
python -m streamlit run aican_ai_grind_dashboard.py --server.port 8501 --server.address 0.0.0.0 &
DASHBOARD_PID=$!

echo "✅ AiCan 2.0 AI Grind System started successfully!"
echo "📡 API: http://localhost:8000"
echo "📊 Dashboard: http://localhost:8501"
echo ""
echo "To stop the system, run: kill $API_PID $DASHBOARD_PID"

# Keep script running
wait
