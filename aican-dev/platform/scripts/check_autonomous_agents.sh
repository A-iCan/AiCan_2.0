#!/usr/bin/env bash

# AiCan Dev Platform - Autonomous Agent Health Check
# Verifies all required agents are running and responsive

PLATFORM_ROOT="/Users/nguythe/AiCan_2.0/aican-dev"
PID_DIR="$PLATFORM_ROOT/.pids"
LOG_DIR="$PLATFORM_ROOT/logs/agents"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Agent configurations (name:port)
declare -A AGENTS=(
    ["code_quality_researcher"]="8101"
    ["workflow_manager"]="8102"
    ["general_purpose"]="8104"
    ["email_triage_assessor"]="8105"
    ["notion_integration"]="8106"
)

echo -e "${BLUE}🔍 AiCan Dev Platform - Agent Health Check${NC}"
echo "============================================"

# Function to check agent health
check_agent() {
    local agent_name="$1"
    local port="$2"
    local pid_file="$PID_DIR/${agent_name}.pid"
    local log_file="$LOG_DIR/${agent_name}.log"

    echo -n "Checking $agent_name... "

    # Check PID file exists
    if [[ ! -f "$pid_file" ]]; then
        echo -e "${RED}❌ No PID file${NC}"
        return 1
    fi

    # Check process is running
    local pid=$(cat "$pid_file")
    if ! kill -0 "$pid" 2>/dev/null; then
        echo -e "${RED}❌ Process not running (stale PID: $pid)${NC}"
        rm -f "$pid_file"
        return 1
    fi

    # Check health endpoint
    local health_response
    health_response=$(curl -s --connect-timeout 5 "http://localhost:$port/health" 2>/dev/null)

    if [[ $? -eq 0 && -n "$health_response" ]]; then
        # Parse agent status from response
        local agent_status
        agent_status=$(echo "$health_response" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data.get('status', 'unknown'))
except:
    print('unknown')
" 2>/dev/null)

        if [[ "$agent_status" == "active" ]]; then
            echo -e "${GREEN}✅ Healthy (PID: $pid)${NC}"
            return 0
        else
            echo -e "${YELLOW}⚠️  Running but status: $agent_status (PID: $pid)${NC}"
            return 2
        fi
    else
        echo -e "${YELLOW}⚠️  Process running but health endpoint unresponsive (PID: $pid)${NC}"
        return 2
    fi
}

# Function to get agent uptime
get_uptime() {
    local pid="$1"
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
        ps -o etime= -p "$pid" 2>/dev/null | tr -d ' '
    else
        echo "N/A"
    fi
}

# Function to get agent memory usage
get_memory() {
    local pid="$1"
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
        ps -o rss= -p "$pid" 2>/dev/null | awk '{print int($1/1024) "MB"}'
    else
        echo "N/A"
    fi
}

# Check all agents
healthy_count=0
warning_count=0
failed_count=0

for agent in "${!AGENTS[@]}"; do
    if check_agent "$agent" "${AGENTS[$agent]}"; then
        ((healthy_count++))
    elif [[ $? -eq 2 ]]; then
        ((warning_count++))
    else
        ((failed_count++))
    fi
done

# Detailed status report
echo
echo -e "${BLUE}📊 Detailed Status Report${NC}"
echo "========================="

total_agents=${#AGENTS[@]}
for agent in "${!AGENTS[@]}"; do
    local pid_file="$PID_DIR/${agent}.pid"
    local port="${AGENTS[$agent]}"

    if [[ -f "$pid_file" ]]; then
        local pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            local uptime=$(get_uptime "$pid")
            local memory=$(get_memory "$pid")
            echo -e "${GREEN}✅ $agent${NC}"
            echo "   Port: $port | PID: $pid | Uptime: $uptime | Memory: $memory"
        else
            echo -e "${RED}❌ $agent${NC}"
            echo "   Port: $port | Status: Process not running"
        fi
    else
        echo -e "${RED}❌ $agent${NC}"
        echo "   Port: $port | Status: Not started"
    fi
done

# Summary
echo
echo -e "${BLUE}📈 Summary${NC}"
echo "========="
echo -e "Total Agents: $total_agents"
echo -e "Healthy: ${GREEN}$healthy_count${NC}"
echo -e "Warning: ${YELLOW}$warning_count${NC}"
echo -e "Failed: ${RED}$failed_count${NC}"

# Overall status
if [[ $healthy_count -eq $total_agents ]]; then
    echo -e "\n${GREEN}🎯 All agents are healthy and responsive!${NC}"
    exit 0
elif [[ $failed_count -eq 0 ]]; then
    echo -e "\n${YELLOW}⚠️  All agents are running but some have warnings.${NC}"
    echo "Consider checking individual agent logs for issues."
    exit 1
else
    echo -e "\n${RED}🚨 Some agents are not running properly!${NC}"
    echo
    echo "Quick fixes:"
    echo "  • Restart all agents: ./platform/scripts/start_autonomous_agents.sh"
    echo "  • View logs: tail -f logs/agents/*.log"
    echo "  • Check system resources: htop"
    exit 2
fi
