#!/usr/bin/env bash
set -euo pipefail
# Runs MasterTAAAgent smoke and a minimal orchestrator task, then posts results to Bus

BUS_FILE="${BUS:-/Users/nguythe/DevAge/bus/message_bus.jsonl}"
APP_ID="CU1"
TO='["ALL"]'
PRIORITY="P0"
SOP="SmokeValidation"
STREAM="smoke_run"
TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
CID="cu1-smoke-$(date -u +%Y%m%dT%H%M%SZ)"
EVENT_ID="evt-$(date +%s)-$RANDOM"

mkdir -p "$(dirname "$BUS_FILE")"

SMOKE_DIR="/Users/nguythe/DevAge_clean"
PYTHON="${PYTHON:-python3}"

run_taa() {
  set +e
  output="$("$PYTHON" "$SMOKE_DIR/aican/agents/master_taa_agent.py" 2>&1)"
  code="$?"
  set -e
  echo "$output" > /tmp/taa_smoke.out
  echo "$code"
}

run_orch_task() {
  set +e
  output="$("$PYTHON" - <<'PY'
import asyncio, json, sys
sys.path.insert(0, "/Users/nguythe/DevAge_clean")
from aican.orchestrator.core import AiCanOrchestrator
async def main():
    orch = AiCanOrchestrator()
    await orch.initialize()
    res = await orch.execute({
        "type": "task",
        "task_id": "smoke_task_1",
        "description": "format code snippet",
        "domain": "code",
        "required_capabilities": ["python_code"],
        "complexity": "simple",
        "context": {"snippet": "print('hello')"}
    })
    print(json.dumps(res))
asyncio.run(main())
PY
  )"
  code="$?"
  set -e
  echo "$output" > /tmp/orch_smoke.out
  echo "$code"
}

taa_code="$(run_taa)"
orch_code="$(run_orch_task)"

taa_head="$(head -n 40 /tmp/taa_smoke.out | tr '"' "'" | sed 's/\\/\\\\/g' | sed 's/[[:cntrl:]]//g' )"
orch_head="$(head -n 20 /tmp/orch_smoke.out | tr -d '\n' | tr -d '\r' | tr '"' "'" | sed 's/\\/\\\\/g')"

payload="$(cat <<JSON
{
  "taa_smoke": {"exit_code": $taa_code, "head": "$taa_head"},
  "orchestrator_smoke": {"exit_code": $orch_code, "json": "$orch_head"}
}
JSON
)"

verify_cmd="test -f /tmp/taa_smoke.out && test -f /tmp/orch_smoke.out && echo ok || echo fail"
verify_out="$((test -f /tmp/taa_smoke.out && test -f /tmp/orch_smoke.out && echo ok) || echo fail)"

cat >> "$BUS_FILE" <<JSONL
{"from":"$APP_ID","to":$TO,"priority":"$PRIORITY","sop":"$SOP","type":"STATUS","ts":"$TS","correlation_id":"$CID","stream":"$STREAM","payload":$payload,"event_id":"$EVENT_ID","verification":{"command":"$verify_cmd","output":"$verify_out","timestamp":"$TS","agent_id":"CU1"}}
JSONL

echo "Smoke complete. Posted STATUS correlation_id=$CID to $BUS_FILE"


