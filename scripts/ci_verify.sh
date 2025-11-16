#!/usr/bin/env bash
set -euo pipefail

echo "🛡️  Anti-Hallucination Verification Gate"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ -f "requirements.txt" ]; then
  echo "📦 Installing dependencies..."
  python3 -m pip install -q --upgrade pip >/dev/null
  python3 -m pip install -q -r requirements.txt >/dev/null
fi

export PYTHONPATH="${PYTHONPATH:-/workspace}:$(pwd)"

if [ -f scripts/verify_routes.py ]; then
  echo "🔎 Verifying API routes..."
  python3 scripts/verify_routes.py
fi

echo "🔎 Running system verification..."
python3 scripts/verify_system_state.py

echo "🔎 Verifying domain models..."
python3 scripts/verify_claim.py domain_models_functional

echo "✅ Verification gate passed"
