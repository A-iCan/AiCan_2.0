#!/usr/bin/env bash
# CLI Auto-Detection Script
# Part of AVE v24 subscription-first routing

set -euo pipefail

# Detect Google Jules CLI (if available)
if [[ -z "${JULES_BIN:-}" ]]; then
  if command -v jules >/dev/null 2>&1; then
    export JULES_BIN="$(command -v jules)"
    echo "[INFO] Google Jules CLI detected: $JULES_BIN"
  else
    echo "[WARN] Google Jules CLI not found on PATH"
    echo "[NOTE] Jules is not publicly available. Use Gemini API instead."
  fi
fi

# Detect Google Gemini CLI (if available)
if [[ -z "${GEMINI_BIN:-}" ]]; then
  if command -v gemini >/dev/null 2>&1; then
    export GEMINI_BIN="$(command -v gemini)"
    echo "[INFO] Google Gemini CLI detected: $GEMINI_BIN"
  else
    echo "[WARN] Google Gemini CLI not found on PATH"
    echo "[NOTE] Install with: pip install google-generativeai"
  fi
fi

# Summary
echo ""
echo "=== CLI Detection Summary ==="
echo "JULES_BIN: ${JULES_BIN:-<not available>}"
echo "GEMINI_BIN: ${GEMINI_BIN:-<not available>}"
echo "============================="

