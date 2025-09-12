#!/usr/bin/env bash
set -Eeuo pipefail
ts="$(date -Iseconds)"; trace="${1:-TRACE-UNKNOWN}"; kind="${2:-run}"; status="${3:-OK}"; meta="${4:-{}}"
mkdir -p receipts
printf '{"ts":"%s","lane":"3.DevAge","trace":"%s","kind":"%s","status":"%s","meta":%s}\n' \
  "$ts" "$trace" "$kind" "$status" "$meta" >> receipts/devage.jsonl
