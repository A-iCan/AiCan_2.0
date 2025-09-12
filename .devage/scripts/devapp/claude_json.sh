#!/usr/bin/env bash
set -Eeuo pipefail
tpl="scripts/devapp/blueprint.prompt"
idea="$1"; trace="PLAN-$(date +%s)-${RANDOM}"
[ -n "$idea" ] || { echo "[ERR] provide an app idea"; exit 64; }
bin/tu-claude "$(cat "$tpl") Prompt: \"$idea\" [trace_token:$trace]"