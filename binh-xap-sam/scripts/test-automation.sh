#!/usr/bin/env bash
# Quick test script for automation implementation
# Correlation ID: cursor-1-automation-test-20251107T110500Z

set -e

echo "🧪 Testing Chrome DevTools AI Automation Implementation"
echo "========================================================"
echo ""

# Check dependencies
echo "📦 Checking dependencies..."

if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js."
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3."
    exit 1
fi

# Check npm packages
cd "$(dirname "$0")/.."
if [ ! -d "node_modules/puppeteer" ]; then
    echo "⚠️  Puppeteer not installed. Installing..."
    npm install puppeteer --save-dev
fi

# Check Python packages
if ! python3 -c "import google.generativeai" 2>/dev/null; then
    echo "⚠️  google-generativeai not installed. Installing..."
    pip3 install google-generativeai
fi

echo "✅ Dependencies check complete"
echo ""

# Test load test script syntax
echo "🔍 Testing load test script syntax..."
if node -c scripts/automated-load-test.js 2>/dev/null; then
    echo "✅ Load test script syntax valid"
else
    echo "❌ Load test script syntax error"
    exit 1
fi

# Test trace analysis script syntax
echo "🔍 Testing trace analysis script syntax..."
if python3 -m py_compile scripts/analyze-trace.py 2>/dev/null; then
    echo "✅ Trace analysis script syntax valid"
else
    echo "❌ Trace analysis script syntax error"
    exit 1
fi

echo ""
echo "✅ All checks passed!"
echo ""
echo "🚀 Ready to run automation:"
echo "   1. node scripts/automated-load-test.js"
echo "   2. python3 scripts/analyze-trace.py performance-traces/trace-task-552-*.json"
echo ""
echo "💡 Note: Full automation requires:"
echo "   - GEMINI_API_KEY environment variable set"
echo "   - Application running at https://binh-xap-sam.vercel.app"

