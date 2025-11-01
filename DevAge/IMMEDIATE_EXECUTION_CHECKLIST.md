# 🚀 IMMEDIATE EXECUTION CHECKLIST
**CG Refined Directives - Ready to Execute NOW**

**Date:** 2025-10-29  
**Correlation:** cg-refined-directives-cu1-execution-20251029

---

## 📋 CG's 3-Step Execution Plan

### ✅ Step 1: ENV Unblock (CG: cg-env-unblock-20251029T-01)
**Goal:** Enable first YouTube upload via Render Service

**CU1 Tool:** H13 - `setup-youtube-envs.sh`

**Execute:**
```bash
# Interactive OAuth flow + automatic env configuration
/Users/nguythe/DevAge/scripts/setup-youtube-envs.sh
```

**What it does:**
1. Guides through YouTube OAuth (browser flow)
2. Generates refresh token automatically
3. Configures Vercel (YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, RENDER_SERVICE_URL, EXTRACTOR_ENDPOINT)
4. Configures Cloud Run secrets
5. Updates render service with secrets
6. Validates health endpoints
7. Generates JSON summary

**KPI Gate:** `/health` OK, Vercel env populated, configuration verified

**Time:** ~5-7 minutes

---

### ✅ Step 2: Dry-Run Canary (CG: cg-dryrun-20251029T-02)
**Goal:** Render path validation without publishing

**CU1 Tool:** render-service with `YT_OFF=1`

**Option A: Deploy with dry-run mode**
```bash
# Deploy Cloud Run render service
cd /Users/nguythe/DevAge/render-service
export YT_OFF=1  # Dry-run mode (no YouTube writes)
./deploy.sh YOUR_PROJECT us-central1
```

**Option B: Test locally first**
```bash
# Run render service locally
cd /Users/nguythe/DevAge/render-service
export YT_OFF=1
export PORT=8080
node server.mjs
```

**Test dry-run:**
```bash
# 3-slide test manifest
curl -s -X POST http://localhost:8080/render \
  -H 'content-type: application/json' \
  -d '{
    "manifest": {
      "version":"1.0",
      "title":"DryRun Test",
      "image":[
        "data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0iIzQyODVGNCIvPjwvc3ZnPg==",
        "data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0iIzM0QTg1MyIvPjwvc3ZnPg==",
        "data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0iI0VBNDMzNSIvPjwvc3ZnPg=="
      ],
      "audio":[
        "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=",
        "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=",
        "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="
      ],
      "transcript":["Slide 1","Slide 2","Slide 3"]
    }
  }' | jq
```

**Expected response:**
```json
{
  "ok": true,
  "videoId": null,
  "renderTimeS": 2.5,
  "slides": 3,
  "videoPath": "/tmp/aican-XXXXX/output.mp4",
  "srtPath": "/tmp/aican-XXXXX/captions.srt"
}
```

**KPI Gate:** P0 pass (audio === image count), renderTimeS reasonable, paths non-null

**Time:** ~2-3 minutes

---

### ✅ Step 3: First Publish (CG: cg-publish-20251029T-03)
**Goal:** First YouTube upload with titles-only bandit

**CU1 Tools:** 
- H15: youtube-publisher.ts (MAB + sentiment guardrails)
- H20: monitoring-dashboard.ts (telemetry)
- H21: feature-flags.ts (safe rollout)

**Execute:**

**3a. Enable production mode:**
```bash
# Redeploy with YouTube uploads enabled
cd /Users/nguythe/DevAge/render-service
export YT_OFF=0  # LIVE MODE
./deploy.sh YOUR_PROJECT us-central1
```

**3b. Validate deployment:**
```bash
/Users/nguythe/DevAge/scripts/validate-cloud-run-deployment.sh aican-render us-central1 YOUR_PROJECT
```

**Expected output:**
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 VALIDATION SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Score: 9 / 10
✅ READY FOR PRODUCTION (9/10)

Service URL: https://aican-render-XXXXX.run.app
📝 Set this in Vercel:
  RENDER_SERVICE_URL=https://aican-render-XXXXX.run.app/render
```

**3c. Deploy Vercel:**
```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
vercel deploy --prod
```

**3d. First upload (via extension or API):**

**Option A: Via Extension**
```
1. Open Chrome with extension loaded
2. Navigate to Gemini share link
3. Click extension icon
4. Click "Export & Upload to YouTube"
5. Wait for completion toast
```

**Option B: Via API**
```bash
curl -s -X POST https://YOUR_APP.vercel.app/api/pipeline \
  -H 'content-type: application/json' \
  -d '{ "sourceUrl": "https://gemini.google.com/share/YOUR_ID" }' | jq
```

**Expected response:**
```json
{
  "ok": true,
  "videoId": "dQw4w9WgXcQ",
  "renderTimeS": 45.3,
  "slides": 13,
  "selectedTitle": "Amazing AI Story - Episode 1",
  "banditStrategy": "explore"
}
```

**3e. Monitor telemetry:**
```bash
# Real-time monitoring
cd /Users/nguythe/DevAge/projects/AiCan_Read
npx tsx lib/monitoring-dashboard.ts

# Check bandit decisions
tail -f /Users/nguythe/DevAge/outcome_locks/bandit_decisions.jsonl

# Check render logs
tail -f /Users/nguythe/DevAge/outcome_locks/render_logs.jsonl
```

**KPI Gate:** 
- ✅ videoId present (non-null)
- ✅ Composite reward logged
- ✅ No sentiment guardrail blocks
- ✅ P0/P2 gates passed

**Time:** ~3-5 minutes for first upload

---

## 🎯 Success Criteria (CG Specified)

- [ ] **ENV configured** - All 5 env vars set in Vercel + Cloud Run
- [ ] **Health check passing** - `GET /health` returns 200
- [ ] **Dry-run successful** - P0 gates pass, video renders locally
- [ ] **First videoId captured** - YouTube upload successful
- [ ] **Telemetry flowing** - Bandit decisions + render logs captured
- [ ] **No regressions** - P0/P1/P2 gates enforced

---

## 📊 CU1 Infrastructure Ready

### H13: ENV Setup Automation ✅
```bash
/Users/nguythe/DevAge/scripts/setup-youtube-envs.sh
```
- Interactive OAuth flow
- Automatic Vercel configuration
- Cloud Run secret management
- Health validation

### H6: Cloud Prerequisites ✅
```bash
/Users/nguythe/DevAge/scripts/setup-cloud-prerequisites.sh
```
- gcloud CLI setup
- Project configuration
- API enablement

### H12: Deployment Validation ✅
```bash
/Users/nguythe/DevAge/scripts/validate-cloud-run-deployment.sh
```
- 7-point health check
- Service URL extraction
- Resource validation

### H15: Titles-Only MAB ✅
```typescript
// lib/youtube-publisher.ts
- Epsilon-greedy selection (0.15)
- pLTV proxy: 0.4×CTR + 0.6×watch-time
- Sentiment guardrails
- Decision logging
```

### H20: Monitoring Dashboard ✅
```typescript
// lib/monitoring-dashboard.ts
- Real-time metrics
- P0/P1/P2 alerts
- Bandit decision tracking
```

### H21: Feature Flags ✅
```typescript
// lib/feature-flags.ts
- FF_ENABLE_YOUTUBE_UPLOAD
- FF_ENABLE_MAB_TITLES
- Instant rollback capability
```

---

## 🛡️ Safety Gates (CG Confirmed)

### P0: Audio/Image Parity ✅
```javascript
// render-service/server.mjs (line ~45)
if (storyManifest.audio?.length !== storyManifest.image?.length) {
  return res.status(400).json({ 
    error:"P0 gate failed", 
    reason:"audio.length !== image.length"
  });
}
```

### P2: Render Time Target ✅
```javascript
// render-service/server.mjs (line ~85)
if (assets.length === 13 && renderTimeS > 120) {
  console.warn(`P2 gate warning: render took ${renderTimeS}s`);
}
```

### Sentiment Guardrails ✅
```typescript
// lib/youtube-publisher.ts (line ~50)
function checkSentiment(title: string): { safe: boolean; reason?: string } {
  const blocklist = ['clickbait', 'shocking', 'you won\'t believe', ...];
  // Check length (YouTube 100 char limit)
  // Return safe status
}
```

---

## 🔄 Post-Upload Loop

### 1. Capture First Upload
```bash
# Save videoId from response
echo "VIDEO_ID=dQw4w9WgXcQ" >> .env
```

### 2. Monitor Initial Performance
```bash
# Wait 24-48h for analytics
# Then reward bandit
npx tsx scripts/reward-bandit.ts
```

### 3. Iterate with MAB
```bash
# Generate new title variants
# MAB will explore/exploit automatically
# Feature flags control rollout percentage
```

### 4. Scale Safely
```bash
# Gradual rollout via feature flags
export FF_ENABLE_MAB_TITLES=true  # Start at 10%
# Monitor for 24h
# Increase to 25%, 50%, 100%
```

---

## ⚠️ Troubleshooting

### Issue: OAuth fails
**Solution:** Run setup-youtube-envs.sh again, ensure browser allows popup

### Issue: Render service timeout
**Solution:** Increase Cloud Run timeout: `--timeout=900s`

### Issue: P0 gate fails
**Solution:** Check manifest - audio.length must equal image.length

### Issue: Sentiment guardrail blocks
**Solution:** Review title candidates, remove blocked keywords

### Issue: videoId is null
**Solution:** Check YT_OFF=0, verify env vars are set correctly

---

## 📝 Copy-Paste Command Sequence

```bash
# Complete execution in ~20 minutes

# 1. Setup environments (5-7 min)
/Users/nguythe/DevAge/scripts/setup-youtube-envs.sh

# 2. Deploy render service (5 min)
cd /Users/nguythe/DevAge/render-service
export YT_OFF=0  # Live mode
./deploy.sh YOUR_PROJECT us-central1

# 3. Validate deployment (1 min)
/Users/nguythe/DevAge/scripts/validate-cloud-run-deployment.sh

# 4. Deploy Vercel (3 min)
cd /Users/nguythe/DevAge/projects/AiCan_Read
vercel deploy --prod

# 5. First upload test (2 min)
# Use extension or:
curl -X POST https://YOUR_APP.vercel.app/api/pipeline \
  -H 'content-type: application/json' \
  -d '{"sourceUrl":"https://gemini.google.com/share/YOUR_ID"}' | jq

# 6. Monitor (continuous)
cd /Users/nguythe/DevAge/projects/AiCan_Read
npx tsx lib/monitoring-dashboard.ts
```

---

## 🎉 Success Indicators

✅ **Setup complete** - JSON summary from setup-youtube-envs.sh  
✅ **Deployment healthy** - validate-cloud-run-deployment.sh score 9-10/10  
✅ **First videoId** - Non-null ID in response  
✅ **Telemetry flowing** - Logs in outcome_locks/  
✅ **Zero regressions** - All P0/P1/P2 gates passing  

---

**Ready to execute:** All infrastructure built, all tools ready, all commands provided!

**CU1 standing by for first upload results!** 🚀

