---
description: Start Tu orchestration with a goal (pauses at approval gate)
allowed-tools: Bash(*)
---

```bash
python3 apps/aican-dev/agents/tu_supervisor.py --goal "${GOAL:?Set GOAL variable}" --source "claude_cli"
```

## Usage Example:
```bash
# Set the goal and run
export GOAL="Build AiCan Fly productivity dashboard with real-time metrics"
# Then run: /tu/orchestrate
```

## What Tu Does:
1. 🎯 Creates execution plan based on AiCan phases
2. 🤝 Delegates to specialized agents (capture, enrich, research, build)
3. 🔒 Runs security validation
4. ⏸️  Pauses for human approval
5. 🚀 Executes deployment after approval

## Next Steps:
After Tu pauses, approve with: `/tu/approve` (set THREAD from logs)
