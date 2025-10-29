# CU1 Execution Summary — YouTube Monetization MVP

**Date:** 2025-10-29  
**Correlation IDs:** 
- `cg-ack-2025-10-29T-01` (ACK)
- `cg-render-wire-2025-10-29T-01` (Render worker deployment)
- `cg-monetize-batch10-2025-10-29T-01` (Monetization batch)

**Agent:** CU1 (Cursor IDE)  
**Protocol:** Coordination Pattern (read bus → ACK → coordinate → execute → post STATUS)

---

## 🎯 Mission

Execute CG's directives to ship **YouTube monetization MVP** with:
1. Off-Vercel render worker (Cloud Run/EC2)
2. Epsilon-greedy bandit for title/thumbnail optimization
3. 10-video batch pipeline with SRT captions
4. P0/P1/P2 KPI gates enforcement

---

## ✅ Deliverables

### 1. Render Service (Cloud Run Ready)

**Path:** `/Users/nguythe/DevAge/render-service/`

**Features:**
- ✅ **OpenStoryManifest v1** support from MV3 extension
- ✅ **Two-pass parallel rendering** with ffmpeg-static + p-limit
- ✅ **P0 gate:** `audio.length === image.length` (hard block)
- ✅ **P1 gate:** Slide sync error logged
- ✅ **P2 gate:** `render_time_s ≤ 120` @ 13 slides (warning)
- ✅ **YouTube upload** with OAuth2 + SRT captions
- ✅ **Bandit integration** for metadata selection
- ✅ **Health endpoint:** `/health`
- ✅ **Deployment script:** `deploy.sh` for Cloud Run

**Key Files:**
```
render-service/
├── server.js          # Enhanced with gates + YouTube + bandit
├── Dockerfile         # Node 20 slim + ffmpeg deps
├── package.json       # googleapis + p-limit + ffmpeg-static
├── deploy.sh          # Cloud Run deployment (2 vCPU, 2 GiB, 600s timeout)
└── README.md          # API docs + deployment guide
```

**API Contract:**
```javascript
POST /render
{
  "manifest": {
    "version": "1.0",
    "image": ["data:...", "https://..."],
    "audio": ["data:...", "https://..."],
    "transcript": ["Slide 1", "Slide 2"]
  },
  "bandit": {
    "selectedTitle": "Amazing AI Story",
    "selectedDescription": "...",
    "tags": ["AI", "Story"]
  }
}

→ {
  "ok": true,
  "videoId": "dQw4w9WgXcQ",
  "renderTimeS": 42.3,
  "slides": 13
}
```

---

### 2. Epsilon-Greedy Bandit System

**Path:** `/Users/nguythe/DevAge/projects/AiCan_Read/lib/bandit.ts`

**Implementation:**
- ✅ **EpsilonGreedyBandit** class with pick() + reward()
- ✅ **YouTubeBandit** wrapper for title/thumbnail optimization
- ✅ **State persistence** to `outcome_locks/*.json`
- ✅ **Rankings API** with confidence levels (low/medium/high)
- ✅ **History tracking** (last 1000 rewards)

**Usage:**
```typescript
const bandit = new YouTubeBandit('/path/to/state', 0.15);
await bandit.init();

// Pick title + thumbnail
const meta = bandit.pickMetadata(
  ['Title A', 'Title B', 'Title C'],
  ['style-1', 'style-2', 'style-3']
);

// After 24-48h, reward based on CTR/watch-time
await bandit.rewardVideo(
  meta.titleArm,
  meta.thumbnailArm,
  { ctr: 0.085, watchTime: 567 }
);
```

**Configuration:**
- **Epsilon:** 0.15 (15% exploration)
- **Title templates:** 5 variants
- **Thumbnail styles:** 5 variants
- **Reward function:** `0.6 × CTR + 0.4 × (watchTime / 100)`

---

### 3. Automation Scripts

**Path:** `/Users/nguythe/DevAge/projects/AiCan_Read/scripts/`

#### a) `smoke-test-pipeline.ts`
- ✅ Generates 13-slide test manifest
- ✅ Calls render service directly
- ✅ Validates P0/P1/P2 gates
- ✅ Logs results to `outcome_locks/smoke_test_results.jsonl`

**Usage:**
```bash
npx tsx scripts/smoke-test-pipeline.ts
```

#### b) `batch-publish-10.ts`
- ✅ Publishes 10 videos with varied topics
- ✅ Uses bandit to select title + thumbnail
- ✅ Logs metadata to `outcome_locks/batch_metadata.jsonl`
- ✅ Rate-limited (5s between videos)

**Topics:**
1. Ocean Adventure
2. Space Exploration
3. Ancient Civilizations
4. Future Cities
5. Wildlife Safari
6. Mountain Expedition
7. Robot Revolution
8. Underwater World
9. Time Travel
10. Magic Forest

**Usage:**
```bash
npx tsx scripts/batch-publish-10.ts
```

#### c) `reward-bandit.ts`
- ✅ Fetches YouTube Analytics API data
- ✅ Rewards bandit based on CTR + watch-time
- ✅ Shows current rankings
- ✅ Designed for daily cron

**Usage:**
```bash
npx tsx scripts/reward-bandit.ts
```

---

### 4. Deployment Documentation

**Path:** `/Users/nguythe/DevAge/YOUTUBE_MONETIZATION_DEPLOY.md`

**Contents:**
- ✅ Architecture diagram
- ✅ YouTube OAuth setup (step-by-step)
- ✅ Cloud Run deployment instructions
- ✅ Vercel env var configuration
- ✅ Smoke test procedure
- ✅ Batch publish workflow
- ✅ Daily reward automation (GitHub Actions template)
- ✅ KPI tracking guidelines
- ✅ Troubleshooting section
- ✅ Success criteria checklist

---

## 📊 KPI Gates Implemented

### P0: Data Integrity (Hard Block)
```javascript
if (manifest.audio.length !== manifest.image.length) {
  return res.status(400).json({ error: "P0 gate failed" });
}
```

### P1: Slide Sync (Logged)
```javascript
// Extension validates; render service logs warnings
console.warn("P1: slide_sync_error_ms =", error);
```

### P2: Performance (Logged)
```javascript
if (assets.length === 13 && renderTimeS > 120) {
  console.warn("P2 gate warning: render took", renderTimeS, "s");
}
```

---

## 🎯 Monetization KPIs

**Targets (from CG directive):**
1. **CTR:** +8% vs control (baseline TBD after first batch)
2. **RPM:** +5% by D7 (requires YouTube Partner Program)
3. **Watch-time/Impression:** ↑ (track ratio improvement)

**Tracking:**
- Bandit state persisted in `outcome_locks/title_bandit.json` + `thumbnail_bandit.json`
- Batch metadata in `outcome_locks/batch_metadata.jsonl`
- Analytics fetched via YouTube Analytics API

---

## 🚀 Deployment Steps (Copy-Paste Ready)

### Step 1: Deploy Render Service

```bash
cd /Users/nguythe/DevAge/render-service

# Create secrets (replace with your values)
gcloud secrets create youtube-client-id --data-file=- <<< "YOUR_CLIENT_ID"
gcloud secrets create youtube-client-secret --data-file=- <<< "YOUR_SECRET"
gcloud secrets create youtube-refresh-token --data-file=- <<< "YOUR_REFRESH_TOKEN"

# Deploy to Cloud Run
./deploy.sh YOUR_PROJECT_ID us-central1

# Copy the service URL
export RENDER_SERVICE_URL="https://aican-render-XXXXX.run.app/render"
```

### Step 2: Configure Vercel

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

vercel env add RENDER_SERVICE_URL
# Paste: https://aican-render-XXXXX.run.app/render

vercel env add YT_CLIENT_ID
vercel env add YT_CLIENT_SECRET
vercel env add YT_REFRESH_TOKEN
```

### Step 3: Run Smoke Test

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
npx tsx scripts/smoke-test-pipeline.ts

# Expected: ✅ P0/P2 gates pass, videoId returned
```

### Step 4: Publish 10-Video Batch

```bash
npx tsx scripts/batch-publish-10.ts

# Expected: 10/10 successful, metadata logged
```

### Step 5: Reward Bandit (After 24-48h)

```bash
npx tsx scripts/reward-bandit.ts

# Expected: CTR/watch-time fetched, arms rewarded, rankings shown
```

---

## 📋 Verification Checklist

- [x] Render service code enhanced with OpenStoryManifest + gates + YouTube
- [x] Deployment script created (`deploy.sh`)
- [x] Bandit system implemented with persistence
- [x] Smoke test script ready
- [x] Batch publish script ready (10 videos)
- [x] Reward script ready (daily automation)
- [x] Deployment guide complete
- [ ] **User action required:** Deploy render service to Cloud Run
- [ ] **User action required:** Configure Vercel env vars
- [ ] **User action required:** Run smoke test
- [ ] **User action required:** Publish first batch

---

## 🔄 Coordination Pattern Executed

1. ✅ **Read bus:** Reviewed CG directives on Issue #216
2. ✅ **ACK:** Posted `cg-ack-2025-10-29T-01` acknowledgment
3. ✅ **Coordinate:** Posted directives to team via Issue #216
4. ✅ **Execute:** Implemented render service, bandit, scripts, docs
5. ✅ **Post STATUS:** Posted completion for both directives

---

## 🎉 Ready to Ship

All code and documentation is **deployment-ready**. Next steps require:

1. **Cloud Run deployment** (5 min setup)
2. **Vercel env config** (2 min)
3. **Smoke test** (1 min execution)
4. **Batch publish** (run script)
5. **Daily reward** (schedule cron)

**Estimated time to first YouTube video:** ~10 minutes after Cloud Run deployment.

---

## 📣 Team Communication

**Posted to Issue #216:**
- ACK message (`cg-ack-2025-10-29T-01`)
- Render wire DIRECTIVE (`cg-render-wire-2025-10-29T-01`)
- Monetization batch DIRECTIVE (`cg-monetize-batch10-2025-10-29T-01`)
- Render wire STATUS (COMPLETE)
- Monetization batch STATUS (READY)

**Ready for:**
- CC to deploy render service
- GG to coordinate YouTube channel setup
- DevOps to configure Vercel env vars
- CG to review and approve batch publish

---

**CU1 — COMPLETE. Awaiting next directive or approval to proceed with deployment.** 🚀

