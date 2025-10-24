#!/bin/bash
# Deploy Monetization Sub-Agents
# Part of Track B Recovery - Target: $400 in 48h
# Deploys monitoring agents for Chrome Extension revenue tracking

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║              Track B Recovery - Monetization Agent Deployment                 ║${NC}"
echo -e "${BLUE}║                       Target: \$400 in 48 hours                                 ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENTS_DIR="${SCRIPT_DIR}/autonomous_agents"

# Check if agents directory exists
if [ ! -d "${AGENTS_DIR}" ]; then
    echo -e "${RED}❌ Error: Agents directory not found: ${AGENTS_DIR}${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Agents directory found: ${AGENTS_DIR}${NC}"

# Check Python 3
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Error: Python 3 is required but not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python 3 found${NC}"

# Create logs directory
mkdir -p logs
echo -e "${GREEN}✓ Logs directory ready${NC}"

# Create outcome_locks directory
mkdir -p "${AGENTS_DIR}/outcome_locks"
echo -e "${GREEN}✓ Outcome locks directory ready${NC}"

echo ""
echo -e "${YELLOW}🚀 Deploying Monetization Agents...${NC}"
echo ""

# Kill any existing agent processes
echo -e "${BLUE}Stopping any existing agent processes...${NC}"
pkill -f "CCs_revenue_aggregator.py" 2>/dev/null || true
pkill -f "CCs_monetization_coordinator_01.py" 2>/dev/null || true
pkill -f "CCs_golden_signals_monitor.py" 2>/dev/null || true
sleep 2

# Deploy agents
cd "${AGENTS_DIR}"

# 1. Revenue Aggregator
echo -e "${BLUE}📊 Deploying Revenue Aggregator...${NC}"
if [ -f "CCs_revenue_aggregator.py" ]; then
    chmod +x CCs_revenue_aggregator.py
    nohup python3 CCs_revenue_aggregator.py >> ../../logs/revenue_aggregator.log 2>&1 &
    REVENUE_PID=$!
    echo -e "${GREEN}✓ Revenue Aggregator deployed (PID: ${REVENUE_PID})${NC}"
else
    echo -e "${RED}❌ Error: CCs_revenue_aggregator.py not found${NC}"
    exit 1
fi

sleep 1

# 2. Monetization Coordinator
echo -e "${BLUE}💰 Deploying Monetization Coordinator...${NC}"
if [ -f "CCs_monetization_coordinator_01.py" ]; then
    chmod +x CCs_monetization_coordinator_01.py
    nohup python3 CCs_monetization_coordinator_01.py >> ../../logs/monetization_coordinator.log 2>&1 &
    MONETIZATION_PID=$!
    echo -e "${GREEN}✓ Monetization Coordinator deployed (PID: ${MONETIZATION_PID})${NC}"
else
    echo -e "${RED}❌ Error: CCs_monetization_coordinator_01.py not found${NC}"
    exit 1
fi

sleep 1

# 3. Golden Signals Monitor
echo -e "${BLUE}📈 Deploying Golden Signals Monitor...${NC}"
if [ -f "CCs_golden_signals_monitor.py" ]; then
    chmod +x CCs_golden_signals_monitor.py
    nohup python3 CCs_golden_signals_monitor.py >> ../../logs/golden_signals_monitor.log 2>&1 &
    SIGNALS_PID=$!
    echo -e "${GREEN}✓ Golden Signals Monitor deployed (PID: ${SIGNALS_PID})${NC}"
else
    echo -e "${RED}❌ Error: CCs_golden_signals_monitor.py not found${NC}"
    exit 1
fi

echo ""
echo -e "${YELLOW}⏳ Waiting for agents to initialize...${NC}"
sleep 5

echo ""
echo -e "${BLUE}🔍 Verifying agent deployment...${NC}"

# Check if the PIDs are still running
AGENTS_RUNNING=0
if kill -0 ${REVENUE_PID} 2>/dev/null; then
    AGENTS_RUNNING=$((AGENTS_RUNNING + 1))
fi
if kill -0 ${MONETIZATION_PID} 2>/dev/null; then
    AGENTS_RUNNING=$((AGENTS_RUNNING + 1))
fi
if kill -0 ${SIGNALS_PID} 2>/dev/null; then
    AGENTS_RUNNING=$((AGENTS_RUNNING + 1))
fi

# Also count via grep as backup
AGENT_COUNT=$(ps aux | grep -E "CCs_(revenue_aggregator|monetization_coordinator_01|golden_signals_monitor)\.py" | grep -v grep | wc -l)

if [ "$AGENTS_RUNNING" -ge 3 ] || [ "$AGENT_COUNT" -ge 3 ]; then
    echo -e "${GREEN}✅ Success! ${AGENTS_RUNNING} agents confirmed running (${AGENT_COUNT} via process search)${NC}"
    echo ""
    echo -e "${GREEN}Running Agents:${NC}"
    ps aux | grep -E "CCs_(revenue_aggregator|monetization_coordinator_01|golden_signals_monitor)\.py" | grep -v grep | awk '{print "  - PID: "$2" - "$11}' || echo "  - Revenue Aggregator: PID ${REVENUE_PID}"
    echo ""
    echo -e "${GREEN}Status Files:${NC}"
    echo -e "  - Revenue: ${AGENTS_DIR}/outcome_locks/revenue_status.json"
    echo -e "  - Monetization: ${AGENTS_DIR}/outcome_locks/monetization_status.json"
    echo -e "  - Signals: ${AGENTS_DIR}/outcome_locks/golden_signals_status.json"
    echo ""
    echo -e "${GREEN}Logs:${NC}"
    echo -e "  - logs/revenue_aggregator.log"
    echo -e "  - logs/monetization_coordinator.log"
    echo -e "  - logs/golden_signals_monitor.log"
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║                    ✅ Track B Recovery - Agents Deployed                       ║${NC}"
    echo -e "${GREEN}║                          Status: OPERATIONAL                                   ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════════════════════════════════════════╝${NC}"
    exit 0
else
    echo -e "${RED}❌ Error: Expected 3 agents, found ${AGENTS_RUNNING} running (${AGENT_COUNT} via grep)${NC}"
    echo -e "${RED}Deployment failed. Check logs for errors.${NC}"
    echo -e "${YELLOW}Checking log files...${NC}"
    [ -f "../../logs/revenue_aggregator.log" ] && echo -e "${YELLOW}Revenue Aggregator Log:${NC}" && tail -5 ../../logs/revenue_aggregator.log
    [ -f "../../logs/monetization_coordinator.log" ] && echo -e "${YELLOW}Monetization Coordinator Log:${NC}" && tail -5 ../../logs/monetization_coordinator.log
    [ -f "../../logs/golden_signals_monitor.log" ] && echo -e "${YELLOW}Golden Signals Monitor Log:${NC}" && tail -5 ../../logs/golden_signals_monitor.log
    exit 1
fi
