#!/bin/bash

# Tu Agent Orchestration Deployment Script
# This script deploys and activates Tu Agent as the primary orchestrator

echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║              Tu Agent Orchestration Deployment                    ║"
echo "║                   AiCan 2.0 - 100% Functional                     ║"
echo "║                                                                   ║"
echo "║       Chain of Command: Claude Code → Tu Agent → User             ║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo ""

# Set environment variables
export AICAN_HOME="/Users/nguythe/AiCan_2.0"
export TU_AGENT_ENABLED="true"
export TU_AGENT_AUTHORITY="full"
export CHAIN_OF_COMMAND="claude_code->tu_agent->user"

# Check Python environment
echo "🔍 Checking Python environment..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "✅ Python $PYTHON_VERSION detected"

# Activate virtual environment if exists
if [ -d "$AICAN_HOME/venv" ]; then
    echo "🔄 Activating virtual environment..."
    source "$AICAN_HOME/venv/bin/activate"
fi

# Install dependencies if needed
echo "📦 Checking dependencies..."
cd "$AICAN_HOME"

if [ -f "requirements.txt" ]; then
    pip3 install -q -r requirements.txt
    echo "✅ Dependencies installed"
fi

# Create necessary directories
echo "📁 Creating directory structure..."
mkdir -p logs/tu_agent
mkdir -p data/tu_agent/approvals
mkdir -p data/tu_agent/metrics
mkdir -p configs/tu_agent
echo "✅ Directories created"

# Copy Tu Agent configuration
echo "📋 Setting up Tu Agent configuration..."
if [ -f "tu_agent_chain_of_command.json" ]; then
    cp tu_agent_chain_of_command.json configs/tu_agent/
    echo "✅ Chain of command configuration deployed"
fi

# Create Tu Agent service configuration
cat > configs/tu_agent/service_config.json << EOF
{
    "service_name": "tu_agent_orchestrator",
    "version": "2.0.0",
    "enabled": true,
    "authority_level": "full",
    "chain_of_command": {
        "sequence": ["claude_code", "tu_agent", "user"],
        "tu_agent_role": "primary_approval_authority"
    },
    "monitoring": {
        "enabled": true,
        "interval_seconds": 60,
        "metrics_retention_days": 30
    },
    "approval_settings": {
        "default_timeout_seconds": 30,
        "critical_timeout_seconds": 60,
        "auto_approve_threshold": 0.3,
        "require_review_threshold": 0.6
    },
    "integration_settings": {
        "agents": [
            "karaoke_agent",
            "workflow_automation_agent",
            "deployment_orchestration_agent",
            "code_evaluator_improver",
            "intelligent_agent_monitor",
            "constitutional_ai_safety"
        ],
        "communication_protocol": "async",
        "health_check_interval": 300
    }
}
EOF
echo "✅ Service configuration created"

# Create systemd service file (if on Linux/systemd)
if command -v systemctl &> /dev/null; then
    echo "🔧 Creating systemd service..."
    
    SERVICE_FILE="/tmp/tu-agent-orchestrator.service"
    cat > $SERVICE_FILE << EOF
[Unit]
Description=Tu Agent Orchestrator for AiCan 2.0
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$AICAN_HOME
Environment="PYTHONPATH=$AICAN_HOME"
Environment="TU_AGENT_ENABLED=true"
ExecStart=/usr/bin/python3 $AICAN_HOME/activate_tu_orchestration.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
    
    echo "✅ Systemd service file created (copy to /etc/systemd/system/ to install)"
fi

# Create launch script
cat > start_tu_orchestration.sh << 'EOF'
#!/bin/bash
# Tu Agent Orchestration Launch Script

echo "🚀 Starting Tu Agent Orchestration System..."

# Set environment
export PYTHONPATH="/Users/nguythe/AiCan_2.0:$PYTHONPATH"
export TU_AGENT_LOG_LEVEL="INFO"

# Check if already running
if pgrep -f "activate_tu_orchestration.py" > /dev/null; then
    echo "⚠️  Tu Agent Orchestration is already running"
    exit 1
fi

# Start the orchestration system
nohup python3 activate_tu_orchestration.py > logs/tu_agent/orchestration.log 2>&1 &
TU_PID=$!

echo "✅ Tu Agent Orchestration started (PID: $TU_PID)"
echo $TU_PID > tu_agent.pid

# Wait for initialization
sleep 5

# Check if running
if ps -p $TU_PID > /dev/null; then
    echo "✅ Tu Agent Orchestration is running successfully"
    echo ""
    echo "📊 Monitor logs: tail -f logs/tu_agent/orchestration.log"
    echo "🛑 Stop service: ./stop_tu_orchestration.sh"
else
    echo "❌ Tu Agent Orchestration failed to start"
    echo "Check logs: cat logs/tu_agent/orchestration.log"
    exit 1
fi
EOF

chmod +x start_tu_orchestration.sh
echo "✅ Launch script created"

# Create stop script
cat > stop_tu_orchestration.sh << 'EOF'
#!/bin/bash
# Tu Agent Orchestration Stop Script

echo "🛑 Stopping Tu Agent Orchestration System..."

if [ -f tu_agent.pid ]; then
    PID=$(cat tu_agent.pid)
    if ps -p $PID > /dev/null; then
        kill -SIGTERM $PID
        echo "✅ Sent termination signal to Tu Agent (PID: $PID)"
        
        # Wait for graceful shutdown
        for i in {1..10}; do
            if ! ps -p $PID > /dev/null; then
                echo "✅ Tu Agent Orchestration stopped gracefully"
                rm tu_agent.pid
                exit 0
            fi
            sleep 1
        done
        
        # Force kill if still running
        kill -SIGKILL $PID 2>/dev/null
        echo "⚠️  Tu Agent Orchestration force stopped"
    else
        echo "⚠️  Tu Agent process not found"
    fi
    rm -f tu_agent.pid
else
    echo "❌ Tu Agent PID file not found"
    
    # Try to find and kill by process name
    pkill -f "activate_tu_orchestration.py"
    echo "✅ Attempted to stop Tu Agent by process name"
fi
EOF

chmod +x stop_tu_orchestration.sh
echo "✅ Stop script created"

# Create monitoring script
cat > monitor_tu_orchestration.sh << 'EOF'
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
EOF

chmod +x monitor_tu_orchestration.sh
echo "✅ Monitoring script created"

# Test Tu Agent integration
echo ""
echo "🧪 Testing Tu Agent integration..."
python3 -c "
import sys
sys.path.append('$AICAN_HOME')
try:
    from aican.agents.tu_agent_supervisor import TuAgentSupervisor
    print('✅ Tu Agent module loaded successfully')
except ImportError as e:
    print(f'❌ Failed to load Tu Agent module: {e}')
    sys.exit(1)
"

# Summary
echo ""
echo "═══════════════════════════════════════════════════════════════════"
echo "✅ Tu Agent Orchestration Deployment Complete!"
echo ""
echo "📋 Available Commands:"
echo "  ./start_tu_orchestration.sh   - Start Tu Agent Orchestration"
echo "  ./stop_tu_orchestration.sh    - Stop Tu Agent Orchestration"
echo "  ./monitor_tu_orchestration.sh - Monitor Tu Agent status"
echo ""
echo "🔧 Configuration Files:"
echo "  configs/tu_agent/chain_of_command.json - Chain of command config"
echo "  configs/tu_agent/service_config.json   - Service configuration"
echo ""
echo "📊 Monitoring:"
echo "  logs/tu_agent/orchestration.log - Main orchestration logs"
echo "  data/tu_agent/approvals/        - Approval records"
echo "  data/tu_agent/metrics/          - Performance metrics"
echo ""
echo "🔗 Chain of Command: Claude Code → Tu Agent → User"
echo "═══════════════════════════════════════════════════════════════════"

# Offer to start the service
echo ""
read -p "Would you like to start Tu Agent Orchestration now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    ./start_tu_orchestration.sh
fi