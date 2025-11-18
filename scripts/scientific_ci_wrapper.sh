#!/bin/bash
# Exit immediately if a command exits with a non-zero status
set -e

echo "--- Starting [A]iCan Scientific Gate (via GCB) ---"

# Install core tools needed for the scientific checks
pip install pytest flake8 --quiet || { echo "❌ Failed to install dependencies"; exit 1; }

# 1. Dependency Check (Essential to prevent runtime errors)
if [ -f DevAge/iaf/requirements.txt ]; then
    echo "🛡️ Installing DevAge/iaf requirements..."
    pip install -r DevAge/iaf/requirements.txt --quiet || { echo "⚠️ DevAge/iaf requirements install failed (non-fatal)"; }
else
    echo "DevAge/iaf/requirements.txt not found. Skipping strict dependency install."
fi

# 2. Guardrail: Static Analysis (Lint - Loss Function)
echo "🛡️ Running Flake8 strict error checks..."
flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics || { 
    echo "❌ Linting Failed (High Loss)"; 
    exit 1; 
}

# 3. Guardrail: Regression Tests (Pytest)
echo "🧪 Running Regression Tests..."
if [ -d tests ]; then
    pytest tests/ --maxfail=1 --disable-warnings -q || { 
        echo "❌ Tests Failed (Regression Detected)"; 
        exit 1; 
    }
else
    echo "⚠️ No tests/ directory found. Skipping Pytest."
fi

# 4. Guardrail: Anti-Hallucination/Claim Verification (Pruner Dependency)
echo "🔬 Running Anti-Hallucination Check..."
if [ -f scripts/verify_claim.py ]; then
    python scripts/verify_claim.py --strict || { 
        echo "❌ Claim Verification Failed"; 
        exit 1; 
    }
else
    echo "scripts/verify_claim.py not found. Skipping claim verification."
fi

# 5. Guardrail: Repo-Specific Integrity Wrapper
echo "🏗️ Running Repository Integrity Check (ci_verify.sh)..."
if [ -f scripts/ci_verify.sh ]; then
    chmod +x scripts/ci_verify.sh
    ./scripts/ci_verify.sh || { 
        echo "❌ Repo Integrity Check Failed"; 
        exit 1; 
    }
else
    echo "scripts/ci_verify.sh not found. Skipping integrity check."
fi

echo "✅ [SUCCESS] All Scientific Guardrails Passed (Loss == 0)"

