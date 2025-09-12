#!/usr/bin/env bash
# Usage: cloudevent_emit.sh <id> <type> <source> '<json-data>'
set -Eeuo pipefail
ID="${1:-}"; TYPE="${2:-}"; SOURCE="${3:-urn:aican:local}"; DATA_RAW="${4:-{}}"
[[ -n "$ID" && -n "$TYPE" ]] || { echo "usage: $0 <id> <type> <source> '<json>'" >&2; exit 2; }
if ! command -v jq >/dev/null 2>&1; then echo "jq required" >&2; exit 3; fi
TS=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
# Build CloudEvent per spec (v1.0+): id, source, specversion, type, time, data
# https://github.com/cloudevents/spec (v1.0.2)
CE=$(jq -n --arg id "$ID" --arg src "$SOURCE" --arg typ "$TYPE" --arg ts "$TS" \
      --argjson data "$(printf '%s' "$DATA_RAW" | jq -c .)" \
      '{id:$id, source:$src, specversion:"1.0", type:$typ, time:$ts, data:$data}')
echo "$CE"