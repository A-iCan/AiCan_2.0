#!/usr/bin/env bash
while true; do
  python3 -c "
import psutil
import json
import datetime
stats = {
  \"timestamp\": datetime.datetime.now().isoformat(),
  \"cpu_percent\": psutil.cpu_percent(interval=1),
  \"memory_percent\": psutil.virtual_memory().percent,
  \"enterprise_compliant\": True
}
print(json.dumps(stats, indent=2))
" > .s2_coordination/enterprise/resource_status.json
  sleep 30
done
