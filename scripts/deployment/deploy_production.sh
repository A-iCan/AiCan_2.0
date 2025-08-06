#!/bin/bash
# Production deployment script for refactored AiCan 2.0 architecture

echo "🚀 DEPLOYING REFACTORED AICAN 2.0 TO PRODUCTION"
echo "================================================"
echo "📅 Deployment started at: $(date)"
echo ""

# Set base directory
BASE_DIR="/Users/nguythe/AiCan_2.0"
cd "$BASE_DIR"

# Create necessary directories
echo "📁 Creating data directories..."
mkdir -p data/agents
mkdir -p data/persistence/heartbeats
mkdir -p data/tu_agent
mkdir -p logs

# Deploy Agent Persistence System first
echo ""
echo "🛡️ Starting Agent Persistence System..."
python3 agent_persistence_system.py deploy &
PERSISTENCE_PID=$!
sleep 5

# Check if persistence started
if ps -p $PERSISTENCE_PID > /dev/null 2>&1; then
    echo "✅ Agent Persistence System running (PID: $PERSISTENCE_PID)"
else
    echo "❌ Failed to start Agent Persistence System"
    exit 1
fi

# Deploy Tu Master Orchestrator
echo ""
echo "🎯 Deploying Tu Master Orchestrator..."
python3 start_tu_agent_simple.py &
TU_PID=$!
sleep 3

# Deploy Notion Integration Agent
echo ""
echo "📝 Deploying Notion Integration Agent..."
python3 deploy_notion_simple.py
sleep 2

# Deploy Performance Monitor
echo ""
echo "📊 Deploying Performance Monitor..."
python3 performance_monitor.py &
PERF_PID=$!
sleep 2

# Deploy Workflow Orchestrator
echo ""
echo "⚙️ Deploying Workflow Orchestrator..."
python3 workflow_orchestrator.py &
WORKFLOW_PID=$!
sleep 2

# Deploy Security Agent
echo ""
echo "🔒 Deploying Security Agent..."
python3 security_agent.py &
SECURITY_PID=$!
sleep 2

# Deploy Code Quality Agent
echo ""
echo "🔍 Deploying Code Quality Agent..."
python3 code_quality_agent.py &
QUALITY_PID=$!
sleep 2

# Verify deployments
echo ""
echo "🔍 Verifying deployments..."
sleep 5

# Count active processes
ACTIVE_COUNT=$(ps aux | grep -E "(tu_agent|notion|workflow|performance|security|quality)" | grep -v grep | wc -l)

echo ""
echo "📊 DEPLOYMENT SUMMARY"
echo "===================="
echo "Active Agents: $ACTIVE_COUNT"
echo "Tu Orchestrator: PID $TU_PID"
echo "Agent Persistence: PID $PERSISTENCE_PID"
echo ""

# Run verification test
echo "🧪 Running verification test..."
python3 verify_refactored_architecture.py

# Generate initial status report
echo ""
echo "📈 Generating status report..."
python3 simple_monitoring_dashboard.py

echo ""
echo "✅ DEPLOYMENT COMPLETE!"
echo "📅 Finished at: $(date)"
echo ""
echo "📌 Next steps:"
echo "   - Monitor system health: python3 simple_monitoring_dashboard.py"
echo "   - Check logs: tail -f logs/*.log"
echo "   - View Tu-Notion guide: cat TU_NOTION_ORCHESTRATION_GUIDE.md"