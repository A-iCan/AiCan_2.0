#!/usr/bin/env bash
set -euo pipefail

echo "Posting Jules directives to Team Bus (Issue #216)…"

post_bus () {
  local BODY="$1"
  gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "$(printf '```bus\n%s\n```' "$BODY")"
}

ACK='{"type":"COORDINATION","sop":"v23.0","correlation_id":"jules-init-ACK-'"$(date -u +%Y%m%dT%H%M%SZ)"'","from":"CG","to":["ALL"],"action":"ack","status":"ACK","ts":"'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'","body":{"note":"CG online. Initializing Jules MergeProof tracks."}}'
post_bus "$ACK"

DIR_BJ_TESTS='{"type":"DIRECTIVE","sop":"v23.0","correlation_id":"jules-bj-tests-001","from":"CG","to":["Jules"],"action":"run_task","status":"START","ts":"'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'","target_path":"DevAge/outcomes/jules-bj-tests-001.json","body":{"note":"Generate 381 S17+I18 tests","track":"blackjack","outputs":["tests/lib/blackjack.strategy.spec.ts"]}}'
post_bus "$DIR_BJ_TESTS"

DIR_READ_ADSM='{"type":"DIRECTIVE","sop":"v23.0","correlation_id":"jules-read-adsm-001","from":"CG","to":["Jules"],"action":"run_task","status":"START","ts":"'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'","target_path":"DevAge/outcomes/jules-read-adsm-001.json","body":{"note":"Wire ADSM-Lite gates to apps/read","track":"aican_read","outputs":[".github/workflows/adsm-lite.yml"]}}'
post_bus "$DIR_READ_ADSM"

echo "✅ Posted ACK + 2 DIRECTIVEs"

