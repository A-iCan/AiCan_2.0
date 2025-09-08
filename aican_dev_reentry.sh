#!/usr/bin/env bash
set -euo pipefail

echo "🚀 RE-ENTERING AiCan Dev Project Environment"
echo "============================================="

# Step 1: Navigate to AiCan workspace
cd /Users/nguythe/AiCan_2.0 || {
    echo "❌ AiCan_2.0 directory not found"
    exit 1
}

echo "📍 Current location: $(pwd)"

# Step 2: Verify Git repository status
echo "🔍 Checking Git repository status..."
git status --porcelain | head -5
echo "📊 Git branch: $(git branch --show-current)"

# Step 3: Check if autonomous agents are running
echo "🤖 Checking autonomous agent status..."
PYTHON_PROCESSES=$(ps aux | grep python3 | grep -v grep | wc -l | xargs)
echo "   Active Python processes: $PYTHON_PROCESSES"

# Step 4: Start agents if not running
if [ "$PYTHON_PROCESSES" -lt 10 ]; then
    echo "🔄 Starting autonomous agents..."
    ./post_reboot_startup.sh
else
    echo "✅ Autonomous agents already running"
fi

# Step 5: Verify enterprise vault system
echo "🔐 Checking enterprise vault status..."
if python3 -c "from aican_platform.core.vault_manager import get_vault_manager; v=get_vault_manager(); print(f'✅ Vault operational with {len(v.list_services())} services')" 2>/dev/null; then
    echo "✅ Enterprise vault operational"
else
    echo "⚠️  Vault needs attention - check credentials"
fi

# Step 6: Quick system health check
echo "🏥 Quick system health check..."
echo "   • Background processes: $(ps aux | grep -E "(monitoring|orchestrator|notion)" | grep -v grep | wc -l | xargs) active"
echo "   • Logs directory: $(ls -1 logs/ 2>/dev/null | wc -l | xargs) log files"
echo "   • Cloud deployment: $([ -f deploy_cloud_agent_continuity.py ] && echo "✅ Ready" || echo "❌ Missing")"

# Step 7: Show next steps
echo ""
echo "🎯 READY FOR DEVELOPMENT - Next Steps:"
echo "   1. Manage credentials: python3 manage_vault_credentials.py"
echo "   2. Deploy to cloud: python3 deploy_cloud_agent_continuity.py"
echo "   3. Monitor agents: tail -f logs/*.log"
echo "   4. Test systems: python3 test_complete_vault_system.py"
echo ""
echo "✅ AiCan Dev environment ready for action!"
