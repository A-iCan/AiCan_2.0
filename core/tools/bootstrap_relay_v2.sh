#!/bin/bash
# Bootstrap relay v2 from P1
cd ~/DevAge/s23g
python3 tools/cc_command_relay_v2.py > logs/cc_relay_v2.log 2>&1 &
RELAY_PID=$!
sleep 2
if ps -p $RELAY_PID > /dev/null; then
  echo "✅ Relay v2 running: PID $RELAY_PID"
  echo "{\"status\":\"SUCCESS\",\"pid\":$RELAY_PID,\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" > outcome_locks/bootstrap_relay_v2.json
else
  echo "❌ Relay v2 failed to start"
  echo "{\"status\":\"FAIL\",\"pid\":null,\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" > outcome_locks/bootstrap_relay_v2.json
  exit 1
fi
