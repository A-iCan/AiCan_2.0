# YouTube Monetization Deployment Guide

**CG Directive Execution:** `cg-render-wire-2025-10-29T-01` + `cg-monetize-batch10-2025-10-29T-01`

Complete deployment guide for AiCan YouTube monetization pipeline with epsilon-greedy bandit optimization.

---

## 🏗️ Architecture

```
┌─────────────────┐
│ MV3 Extension   │ (Gemini Storybook capture)
│ v2.5-pro        │  → OpenStoryManifest v1
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Vercel API      │ (Lightweight orchestrator)
│ /api/pipeline   │  → Forwards to render service
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Cloud Run       │ (Heavy ffmpeg + YouTube)
│ Render Service  │  → Two-pass parallel rendering
│ 2 vCPU / 2 GiB  │  → P0/P1/P2 gates
└────────┬────────┘  → SRT captions
         │           → Bandit-selected metadata
         ▼
┌─────────────────┐
│ YouTube         │
│ + Analytics API │ → CTR, watch-time, RPM
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Bandit System   │ (Epsilon-greedy optimization)
│ outcome_locks/  │  → reward(arm, CTR)
└─────────────────┘  → Prune losers
```

---

## 📋 Prerequisites

### 1. YouTube OAuth Setup

Create OAuth 2.0 credentials at [Google Cloud Console](https://console.cloud.google.com/):

1. Enable **YouTube Data API v3** and **YouTube Analytics API**
2. Create OAuth 2.0 Client ID (Desktop app type)
3. Get authorization code:
   ```bash
   # Visit this URL (replace CLIENT_ID):
   https://accounts.google.com/o/oauth2/v2/auth?client_id=YOUR_CLIENT_ID&redirect_uri=urn:ietf:wg:oauth:2.0:oob&response_type=code&scope=https://www.googleapis.com/auth/youtube.upload%20https://www.googleapis.com/auth/yt-analytics.readonly&access_type=offline&prompt=consent
   ```
4. Exchange code for refresh token:
   ```bash
   curl -X POST https://oauth2.googleapis.com/token \
     -d "code=YOUR_AUTH_CODE" \
     -d "client_id=YOUR_CLIENT_ID" \
     -d "client_secret=YOUR_CLIENT_SECRET" \
     -d "redirect_uri=urn:ietf:wg:oauth:2.0:oob" \
     -d "grant_type=authorization_code"
   ```
5. Save the `refresh_token` from response

### 2. Google Cloud Project

```bash
# Set project
gcloud config set project YOUR_PROJECT_ID

# Enable services
gcloud services enable run.googleapis.com secretmanager.googleapis.com
```

---

## 🚀 Deployment Steps

### Step 1: Deploy Render Service to Cloud Run

```bash
cd /Users/nguythe/DevAge/render-service

# Create secrets
gcloud secrets create youtube-client-id --data-file=- <<< "YOUR_CLIENT_ID"
gcloud secrets create youtube-client-secret --data-file=- <<< "YOUR_CLIENT_SECRET"
gcloud secrets create youtube-refresh-token --data-file=- <<< "YOUR_REFRESH_TOKEN"

# Deploy
./deploy.sh YOUR_PROJECT_ID us-central1

# Note the service URL
export RENDER_SERVICE_URL="https://aican-render-XXXXX.run.app/render"
```

### Step 2: Configure Vercel Environment Variables

```bash
# For projects/AiCan_Read
cd /Users/nguythe/DevAge/projects/AiCan_Read

vercel env add RENDER_SERVICE_URL
# Paste: https://aican-render-XXXXX.run.app/render

vercel env add EXTRACTOR_ENDPOINT
# Paste: https://your-extractor-endpoint.vercel.app/api/extract (optional)

vercel env add YT_CLIENT_ID
vercel env add YT_CLIENT_SECRET
vercel env add YT_REFRESH_TOKEN
```

### Step 3: Run Smoke Test

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Test render service directly
npx tsx scripts/smoke-test-pipeline.ts

# Expected output:
# ✅ P0 Gate: audio.length === image.length
# ✅ RENDER SUCCESS
# ✅ P2 Gate: render_time_s ≤ 120 @ 13 slides
# 📺 YouTube: https://youtube.com/watch?v=XXXXXXXXXX
```

### Step 4: Publish 10-Video Batch with Bandit

```bash
# Publish batch
npx tsx scripts/batch-publish-10.ts

# Expected output:
# 🎬 Publishing 10-video monetization batch
# [1/10] Processing: Ocean Adventure
#    Title: Amazing AI Story: Ocean Adventure
#    ✅ Rendered in 42.3s
#    📺 YouTube: https://youtube.com/watch?v=...
# ...
# 📊 Batch Complete: 10/10 successful
```

### Step 5: Reward Bandit (Daily Cron)

After 24-48h, fetch analytics and reward:

```bash
# Fetch YouTube analytics and reward bandit
npx tsx scripts/reward-bandit.ts

# Expected output:
# 📊 Ocean Adventure:
#    Views: 1,234
#    CTR: 8.5%
#    Watch time: 567min
#    ✅ Rewarded
# ...
# 📈 Current Rankings:
# Titles:
#    1. Amazing AI Story: {topic} - 8.20% (n=45, high)
#    2. {topic} - AI Generated Masterpiece - 7.50% (n=38, high)
```

---

## 📊 KPI Gates

### P0: Data Integrity (Hard Block)
- **Gate:** `audio.length === image.length`
- **Action:** Reject render request with 400
- **Enforcement:** Render service line 46

### P1: Slide Sync (Logged)
- **Gate:** `slide_sync_error_ms ≤ threshold`
- **Action:** Log warning
- **Enforcement:** Extension + render validation

### P2: Performance (Logged)
- **Gate:** `render_time_s ≤ 120` @ 13 slides
- **Action:** Log warning
- **Enforcement:** Render service line 71

---

## 🎯 Monetization KPIs

Track these metrics in `outcome_locks/`:

1. **CTR (Click-Through Rate):** Target +8% vs baseline
2. **RPM (Revenue Per Mille):** Target +5% by D7
3. **Watch-time/Impression:** Track ↑
4. **Bandit confidence:** n ≥ 30 per arm for statistical significance

---

## 🔄 Daily Operations

### Automated Reward Loop

Set up GitHub Actions or cron:

```yaml
# .github/workflows/bandit-reward.yml
name: Daily Bandit Reward
on:
  schedule:
    - cron: '0 12 * * *' # Daily at noon UTC
  workflow_dispatch:

jobs:
  reward:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
      - run: npm ci
        working-directory: projects/AiCan_Read
      - run: npx tsx scripts/reward-bandit.ts
        working-directory: projects/AiCan_Read
        env:
          YT_CLIENT_ID: ${{ secrets.YT_CLIENT_ID }}
          YT_CLIENT_SECRET: ${{ secrets.YT_CLIENT_SECRET }}
          YT_REFRESH_TOKEN: ${{ secrets.YT_REFRESH_TOKEN }}
```

---

## ✅ Verification Checklist

- [ ] Render service deployed to Cloud Run
- [ ] Service URL: `https://aican-render-XXXXX.run.app/render`
- [ ] Health check passes: `curl $SERVICE_URL/health`
- [ ] Vercel env vars configured
- [ ] Smoke test passes (13-slide story)
- [ ] First video uploaded to YouTube
- [ ] Video has SRT captions
- [ ] Bandit state files created in `outcome_locks/`
- [ ] Daily reward script scheduled

---

## 🐛 Troubleshooting

### Render service timeout
```bash
# Increase timeout
gcloud run services update aican-render --timeout=900s --region=us-central1
```

### YouTube quota exceeded
- Daily quota: 10,000 units
- Upload costs: ~1,600 units/video
- Solution: Stagger uploads or request quota increase

### P0 gate failures
- Check extension output: `image.length === audio.length`
- Verify manifest in extension background.js logs

### Low CTR
- Wait for n ≥ 30 per arm before trusting rankings
- Experiment with more title/thumbnail variants
- Check YouTube metadata: titles, descriptions, tags

---

## 📈 Expected Results

**Week 1:**
- 10 videos published
- Bandit arms: 5 titles × 5 thumbnails = 25 combinations
- Initial CTR: baseline measurement

**Week 2:**
- Daily rewards accumulate
- Bandit converges on best titles/thumbnails
- CTR improvement visible: +3-8%

**Week 4:**
- High-confidence rankings (n ≥ 100)
- Prune low-performing arms
- RPM optimization kicks in

---

## 🎉 Success Criteria

1. ✅ Render service deployed with <60s cold-start
2. ✅ Smoke test passes with videoId returned
3. ✅ 10/10 videos published with SRT
4. ✅ Bandit state persisted in outcome_locks/
5. ✅ CTR +8% by D14
6. ✅ RPM +5% by D30

---

**Next:** Share render endpoint with team and run first batch! 🚀

