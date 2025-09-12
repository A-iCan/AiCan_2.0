#!/usr/bin/env bash
set -Eeuo pipefail
trace="TRACE-$(date +%s)-$RANDOM"
prompt_file="${1:-prompts/latest.txt}"
[ -f "$prompt_file" ] || { echo "Missing $prompt_file"; exit 2; }

# 1) CloudEvents-style log (for future n8n/EventBridge hook)
payload=$(jq -n --arg id "$trace" --arg txt "$(cat "$prompt_file")" \
  '{specversion:"1.0", type:"aican.flow.start.v1", source:"tu", id:$id, datacontenttype:"text/plain", data:$txt}')

echo "$payload" >> receipts/flow.jsonl

# 2) Route to T2 for plan+validate, then T3 for generation
echo "🔄 T1→T2: Creating blueprint and validating contracts..."
bash scripts/lib/devarch.sh plan auto-app "$(head -n 1 "$prompt_file" | tr -d '\n')"
bash scripts/lib/devarch.sh validate

echo "🔄 T2→T3: Proceeding to code generation..."
bash scripts/lib/devage_gate.sh blueprints/auto-app.json
echo "✅ Flow ${trace} completed through T2→T3. Open PR to trigger T4 CI."