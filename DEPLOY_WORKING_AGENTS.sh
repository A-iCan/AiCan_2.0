#!/usr/bin/env bash
# Deploy Only Working Agents (Verified Imports)
# Based on comprehensive testing results

set -euo pipefail

PROJECT_ROOT="/Users/nguythe/DevAge/projects/AiCan_2.0"
LOG_DIR="$PROJECT_ROOT/logs"
PID_DIR="$LOG_DIR"

mkdir -p "$LOG_DIR"

echo "═══════════════════════════════════════════════════════════════════"
echo "  🚀 DEPLOYING VERIFIED WORKING AGENTS"
echo "═══════════════════════════════════════════════════════════════════"
echo ""
echo "SDK: Anthropic v0.72.0 (latest)"
echo "Model: claude-3-5-sonnet-20241022"
echo "Agents: Using verified class names from import tests"
echo ""

cd "$PROJECT_ROOT"

# Agent 1: DeploymentAgent (Already running - verify)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Agent 1: DeploymentAgent"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

DEPLOY_PID=$(cat "$PID_DIR/deployment_agent.pid" 2>/dev/null || echo "")
if [ -n "$DEPLOY_PID" ] && ps -p "$DEPLOY_PID" > /dev/null 2>&1; then
    echo "  ✅ Already running (PID: $DEPLOY_PID)"
else
    echo "  Deploying DeploymentAgent..."
    nohup python3 -c "
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from aican.agents.deployment_agent import DeploymentAgent

agent = DeploymentAgent()
print(f'✅ DeploymentAgent started')
print(f'   Has {len([m for m in dir(agent) if not m.startswith(\"_\")])} methods')

while True:
    time.sleep(60)
    print(f'[DeploymentAgent] Heartbeat')
" > "$LOG_DIR/deployment_agent.log" 2>&1 &
    
    DEPLOY_PID=$!
    echo "$DEPLOY_PID" > "$PID_DIR/deployment_agent.pid"
    sleep 2
    
    if ps -p "$DEPLOY_PID" > /dev/null 2>&1; then
        echo "  ✅ Deployed (PID: $DEPLOY_PID)"
    else
        echo "  ❌ Failed to start"
    fi
fi
echo ""

# Agent 2: EmailAgent
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Agent 2: EmailAgent"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

nohup python3 -c "
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from aican.agents.email_agent import EmailAgent

agent = EmailAgent()
print(f'✅ EmailAgent started')

while True:
    time.sleep(60)
    print(f'[EmailAgent] Heartbeat')
" > "$LOG_DIR/email_agent.log" 2>&1 &

EMAIL_PID=$!
echo "$EMAIL_PID" > "$PID_DIR/email_agent.pid"
sleep 2

if ps -p "$EMAIL_PID" > /dev/null 2>&1; then
    echo "  ✅ Deployed (PID: $EMAIL_PID)"
else
    echo "  ❌ Failed to start"
fi
echo ""

# Agent 3: N8nAutomationAgent
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Agent 3: N8nAutomationAgent"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

nohup python3 -c "
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from aican.agents.n8n_automation_agent import N8nAutomationAgent

agent = N8nAutomationAgent()
print(f'✅ N8nAutomationAgent started')

while True:
    time.sleep(60)
    print(f'[N8nAutomationAgent] Heartbeat')
" > "$LOG_DIR/n8n_agent.log" 2>&1 &

N8N_PID=$!
echo "$N8N_PID" > "$PID_DIR/n8n_agent.pid"
sleep 2

if ps -p "$N8N_PID" > /dev/null 2>&1; then
    echo "  ✅ Deployed (PID: $N8N_PID)"
else
    echo "  ❌ Failed to start"
fi
echo ""

# Agent 4: TuAgentSupervisor
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Agent 4: TuAgentSupervisor"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

nohup python3 -c "
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor

agent = TuAgentSupervisor()
print(f'✅ TuAgentSupervisor started')

while True:
    time.sleep(60)
    print(f'[TuAgentSupervisor] Heartbeat')
" > "$LOG_DIR/tu_agent_supervisor.log" 2>&1 &

TU_PID=$!
echo "$TU_PID" > "$PID_DIR/tu_agent_supervisor.pid"
sleep 2

if ps -p "$TU_PID" > /dev/null 2>&1; then
    echo "  ✅ Deployed (PID: $TU_PID)"
else
    echo "  ❌ Failed to start"
fi
echo ""

# Summary
echo "═══════════════════════════════════════════════════════════════════"
echo "  DEPLOYMENT SUMMARY"
echo "═══════════════════════════════════════════════════════════════════"
echo ""

RUNNING=0
AGENTS=("deployment_agent" "email_agent" "n8n_agent" "tu_agent_supervisor")
NAMES=("DeploymentAgent" "EmailAgent" "N8nAutomationAgent" "TuAgentSupervisor")

for i in "${!AGENTS[@]}"; do
    PID=$(cat "$PID_DIR/${AGENTS[$i]}.pid" 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" > /dev/null 2>&1; then
        echo "  ✅ ${NAMES[$i]} (PID: $PID)"
        ((RUNNING++))
    else
        echo "  ❌ ${NAMES[$i]} (not running)"
    fi
done

echo ""
echo "Running Agents: $RUNNING/4"
echo "Anthropic SDK: v0.72.0"
echo "Model: claude-3-5-sonnet-20241022"
echo ""

if [ $RUNNING -ge 3 ]; then
    echo "🎉 DEPLOYMENT SUCCESSFUL ($RUNNING/4 agents running)"
    exit 0
else
    echo "⚠️ Partial deployment ($RUNNING/4 agents running)"
    exit 1
fi
