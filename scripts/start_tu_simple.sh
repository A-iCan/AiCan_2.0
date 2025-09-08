#!/bin/bash
# Simple Tu Agent startup script

echo "🚀 Starting Tu Agent Orchestration (Simple Mode)..."

# Set environment
export PYTHONPATH="/Users/nguythe/AiCan_2.0:$PYTHONPATH"

# Create directories if needed
mkdir -p logs/tu_agent
mkdir -p data/tu_agent/approvals
mkdir -p reports

# Start simple test
echo "Starting Tu Agent core test..."
python3 test_tu_simple.py > logs/tu_agent/simple_test.log 2>&1 &
TU_PID=$!

echo "✅ Tu Agent test started (PID: $TU_PID)"

# Run demonstration
sleep 2
echo ""
echo "Running Tu Agent demonstration..."
python3 demonstrate_tu_orchestration.py

echo ""
echo "✅ Tu Agent orchestration demonstrated successfully!"
echo ""
echo "📊 Check logs: tail -f logs/tu_agent/simple_test.log"
