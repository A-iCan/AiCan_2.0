#!/usr/bin/env bash
set -euo pipefail
command -v /opt/homebrew/bin/gh >/dev/null 2>&1 || { echo "Install GitHub CLI first: brew install gh"; exit 1; }
/opt/homebrew/bin/gh extension install github/gh-copilot || true
echo "Try: gh copilot explain 'last error'  | gh copilot suggest"
