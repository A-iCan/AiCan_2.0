#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-python3}"

echo "=== [A]iCan Daily Systems – $(date -u +"%Y-%m-%dT%H:%M:%SZ") ==="

# 1) Offline Scientific Gate (if present)
if [ -f "scripts/offline_scientific_gate.py" ]; then
  echo
  echo ">>> Step 1: Offline Scientific Gate (dry-run)"
  "${PYTHON}" scripts/offline_scientific_gate.py || {
    echo "❌ offline_scientific_gate.py failed – aborting daily run."
    exit 1
  }
else
  echo "⚠️ scripts/offline_scientific_gate.py not found – skipping CI/pruner stage."
fi

# 2) Monetization Autopilot
if [ -f "scripts/monetization_autopilot.py" ]; then
  echo
  echo ">>> Step 2: Monetization Autopilot"
  "${PYTHON}" scripts/monetization_autopilot.py || {
    echo "❌ monetization_autopilot.py failed."
    exit 1
  }
else
  echo "⚠️ scripts/monetization_autopilot.py not found – skipping monetization stage."
fi

echo
echo "✅ [A]iCan Daily Systems completed."
