#!/usr/bin/env bash
while true; do
  LATEST=$(ls -t ~/DevAge/s23g/coordination/CC_TO_CD_*.json 2>/dev/null | head -1)
  if [ -n "$LATEST" ]; then
    TIMESTAMP=$(stat -f %m "$LATEST")
    NOW=$(date +%s)
    AGE=$((NOW - TIMESTAMP))
    if [ $AGE -lt 60 ]; then
      echo "{\"ts\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"event\":\"new_cc_file\",\"file\":\"$(basename $LATEST)\",\"age_sec\":$AGE}" >> ~/DevAge/s23g/bus/agent_registry.jsonl
    fi
  fi
  sleep 30
done
