#!/bin/bash

# QuickStart Script for OpenAI Deployment System
# Validates installation and launches system

echo "================================================="
echo "🚀 OpenAI Deployment System QuickStart"
echo "================================================="
echo "Time: $(date)"
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored status
print_status() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✅ $2${NC}"
    else
        echo -e "${RED}❌ $2${NC}"
    fi
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# Check if we're in the right directory
if [ ! -f "simple_openai_deployment.py" ]; then
    echo -e "${RED}❌ Error: Not in AiCan_2.0 directory${NC}"
    echo "Please run this script from the AiCan_2.0 directory"
    exit 1
fi

echo "📋 Pre-flight Checks:"
echo "====================="

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1)
echo -n "Python 3: "
print_status $? "$PYTHON_VERSION"

# Check required modules
echo -n "Module psutil: "
python3 -c "import psutil" 2>/dev/null
print_status $? "Available"

echo -n "Module asyncio: "
python3 -c "import asyncio" 2>/dev/null
print_status $? "Available"

# Check core files exist
echo ""
echo "📁 Core System Files:"
echo "===================="

FILES=(
    "simple_openai_deployment.py"
    "agent_persistence_system.py"
    "test_agent.py"
    "comprehensive_88min_test.py"
    "realtime_monitor.py"
    "deployment_health_check.py"
)

for file in "${FILES[@]}"; do
    echo -n "$file: "
    if [ -f "$file" ]; then
        print_status 0 "Found"
    else
        print_status 1 "Missing"
    fi
done

# Check if 88-minute test is already running
echo ""
echo "🔍 Current System Status:"
echo "========================"

TEST_RUNNING=$(ps aux | grep comprehensive_88min_test.py | grep -v grep | wc -l)
AGENTS_RUNNING=$(ps aux | grep test_agent.py | grep -v grep | wc -l)

echo "88-minute test running: $TEST_RUNNING"
echo "Test agents running: $AGENTS_RUNNING"

if [ $TEST_RUNNING -gt 0 ]; then
    print_warning "88-minute test is already running!"
    TEST_PID=$(ps aux | grep comprehensive_88min_test.py | grep -v grep | awk '{print $2}')
    echo "   PID: $TEST_PID"
    echo ""
    echo "🎯 Monitor Options:"
    echo "=================="
    echo "1. Real-time monitor: python3 realtime_monitor.py"
    echo "2. Health check: python3 deployment_health_check.py"
    echo "3. View logs: tail -f test_88min_*.log"
    exit 0
fi

echo ""
echo "🚀 Launch Options:"
echo "=================="
echo "1. Quick health check"
echo "2. Start simple deployment test"
echo "3. Launch 88-minute comprehensive test"
echo "4. Start real-time monitoring"
echo ""

read -p "Select option (1-4) or press Enter for health check: " OPTION

case $OPTION in
    1|"")
        echo ""
        echo "Running health check..."
        python3 deployment_health_check.py
        ;;
    2)
        echo ""
        echo "Starting simple deployment test..."
        python3 simple_openai_deployment.py
        ;;
    3)
        echo ""
        echo "⚠️  This will start the 88-minute autonomous test"
        read -p "Continue? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "Starting comprehensive 88-minute test..."
            nohup python3 comprehensive_88min_test.py > test_88min_$(date +%Y%m%d_%H%M%S).log 2>&1 &
            TEST_PID=$!
            echo "Test started with PID: $TEST_PID"
            echo "Monitor with: python3 realtime_monitor.py"
        fi
        ;;
    4)
        echo ""
        echo "Starting real-time monitoring..."
        python3 realtime_monitor.py
        ;;
    *)
        echo "Invalid option"
        ;;
esac

echo ""
echo "================================================="
echo "🎯 Quick Commands:"
echo "   Health: python3 deployment_health_check.py"
echo "   Deploy: python3 simple_openai_deployment.py"
echo "   Monitor: python3 realtime_monitor.py"
echo "   Test: python3 comprehensive_88min_test.py"
echo "================================================="
