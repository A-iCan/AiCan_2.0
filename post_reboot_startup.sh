#!/bin/bash
# AiCan Post-Reboot Startup Script
# Automatically restarts all critical agents and processes

echo "🚀 AiCan Post-Reboot Startup - $(date)"
echo "============================================="

# Navigate to project directory
cd /Users/nguythe/AiCan_2.0

# Check Git status
echo ">>> Checking Git repository status..."
git status

# Start enterprise monitoring
echo ">>> Starting enterprise monitoring services..."
nohup python3 tools/enterprise_monitoring_alternative.py --server-only > logs/monitoring_8888.log 2>&1 &
echo "   ✅ Primary monitoring started on port 8888"

nohup python3 tools/enterprise_monitoring_alternative.py --port 8889 --server-only > logs/monitoring_8889.log 2>&1 &
echo "   ✅ Secondary monitoring started on port 8889"

# Start enterprise health monitor
echo ">>> Starting enterprise health monitor..."
nohup python3 enterprise_health_monitor.py > logs/health_monitor.log 2>&1 &
echo "   ✅ Health monitor started"

# Start autonomous orchestrator
echo ">>> Starting autonomous orchestrator..."
nohup python3 platform/core/autonomous_orchestrator/main.py > logs/orchestrator.log 2>&1 &
echo "   ✅ Autonomous orchestrator started"

# Start Notion integration agent
echo ">>> Starting Notion integration agent..."
nohup python3 platform/agents/notion_integration.py > logs/notion_agent.log 2>&1 &
echo "   ✅ Notion agent started"

# Load vault credentials
echo ">>> Loading vault credentials..."
if [ -f "platform/core/credential_injector.py" ]; then
    python3 platform/core/credential_injector.py
    echo "   ✅ Vault credentials loaded"
else
    echo "   ⚠️  Vault credential injector not found"
fi

# Check running processes
echo ">>> Verifying process status..."
sleep 3
echo "   Running Python processes:"
ps aux | grep python3 | grep -v grep | wc -l | xargs echo "     Python processes active:"

# Create process status report
echo ">>> Creating process status report..."
ps aux | grep -E "(monitoring|orchestrator|notion)" | grep -v grep > logs/startup_process_status.log
echo "   ✅ Process status saved to logs/startup_process_status.log"

# Log completion
echo "============================================="
echo "✅ AiCan Post-Reboot Startup Complete - $(date)"
echo "📊 Check logs/ directory for process outputs"
echo "🔧 Run 'python3 deploy_cloud_agent_continuity.py' for cloud deployment"

# Display instructions
echo ""
echo "🎯 NEXT STEPS:"
echo "1. Check process status: ps aux | grep python3"
echo "2. View logs: tail -f logs/*.log"
echo "3. Deploy to cloud: python3 deploy_cloud_agent_continuity.py"
echo "4. Test vault: python3 manage_vault_credentials.py view"
