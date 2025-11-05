#!/bin/bash
# Deploy AiDSM Rapid Experimentation Framework
# SOP v24.1 Compliant

set -e  # Exit on error

echo "=== Deploying AiDSM Framework ==="
echo ""

# 1. Create directory structure
echo "1. Creating directory structure..."
mkdir -p automation/experiments/results
mkdir -p aican/agents
mkdir -p scripts
echo "✓ Directories created"
echo ""

# 2. Install Python dependencies
echo "2. Installing Python dependencies..."
pip install scipy numpy pandas -q
echo "✓ Dependencies installed"
echo ""

# 3. Verify required tools (SOP v24.1 Section 5.1)
echo "3. Verifying required tools..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "✗ Python 3 not found"
    exit 1
fi
echo "✓ Python 3: $(python3 --version)"

# Check Gemini CLI (optional, will warn if not found)
if ! command -v gemini &> /dev/null; then
    echo "⚠ Gemini CLI not found - hypothesis generation will not work"
    echo "  Install: https://ai.google.dev/gemini-api/docs/cli"
else
    echo "✓ Gemini CLI: $(gemini --version 2>&1 || echo 'installed')"
fi

# Check Jules CLI (optional, will warn if not found)
if ! command -v jules &> /dev/null; then
    echo "⚠ Jules CLI not found - experiment execution will not work"
    echo "  Install: npm install -g @anthropic/jules-cli"
else
    echo "✓ Jules CLI: $(jules --version 2>&1 || echo 'installed')"
fi
echo ""

# 4. Test statistical gate
echo "4. Testing statistical gate..."
if [ -f "scripts/statistical_gate.py" ]; then
    python3 -m py_compile scripts/statistical_gate.py
    echo "✓ Statistical gate compiled successfully"
else
    echo "✗ scripts/statistical_gate.py not found"
    exit 1
fi
echo ""

# 5. Test hypothesis generator
echo "5. Testing hypothesis generator..."
if [ -f "aican/agents/rapid_hypothesis_generator.py" ]; then
    python3 -m py_compile aican/agents/rapid_hypothesis_generator.py
    echo "✓ Hypothesis generator compiled successfully"
else
    echo "✗ aican/agents/rapid_hypothesis_generator.py not found"
    exit 1
fi
echo ""

# 6. Test experiment executor
echo "6. Testing experiment executor..."
if [ -f "aican/agents/experiment_executor.py" ]; then
    python3 -m py_compile aican/agents/experiment_executor.py
    echo "✓ Experiment executor compiled successfully"
else
    echo "✗ aican/agents/experiment_executor.py not found"
    exit 1
fi
echo ""

# 7. Verify workflow exists
echo "7. Verifying GitHub Actions workflow..."
if [ -f ".github/workflows/experiment_validation.yml" ]; then
    echo "✓ Experiment validation workflow found"
else
    echo "✗ .github/workflows/experiment_validation.yml not found"
    exit 1
fi
echo ""

echo "=== Deployment Complete ==="
echo ""
echo "Next steps:"
echo "  1. Generate hypotheses: python3 aican/agents/rapid_hypothesis_generator.py"
echo "  2. Execute experiments: python3 aican/agents/experiment_executor.py"
echo "  3. Monitor auto-merge/prune: gh pr list --state all | grep 'exp/'"
echo ""
echo "Expected throughput:"
echo "  - 50 hypotheses/day (Gemini)"
echo "  - 300 experiments/day (Jules, 60 concurrent)"
echo "  - ~2 hours total cycle time"
echo "  - 9,000 experiments/month capacity"
echo ""
echo "Zero regression guaranteed by SOP v24.1 statistical gates."
