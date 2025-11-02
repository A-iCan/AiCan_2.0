---
description: Run AiCan phases in order (Capture → Enrich → Research → Build → Deploy)
allowed-tools: Bash(*)
---

Execute the complete AiCan pipeline:

```bash
#!/usr/bin/env bash
set -e
export AICAN_LOGDIR="${AICAN_LOGDIR:-.aican_logs/AiCanFly}"
echo "🚀 Starting AiCan Pipeline"
echo "========================="

echo "📋 Phase 1/5: Capture"
claude run capture

echo "🎨 Phase 2/5: Enrich"
claude run enrich

echo "🔬 Phase 3/5: Research"
claude run research

echo "🔨 Phase 4/5: Build"
claude run build

echo "🚀 Phase 5/5: Deploy"
claude run deploy

echo "========================="
echo "✅ Pipeline Complete!"
[[ -f "${AICAN_LOGDIR}/deploy_url.txt" ]] && echo "🌐 Live at: $(cat ${AICAN_LOGDIR}/deploy_url.txt)"
```
