#!/bin/bash
# AiCan 2.0 Environment Setup Script
# Hypothesis H1: Automated setup reduces time by 80% (5m → <1m)
# Evidence-based validation with exit codes and verification

set -e  # Exit on any error

echo "============================================"
echo "🚀 AiCan 2.0 Environment Setup"
echo "============================================"
echo "Start time: $(date)"
START_TIME=$(date +%s)

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Track installation success
SUCCESS_COUNT=0
TOTAL_PACKAGES=0

echo ""
echo "📦 Installing Core Dependencies..."
echo "-------------------------------------------"

# Core dependencies (CRITICAL)
CORE_DEPS="pydantic>=2.7 fastapi>=0.115.0 uvicorn>=0.32.0"
for dep in $CORE_DEPS; do
    TOTAL_PACKAGES=$((TOTAL_PACKAGES + 1))
    echo -n "Installing ${dep}... "
    if pip3 install --quiet "$dep" 2>/dev/null; then
        echo -e "${GREEN}✅${NC}"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo -e "${RED}❌${NC}"
    fi
done

# AI/ML frameworks (CRITICAL)
echo ""
echo "🤖 Installing AI/ML Frameworks..."
echo "-------------------------------------------"
AI_DEPS="anthropic>=0.25.0 openai>=1.0 langchain>=1.0 langchain-core>=1.0 langgraph>=1.0"
for dep in $AI_DEPS; do
    TOTAL_PACKAGES=$((TOTAL_PACKAGES + 1))
    echo -n "Installing ${dep}... "
    if pip3 install --quiet "$dep" 2>/dev/null; then
        echo -e "${GREEN}✅${NC}"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo -e "${RED}❌${NC}"
    fi
done

# Observability stack (HIGH PRIORITY)
echo ""
echo "📊 Installing Observability Stack..."
echo "-------------------------------------------"
OBSERV_DEPS="opentelemetry-sdk>=1.26 opentelemetry-api>=1.26 prometheus-client>=0.20 structlog>=24.1"
for dep in $OBSERV_DEPS; do
    TOTAL_PACKAGES=$((TOTAL_PACKAGES + 1))
    echo -n "Installing ${dep}... "
    if pip3 install --quiet "$dep" 2>/dev/null; then
        echo -e "${GREEN}✅${NC}"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo -e "${RED}❌${NC}"
    fi
done

# Testing framework (HIGH PRIORITY)
echo ""
echo "🧪 Installing Testing Framework..."
echo "-------------------------------------------"
TEST_DEPS="pytest>=8.2 pytest-asyncio>=0.23 pytest-cov>=5.0"
for dep in $TEST_DEPS; do
    TOTAL_PACKAGES=$((TOTAL_PACKAGES + 1))
    echo -n "Installing ${dep}... "
    if pip3 install --quiet "$dep" 2>/dev/null; then
        echo -e "${GREEN}✅${NC}"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo -e "${RED}❌${NC}"
    fi
done

# Data processing (MEDIUM PRIORITY)
echo ""
echo "📈 Installing Data Processing..."
echo "-------------------------------------------"
DATA_DEPS="pandas matplotlib google-generativeai"
for dep in $DATA_DEPS; do
    TOTAL_PACKAGES=$((TOTAL_PACKAGES + 1))
    echo -n "Installing ${dep}... "
    if pip3 install --quiet "$dep" 2>/dev/null; then
        echo -e "${GREEN}✅${NC}"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo -e "${RED}❌${NC}"
    fi
done

# Async/HTTP (MEDIUM PRIORITY)
echo ""
echo "🌐 Installing Async/HTTP Support..."
echo "-------------------------------------------"
ASYNC_DEPS="aiohttp pydantic-settings tenacity"
for dep in $ASYNC_DEPS; do
    TOTAL_PACKAGES=$((TOTAL_PACKAGES + 1))
    echo -n "Installing ${dep}... "
    if pip3 install --quiet "$dep" 2>/dev/null; then
        echo -e "${GREEN}✅${NC}"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo -e "${RED}❌${NC}"
    fi
done

# Calculate success rate
SUCCESS_RATE=$((SUCCESS_COUNT * 100 / TOTAL_PACKAGES))

echo ""
echo "============================================"
echo "📊 Installation Summary"
echo "============================================"
echo "Packages installed: ${SUCCESS_COUNT}/${TOTAL_PACKAGES} (${SUCCESS_RATE}%)"

# Verification phase
echo ""
echo "✅ Verifying Core Components..."
echo "-------------------------------------------"

VERIFICATION_PASSED=0
VERIFICATION_TOTAL=0

# Test 1: BaseAgent import
VERIFICATION_TOTAL=$((VERIFICATION_TOTAL + 1))
echo -n "Testing BaseAgent import... "
if python3 -c "import sys; sys.path.insert(0, '/home/user/AiCan_2.0'); from aican.agents.base import BaseAgent" 2>/dev/null; then
    echo -e "${GREEN}✅${NC}"
    VERIFICATION_PASSED=$((VERIFICATION_PASSED + 1))
else
    echo -e "${RED}❌${NC}"
fi

# Test 2: FastAPI app
VERIFICATION_TOTAL=$((VERIFICATION_TOTAL + 1))
echo -n "Testing FastAPI app import... "
if python3 -c "import sys; sys.path.insert(0, '/home/user/AiCan_2.0'); from aican.api import app" 2>/dev/null; then
    echo -e "${GREEN}✅${NC}"
    VERIFICATION_PASSED=$((VERIFICATION_PASSED + 1))
else
    echo -e "${RED}❌${NC}"
fi

# Test 3: DeploymentAgent instantiation
VERIFICATION_TOTAL=$((VERIFICATION_TOTAL + 1))
echo -n "Testing DeploymentAgent instantiation... "
if python3 -c "import sys; sys.path.insert(0, '/home/user/AiCan_2.0'); from aican.agents.deployment_agent import DeploymentAgent; agent = DeploymentAgent()" 2>/dev/null; then
    echo -e "${GREEN}✅${NC}"
    VERIFICATION_PASSED=$((VERIFICATION_PASSED + 1))
else
    echo -e "${RED}❌${NC}"
fi

# Test 4: Orchestrator instantiation
VERIFICATION_TOTAL=$((VERIFICATION_TOTAL + 1))
echo -n "Testing AiCanOrchestrator instantiation... "
if python3 -c "import sys; sys.path.insert(0, '/home/user/AiCan_2.0'); from aican.orchestrator.core import AiCanOrchestrator; orch = AiCanOrchestrator()" 2>/dev/null; then
    echo -e "${GREEN}✅${NC}"
    VERIFICATION_PASSED=$((VERIFICATION_PASSED + 1))
else
    echo -e "${RED}❌${NC}"
fi

# Test 5: Pytest available
VERIFICATION_TOTAL=$((VERIFICATION_TOTAL + 1))
echo -n "Testing pytest availability... "
if python3 -m pytest --version >/dev/null 2>&1; then
    echo -e "${GREEN}✅${NC}"
    VERIFICATION_PASSED=$((VERIFICATION_PASSED + 1))
else
    echo -e "${RED}❌${NC}"
fi

# Calculate verification rate
VERIFICATION_RATE=$((VERIFICATION_PASSED * 100 / VERIFICATION_TOTAL))

# Calculate elapsed time
END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

echo ""
echo "============================================"
echo "📊 Final Results"
echo "============================================"
echo "Installation Success: ${SUCCESS_COUNT}/${TOTAL_PACKAGES} (${SUCCESS_RATE}%)"
echo "Verification Success: ${VERIFICATION_PASSED}/${VERIFICATION_TOTAL} (${VERIFICATION_RATE}%)"
echo "Elapsed Time: ${ELAPSED} seconds"
echo "End time: $(date)"
echo ""

# Exit code based on verification success
if [ $VERIFICATION_PASSED -eq $VERIFICATION_TOTAL ]; then
    echo -e "${GREEN}✅ Setup completed successfully!${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Run tests: python3 -m pytest tests/test_88_comprehensive.py"
    echo "  2. Check coverage: python3 -m pytest tests/ --cov=aican"
    echo "  3. Start API: uvicorn aican.api:app --reload"
    echo ""
    exit 0
else
    echo -e "${YELLOW}⚠️  Setup completed with warnings${NC}"
    echo "Some verifications failed. Check output above."
    echo ""
    exit 1
fi
