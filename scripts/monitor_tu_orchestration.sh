#!/bin/bash
# Tu Agent Monitoring Script

echo "📊 Tu Agent Orchestration Monitor"
echo "================================="

# Check if running
if [ -f tu_agent.pid ]; then
    PID=$(cat tu_agent.pid)
    if ps -p $PID > /dev/null; then
        echo "✅ Status: RUNNING (PID: $PID)"
        
        # Show resource usage
        echo ""
        echo "📈 Resource Usage:"
        ps -p $PID -o pid,vsz,rss,pcpu,comm
        
        # Show recent logs
        echo ""
        echo "📜 Recent Activity:"
        tail -n 20 logs/tu_agent/orchestration.log | grep -E "(✅|❌|🔄|📊)"
        
        # Show approval metrics if available
        if [ -f data/tu_agent/metrics/latest.json ]; then
            echo ""
            echo "📊 Approval Metrics:"
            python3 -c "
import json
with open('data/tu_agent/metrics/latest.json', 'r') as f:
    metrics = json.load(f)
    print(f'  Total Requests: {metrics.get(\"total_requests\", 0)}')
    print(f'  Approved: {metrics.get(\"approved_requests\", 0)}')
    print(f'  Rejected: {metrics.get(\"rejected_requests\", 0)}')
    print(f'  Avg Response Time: {metrics.get(\"average_response_time\", 0):.2f}s')
"
        fi
    else
        echo "❌ Status: NOT RUNNING (stale PID file)"
        rm -f tu_agent.pid
    fi
else
    echo "❌ Status: NOT RUNNING"
fi

echo ""
echo "📁 Log files:"
ls -la logs/tu_agent/ 2>/dev/null || echo "  No log files found"
