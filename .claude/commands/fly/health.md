---
description: Check Fly /api/health
allowed-tools: Bash
(*)
---
curl -s "http://localhost:${FLY_PORT:-3006}/api/health" | jq .
