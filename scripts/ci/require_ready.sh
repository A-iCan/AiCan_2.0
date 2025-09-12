#!/usr/bin/env bash
set -Eeuo pipefail
url="${1:-http://localhost:9004/ready}"
for i in {1..60}; do
  code="$(curl -fsS -o /dev/null -w "%{http_code}" "$url" || true)"
  if [ "$code" = "200" ]; then echo "[PROBE] ✅ READY: $url"; exit 0; fi
  sleep 1
done
echo "[PROBE] ❌ NOT READY: $url"; exit 1
