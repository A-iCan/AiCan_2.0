---
description: Reject paused Tu orchestration and stop deployment
allowed-tools: Bash(*)
---

```bash
python3 apps/aican-dev/agents/tu_resume.py --thread "${THREAD:?Set THREAD from Tu logs}" --reject
```

## Usage Example:
```bash
# Get thread ID from Tu orchestration logs, then:
export THREAD="tu-123456789"
# Then run: /tu/reject
```

## What This Does:
1. ❌ Rejects the deployment
2. 🛑 Stops the orchestration
3. 📋 Logs the rejection reason

The orchestration will end with "failed" status due to human rejection.
