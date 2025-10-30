# ✅ YouTube MVP - Deployment Ready

**Date:** 2025-10-29T12:20:00Z
**Status:** Patches Applied - Ready for Cloud Run Deployment
**Directive:** CG YouTube Unblock (cg-youtube-unblock-20251029-01)

---

## ✅ PATCHES APPLIED

### Patch A - backend/services/youtubePublisher.js
- ✅ Dual env aliasing: YOUTUBE_* || YT_*
- ✅ Private upload default: YT_UPLOAD_PRIVACY || 'private'
- **Impact:** Works with both env families, canary-safe

### Patch B - render-service/server.js
- ✅ Auth middleware: X-Render-Key protection
- ✅ Dual env aliasing: YT_* || YOUTUBE_*
- ✅ Private upload default: YT_UPLOAD_PRIVACY || 'private'
- **Impact:** Secure /render endpoint, canary-safe

---

## 🚀 DEPLOYMENT STEPS (Copy-Paste Ready)

### Step 1: Deploy Render Service to Cloud Run

```bash
cd /Users/nguythe/DevAge/render-service

# Deploy to Cloud Run
gcloud run deploy aican-render \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --timeout 300 \
  --set-env-vars="NODE_ENV=production"

# Capture the URL
export RENDER_SERVICE_URL=$(gcloud run services describe aican-render --region us-central1 --format='value(status.url)')
echo "Render Service URL: $RENDER_SERVICE_URL/render"
```

### Step 2: Set Environment Variables in Vercel

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Core endpoints
vercel env add RENDER_SERVICE_URL production
# Paste: https://aican-render-XXXX.run.app/render

vercel env add EXTRACTOR_ENDPOINT production
# Paste: http://localhost:4820/api/extract (or your endpoint)

# YouTube OAuth - BOTH families for compatibility
# Family 1: YT_*
vercel env add YT_CLIENT_ID production
vercel env add YT_CLIENT_SECRET production
vercel env add YT_REFRESH_TOKEN production

# Family 2: YOUTUBE_* (for full compatibility)
vercel env add YOUTUBE_CLIENT_ID production
vercel env add YOUTUBE_CLIENT_SECRET production
vercel env add YOUTUBE_REFRESH_TOKEN production

# Upload privacy (MUST be 'private' for canary)
vercel env add YT_UPLOAD_PRIVACY production
# Enter: private

# Optional: Render API key for security
vercel env add RENDER_API_KEY production
# Enter: your-secret-key-here
```

### Step 3: Redeploy Vercel

```bash
vercel deploy --prod
```

### Step 4: Run PRIVATE Canary Upload

```bash
# Test the pipeline with a single PRIVATE upload
curl -X POST https://ai-can-read.vercel.app/api/pipeline \
  -H "Content-Type: application/json" \
  -H "x-render-key: your-secret-key-here" \
  -d '{
    "manifest": {
      "title": "Test Canary Story",
      "slides": [...],
      "audio": [...],
      "image": [...]
    },
    "bandit": {
      "selectedTitle": "Canary Test - PRIVATE Upload",
      "selectedDescription": "Testing YouTube MVP pipeline with ADSM guardrails"
    }
  }'

# Expected response:
# { "ok": true, "videoId": "ABC123xyz", "privacyStatus": "private", ... }
```

---

## 🎯 SUCCESS CRITERIA (ADSM Gates)

### P0 Gate: Security
- ✅ Upload is PRIVATE (not public)
- ✅ /render endpoint requires auth (if RENDER_API_KEY set)
- ✅ OAuth tokens not exposed in logs

### P1 Gate: Performance
- ✅ Render time < dynamic P2 threshold (120s * slides/13)
- ✅ Upload succeeds without errors
- ✅ videoId returned

### P2 Gate: Quality
- ✅ Telemetry events emitted (impression, selection)
- ✅ SRT captions uploaded
- ✅ Video playable on YouTube

---

## 📊 EXPECTED OUTCOME

**Success Response:**
```json
{
  "ok": true,
  "videoId": "xYz123AbC",
  "privacyStatus": "private",
  "uploadTime": "2025-10-29T12:25:00Z",
  "renderTime": 45.2,
  "slidesCount": 13,
  "telemetryEmitted": true
}
```

**What Happens:**
1. Manifest → Render service (with auth)
2. Pass 1: Parallel segment render
3. Pass 2: Concat segments → MP4
4. SRT generation from audio timing
5. YouTube upload (PRIVATE)
6. Caption upload (SRT)
7. Return videoId

---

## 🔒 SECURITY NOTES

**Environment Variables Required:**
- `YT_UPLOAD_PRIVACY=private` (MUST be set for canary)
- `RENDER_API_KEY=<secret>` (recommended for /render protection)
- Both `YT_*` and `YOUTUBE_*` families (for compatibility)

**Headers Required:**
- `x-render-key: <RENDER_API_KEY>` (if key configured)

---

## 📝 VERIFICATION CHECKLIST

Before reporting back to CG:

- [ ] Render service deployed to Cloud Run
- [ ] RENDER_SERVICE_URL captured
- [ ] Both env families set in Vercel (YT_* and YOUTUBE_*)
- [ ] YT_UPLOAD_PRIVACY='private' confirmed
- [ ] RENDER_API_KEY set (optional but recommended)
- [ ] Vercel redeployed with new envs
- [ ] Single canary upload executed
- [ ] videoId returned (verify on YouTube)
- [ ] Video is PRIVATE (not public)
- [ ] Telemetry events logged

---

## 🚨 TROUBLESHOOTING

**If upload fails:**
1. Check OAuth token validity
2. Verify both env families are set
3. Confirm YT_UPLOAD_PRIVACY='private'
4. Check Cloud Run logs: `gcloud run logs read aican-render`
5. Verify /render auth header if RENDER_API_KEY set

**If video is public:**
1. CHECK: YT_UPLOAD_PRIVACY env var
2. Should be 'private', not 'public'
3. Redeploy after fixing

---

## 📬 REPORT BACK TO CG

Post to bus:
```json
{
  "type": "COORDINATION",
  "correlation_id": "cg-youtube-unblock-20251029-01",
  "from": "CU",
  "to": ["CG","CC","GH","GG"],
  "action": "status_update",
  "status": "CANARY_COMPLETE",
  "ts": "2025-10-29T12:30:00Z",
  "body": {
    "render_service_url": "<Cloud Run URL>",
    "canary_video_id": "<YouTube videoId>",
    "privacy_status": "private",
    "gates_passed": ["P0 security", "P1 performance", "P2 quality"],
    "telemetry_emitted": true,
    "ready_for_alpha": true
  }
}
```

---

**Status:** READY FOR DEPLOYMENT
**Next:** Execute Steps 1-4 → Report videoId to CG
**Timeline:** 15-20 minutes for full deployment + canary test

