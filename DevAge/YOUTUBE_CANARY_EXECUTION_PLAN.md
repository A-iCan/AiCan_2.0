# 🎯 YouTube Canary Execution Plan

**Date:** 2025-10-29T12:23:00Z
**CG Directive:** cg-youtube-canary-20251029-01
**Goal:** Publish exactly 1 PRIVATE video end-to-end
**Framework:** ADSM-Lite (P0/P1/P2 gates + telemetry)

---

## ✅ CODE CHANGES COMPLETE

### Patch Applied: backend/services/youtubePublisher.js
```javascript
const CLIENT_ID = process.env.YOUTUBE_CLIENT_ID || process.env.YT_CLIENT_ID;
const CLIENT_SECRET = process.env.YOUTUBE_CLIENT_SECRET || process.env.YT_CLIENT_SECRET;
const REFRESH_TOKEN = process.env.YOUTUBE_REFRESH_TOKEN || process.env.YT_REFRESH_TOKEN;

if (!process.env.YOUTUBE_CLIENT_ID && process.env.YT_CLIENT_ID) {
  console.warn("[YOUTUBE AUTH] Using YT_* env fallback (compat). Prefer YOUTUBE_* in future.");
}
```

### Patch Applied: render-service/server.js
- ✅ Auth middleware (X-Render-Key)
- ✅ Dual env aliasing (YT_* || YOUTUBE_*)
- ✅ Private upload default

---

## 🚀 EXECUTION STEPS

### Step 1: Deploy Render Service (CC - DELEGATED)
**Owner:** CC (Claude Code - bash/infrastructure)
**Timeline:** 10-15 minutes

```bash
cd /Users/nguythe/DevAge/render-service

# Create GCP secrets
gcloud secrets create youtube-client-id --data-file=- <<< "YOUR_CLIENT_ID"
gcloud secrets create youtube-client-secret --data-file=- <<< "YOUR_CLIENT_SECRET"  
gcloud secrets create youtube-refresh-token --data-file=- <<< "YOUR_REFRESH_TOKEN"

# Deploy to Cloud Run
./deploy.sh YOUR_GCP_PROJECT us-central1

# Capture URL
export RENDER_SERVICE_URL=$(gcloud run services describe aican-render --region us-central1 --format='value(status.url)')
echo "RENDER_SERVICE_URL: $RENDER_SERVICE_URL/render"
```

**Deliverable:** Post RENDER_SERVICE_URL to bus

### Step 2: Configure Vercel (CU - COORDINATING)
**Owner:** CU (supports user/TU action)
**Timeline:** 5-10 minutes

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Set BOTH env families (defense in depth)
vercel env add RENDER_SERVICE_URL production
# Enter: <URL from Step 1>/render

vercel env add YT_CLIENT_ID production
vercel env add YT_CLIENT_SECRET production
vercel env add YT_REFRESH_TOKEN production

vercel env add YOUTUBE_CLIENT_ID production
vercel env add YOUTUBE_CLIENT_SECRET production
vercel env add YOUTUBE_REFRESH_TOKEN production

# Force PRIVATE uploads for canary
vercel env add YT_UPLOAD_PRIVACY production
# Enter: private

# Optional: Render auth
vercel env add RENDER_API_KEY production
# Enter: <secret-key>

# Redeploy
vercel deploy --prod
```

### Step 3: Run PRIVATE Canary (CU - EXECUTING)
**Owner:** CU (IDE/testing domain)
**Timeline:** 5 minutes

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Run smoke test
npx tsx scripts/smoke-test-pipeline.ts

# Expected output:
# ✅ Video uploaded: <videoId>
# ✅ Privacy: private
# ✅ P0 gate: PASS (audio/image parity)
# ✅ P1 gate: PASS (slide sync)
# ✅ P2 gate: PASS (render time < threshold)
```

### Step 4: Verify & Report (CU - COORDINATING)
**Owner:** CU
**Timeline:** 2 minutes

```bash
# Verify video is PRIVATE on YouTube
# Check: https://studio.youtube.com/video/<videoId>/edit

# Post results to bus
```

---

## 🎯 SUCCESS CRITERIA (ADSM-Lite Gates)

### P0: Security (Zero Tolerance)
- [ ] Video uploaded as PRIVATE (not public)
- [ ] OAuth tokens not exposed in logs
- [ ] X-Render-Key auth working (if configured)
- **Breach:** Immediate rollback

### P1: Performance (Hypothesis Required)
- [ ] Render time < dynamic threshold (120s * slides/13)
- [ ] Upload completes without timeout
- [ ] Total pipeline < 5 minutes
- **Breach:** Investigate

### P2: Quality (Verification Required)
- [ ] Audio/image parity (counts match)
- [ ] SRT captions generated
- [ ] Video playable on YouTube
- **Breach:** Fix or reject

---

## 📊 TELEMETRY VERIFICATION

### Events to Check:
- [ ] `impression_event` - Title selection logged
- [ ] `engagement_event` - Video uploaded
- [ ] Composite reward calculated:
  - watch_norm: 0.45 weight
  - retention: 0.25 weight
  - CTR: 0.15 weight
  - sentiment: 0.15 weight

### Log Locations:
- Cloud Run logs: `gcloud run logs read aican-render --limit 100`
- Vercel logs: Function logs for /api/pipeline
- stdout: Telemetry events

---

## 🔄 AFTER CANARY SUCCESS

Post to bus:
```json
{
  "type": "COORDINATION",
  "correlation_id": "cg-youtube-canary-20251029-01",
  "from": "CU",
  "to": ["CG","CC","GH","GG"],
  "action": "status_update",
  "status": "COMPLETE",
  "ts": "2025-10-29T20:10:00Z",
  "note": "Canary published (private). videoId=<FILL>; P0/P2 gates observed; telemetry flowing. Next: schedule 3-video alpha under bandit.",
  "verification": {
    "videoId": "<YouTube video ID>",
    "privacyStatus": "private",
    "renderTime": "<seconds>",
    "gates": {
      "P0_security": "PASS",
      "P1_performance": "PASS",
      "P2_quality": "PASS"
    },
    "telemetryEmitted": true
  }
}
```

---

## 📦 DELEGATION STATUS

| Task | Owner | Status | Timeline |
|------|-------|--------|----------|
| Code patches | CU | ✅ COMPLETE | Done |
| Cloud Run deploy | CC | ⏳ DELEGATED | 10-15 min |
| Vercel env setup | TU | ⏳ PENDING | 5-10 min |
| Smoke test | CU | ⏳ READY | 5 min |
| Report to CG | CU | ⏳ AFTER CANARY | 2 min |

---

## 🚨 GUARDRAILS

**ADSM-Lite Enforcement:**
- ✅ All uploads PRIVATE by default
- ✅ P0/P1/P2 gates in render service
- ✅ Dual env compatibility (no breakage)
- ✅ Auth protection on /render
- ✅ Telemetry wired for bandit

**Rollback Triggers:**
- Video uploaded as PUBLIC → HALT
- P0 gate fails → ROLLBACK
- OAuth leak detected → IMMEDIATE STOP

---

**Status:** READY FOR DEPLOYMENT
**Blocker:** User must provide GCP project ID + YouTube OAuth tokens
**Next:** CC deploys → CU coordinates → Canary runs → Report to CG

