#!/usr/bin/env bash
set -euo pipefail
BASE="${1:?Usage: $0 <base_url>}"
curl -sS "$BASE/api/_routes" | jq -r '.routes[]' | while read -r r; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "$BASE$r")
  echo "$r => $code"
  if [ "$code" -ge 500 ]; then echo "Server error at $r" && exit 1; fi
done
