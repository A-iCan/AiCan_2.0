---
description: Check AiCan pipeline status and logs
allowed-tools: Bash(*)
---

```bash
#!/usr/bin/env bash
LOGDIR="${AICAN_LOGDIR:-.aican_logs/AiCanFly}"
echo "📊 AiCan Pipeline Status"
echo "========================"
[[ -f "${LOGDIR}/pipeline.log" ]] && tail -20 "${LOGDIR}/pipeline.log"
echo ""
[[ -f "${LOGDIR}/deploy_url.txt" ]] && echo "🌐 Deployed: $(cat ${LOGDIR}/deploy_url.txt)"
[[ -f "${LOGDIR}/test_results.txt" ]] && grep -E "(PASS|FAIL|[0-9]+/88)" "${LOGDIR}/test_results.txt" | tail -3
```
