#!/bin/bash
# Run all API smoke tests
# Usage: ./run_all_tests.sh

set -e

echo "=== Running API Smoke Tests ==="
echo ""

# Test Gemini API
echo "1. Testing Gemini API..."
python3 scripts/api_smoke_tests/test_gemini.py
echo ""

# Test Anthropic API
echo "2. Testing Anthropic API..."
python3 scripts/api_smoke_tests/test_anthropic.py
echo ""

# Test OpenAI API
echo "3. Testing OpenAI API..."
python3 scripts/api_smoke_tests/test_openai.py
echo ""

echo "=== All API smoke tests passed ✅ ==="
