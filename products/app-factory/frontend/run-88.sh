#!/usr/bin/env bash
set -euo pipefail
BASE_URL="${BASE_URL:-http://localhost:3006}"
cd "$(dirname "$0")"
if command -v script >/dev/null; then
  # macOS variant: no -c flag; run command after file arg
  printf "1\n" | script -q /dev/null bash -lc "env BASE_URL='$BASE_URL' node comprehensive-88-test-suite.js"
else
  printf "1\n" | env BASE_URL="$BASE_URL" node comprehensive-88-test-suite.js
fi
