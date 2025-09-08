---
description: Approve paused Tu orchestration and proceed to deployment
allowed-tools: Bash(*)
---

```bash
python3 apps/aican-dev/agents/tu_resume.py --thread "${THREAD:?Set THREAD from Tu logs}" --approve
```

## Usage Example:
```bash
# Get thread ID from Tu orchestration logs, then:
export THREAD="tu-123456789"
# Then run: /tu/approve
```

## What This Does:
1. ✅ Resumes the paused Tu orchestration
2. 🚀 Proceeds with deployment phase
3. 📊 Completes the full pipeline

## Alternative:
To reject deployment: `/tu/reject` (set same THREAD)
