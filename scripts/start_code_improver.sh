#!/bin/bash
# Start the Autonomous Code Improvement System

echo "🚀 Starting Autonomous Code Improvement System..."

# Create logs directory if it doesn't exist
mkdir -p logs

# Start the code improver
nohup python3 deploy_code_improver.py . --interval 300 --log-level INFO > logs/code-improver.log 2>&1 &

# Save the PID
echo $! > code-improver.pid

echo "✅ Code Improver started with PID: $(cat code-improver.pid)"
echo "📄 Logs: logs/code-improver.log"
echo ""
echo "To stop: kill $(cat code-improver.pid)"
echo "To check status: python3 check_improver_status.py"
