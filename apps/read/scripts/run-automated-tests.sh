#!/bin/bash

# AUTOMATED TEST RUNNER
# Runs all E2E tests and generates comprehensive report
# Zero manual steps required

set -e  # Exit on error

echo "=================================="
echo "  AiCan Read Automated Testing"
echo "=================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directory
PROJECT_DIR="/Users/nguythe/DevAge/projects/AiCan_Read"
cd "$PROJECT_DIR"

echo -e "${BLUE}[1/6]${NC} Checking dependencies..."
if ! command -v npx &> /dev/null; then
    echo -e "${RED}✗${NC} npm/npx not found"
    exit 1
fi
echo -e "${GREEN}✓${NC} Dependencies OK"
echo ""

echo -e "${BLUE}[2/6]${NC} Cleaning previous test results..."
rm -rf test-results
mkdir -p test-results/screenshots
echo -e "${GREEN}✓${NC} Clean slate ready"
echo ""

echo -e "${BLUE}[3/6]${NC} Installing Playwright browsers (if needed)..."
npx playwright install chromium --with-deps > /dev/null 2>&1 || true
echo -e "${GREEN}✓${NC} Browsers ready"
echo ""

echo -e "${BLUE}[4/6]${NC} Running E2E tests..."
echo -e "${YELLOW}⏱${NC}  This will:"
echo "   - Start dev server automatically"
echo "   - Open browser automatically"
echo "   - Generate test stories"
echo "   - Validate images + audio"
echo "   - Take screenshots"
echo "   - Generate report"
echo ""

# Run tests
if npx playwright test --reporter=list; then
    echo ""
    echo -e "${GREEN}✓${NC} All tests passed!"
else
    echo ""
    echo -e "${YELLOW}⚠${NC}  Some tests failed (see details above)"
fi

echo ""
echo -e "${BLUE}[5/6]${NC} Generating HTML report..."
npx playwright show-report --host localhost --port 9323 &
REPORT_PID=$!
sleep 2

echo -e "${GREEN}✓${NC} Report server started"
echo ""

echo -e "${BLUE}[6/6]${NC} Test Summary"
echo "=================================="
echo ""

# Check if diagnostic report exists
if [ -f "test-results/diagnostic-report.json" ]; then
    echo -e "${GREEN}✓${NC} Diagnostic report generated"
    echo ""
    echo "Key findings:"
    cat test-results/diagnostic-report.json | grep -E '"(dataInStore|imagesInDOM|audioInDOM|imagesRendering)"' || echo "  (see full report)"
    echo ""
fi

# Check screenshots
SCREENSHOT_COUNT=$(ls test-results/screenshots/*.png 2>/dev/null | wc -l | tr -d ' ')
if [ "$SCREENSHOT_COUNT" -gt 0 ]; then
    echo -e "${GREEN}✓${NC} Generated $SCREENSHOT_COUNT screenshots"
    echo ""
    echo "Screenshots:"
    ls -1 test-results/screenshots/*.png 2>/dev/null | sed 's/^/  - /'
    echo ""
fi

echo "=================================="
echo ""
echo "📊 View full report:"
echo -e "   ${BLUE}http://localhost:9323${NC}"
echo ""
echo "📁 Results location:"
echo "   $PROJECT_DIR/test-results/"
echo ""
echo "📷 Screenshots:"
echo "   $PROJECT_DIR/test-results/screenshots/"
echo ""
echo "🔄 Run again:"
echo "   ./scripts/run-automated-tests.sh"
echo ""
echo "=================================="

# Keep report server running
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop report server${NC}"
wait $REPORT_PID

