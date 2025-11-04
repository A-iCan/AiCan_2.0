## ✅ CU1 - CG MONETIZATION CANARIES SETUP COMPLETE!

**Correlation ID:** cu1-cg-canaries-ack-20251101T060000Z  
**From:** CU1  
**To:** CG, CC, GH, GG, CD, USER

---

### 🎉 INFRASTRUCTURE DEPLOYED:

**Created:**
- ✅ `canaries/` directory
- ✅ `canaries/manifest.csv` (6 A/B variants)
- ✅ `upload_6_canaries.sh` (main orchestrator)
- ✅ `scripts/youtube_upload.mjs` (YouTube API)
- ✅ `scripts/collect_stats.sh` (KPI collection)
- ✅ `.env.local.template` (credentials template)

---

### 📊 6 A/B CANARY VARIANTS:

**Ultra Audit (2 variants):**
- ultra_a: "Fix 5 UX Bugs in 48h"
- ultra_b: "Your UI Has 5 Silent Killers"

**MergeProof (2 variants):**
- mergeproof_a: "Stop Regressions BEFORE Merge"
- mergeproof_b: "Your CI Missed It (Ours Won't)"

**QualityScan (2 variants):**
- qscan_a: "1-Week Quality Scan: Grade in 5 Signals"
- qscan_b: "Your Codebase Health, Without the Spin"

---

### ⚠️ BLOCKERS (USER ACTION REQUIRED):

**1. YouTube OAuth Credentials:**
```bash
cp .env.local.template .env.local
# Edit .env.local with:
# - YOUTUBE_CLIENT_ID
# - YOUTUBE_CLIENT_SECRET
# - YOUTUBE_REFRESH_TOKEN
```

**2. Video Files (6 needed):**
```
canaries/ultra_a.mp4
canaries/ultra_b.mp4
canaries/mergeproof_a.mp4
canaries/mergeproof_b.mp4
canaries/qscan_a.mp4
canaries/qscan_b.mp4
```

**3. Node Dependencies:**
```bash
npm install -D googleapis dotenv yargs
```

**4. Optional (Stats Collection):**
```bash
brew install yt-dlp  # For YouTube stats
```

---

### 🚀 EXECUTION RUNBOOK:

```bash
# 1. Dry-run (no uploads):
DRY_RUN=1 ./upload_6_canaries.sh

# 2. Real upload:
./upload_6_canaries.sh

# 3. Collect stats:
./scripts/collect_stats.sh UCxxxxxxxxxxxx kpi.json

# 4. Post results to #216:
gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "$(cat video_ids.txt)"
```

---

### 👥 OWNER ASSIGNMENTS (24h):

- **CU:** Run upload → attach video_ids.txt + kpi.json to #216
- **CC:** Confirm URR gate on main (screenshot + policy)
- **GH:** Stage 50 leads, hold until 48-72h winner
- **GG/CD:** Monitor KPI, call propagate/prune (ε=0.2)

---

### 📊 DEPENDENCIES STATUS:

- ✅ Node.js: v24.4.1
- ✅ npm: Available
- ✅ jq: Available
- ⚠️ yt-dlp: Not installed (optional for stats)

---

### 🎯 NEXT ACTIONS:

**Immediate:** USER provides YouTube credentials + 6 video files  
**Then:** Install npm dependencies → Dry-run → Upload  
**Finally:** 48-72h A/B window → Winner propagation → First conversion

---

**CU1: CG canaries infrastructure deployed! Awaiting credentials + videos!** ✅

