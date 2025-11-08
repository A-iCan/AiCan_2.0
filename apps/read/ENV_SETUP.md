# AiCan YouTube MVP - Environment Setup

## Overview
Complete environment configuration for the YouTube monetization pipeline:
- Extension capture → Vercel orchestrator → Render worker → YouTube upload
- Epsilon-greedy bandit for title/thumbnail optimization

---

## 1. Render Service (Cloud Run)

### Deploy to Google Cloud Run

```bash
cd /Users/nguythe/DevAge/render-service

# Install dependencies locally first (test)
npm install

# Deploy to Cloud Run
./deploy.sh YOUR_PROJECT_ID us-central1
```

This will output a service URL like: `https://aican-render-XXXX-uc.a.run.app`

### Set YouTube Secrets in Google Cloud

```bash
# Store YouTube OAuth credentials as secrets
echo -n "YOUR_CLIENT_ID" | gcloud secrets create youtube-client-id --data-file=-
echo -n "YOUR_CLIENT_SECRET" | gcloud secrets create youtube-client-secret --data-file=-
echo -n "YOUR_REFRESH_TOKEN" | gcloud secrets create youtube-refresh-token --data-file=-
```

**Getting YouTube OAuth Tokens:**

1. Create OAuth 2.0 credentials at https://console.cloud.google.com/apis/credentials
2. Enable YouTube Data API v3
3. Use OAuth Playground (https://developers.google.com/oauthplayground) to get refresh token:
   - Select "YouTube Data API v3" scopes
   - Exchange authorization code for tokens
   - Copy the refresh token

---

## 2. Vercel Project (AiCan Read)

Navigate to your Vercel project settings → Environment Variables:

```bash
# Render Service
RENDER_SERVICE_URL=https://aican-render-XXXX-uc.a.run.app/render

# Optional: Extractor endpoint (if separate from render service)
EXTRACTOR_ENDPOINT=https://your-extractor.vercel.app/api/extract

# YouTube credentials (if you want Vercel to upload directly)
# Otherwise, let the render service handle it
YOUTUBE_CLIENT_ID=xxx
YOUTUBE_CLIENT_SECRET=xxx
YOUTUBE_REFRESH_TOKEN=xxx
```

**Redeploy after setting env vars:**

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
vercel --prod
```

---

## 3. Bandit State Storage

Create outcome_locks directory for bandit persistence:

```bash
mkdir -p /Users/nguythe/DevAge/outcome_locks
touch /Users/nguythe/DevAge/outcome_locks/title_bandit.json
touch /Users/nguythe/DevAge/outcome_locks/thumbnail_bandit.json
```

Or use Vercel KV / Supabase for production:

```typescript
// Example with Vercel KV
import { kv } from '@vercel/kv';

const state = await kv.get('title_bandit_state');
const bandit = new EpsilonGreedyBandit(0.1, state);
// ... use bandit
await kv.set('title_bandit_state', bandit.getState());
```

---

## 4. Chrome Extension Setup

The extension (v2.5-pro) auto-generates OpenStoryManifest v1 and uploads to your backend.

**Configure extension:**

```javascript
// In extension background.js or config
const UPLOAD_ENDPOINT = "https://aican-read.vercel.app/api/pipeline";
```

**Install extension:**

1. Open `chrome://extensions`
2. Enable Developer Mode
3. Load unpacked: `/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2.5-pro`

---

## 5. P0/P1/P2 Gate Configuration

These are enforced in the render service:

- **P0**: `audio.length === image.length` (hard failure)
- **P1**: `slide_sync_error_ms ≤ threshold` (warning)
- **P2**: `render_time_s ≤ 120` for 13 slides (performance target)

Gates can be tuned in `render-service/server.js`.

---

## 6. Smoke Test

Run the smoke test to validate end-to-end:

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
npm run smoke:pipeline
```

This will:
1. Generate a 13-slide test manifest
2. Send to render service
3. Validate P0/P1/P2 gates pass
4. Upload to YouTube (if configured)
5. Return videoId

---

## 7. Daily Reward Job (Bandit Training)

Create a cron job or GitHub Action to pull YouTube Analytics and reward the bandit:

```typescript
// scripts/daily-reward.ts
import { google } from 'googleapis';
import { YouTubeBandit } from './lib/bandit';

const bandit = new YouTubeBandit('/path/to/outcome_locks', 0.1);
await bandit.init();

// Fetch analytics for videos published in last 24h
const analytics = await fetchYouTubeAnalytics();

for (const video of analytics) {
  await bandit.rewardVideo(
    video.titleArm,
    video.thumbnailArm,
    {
      ctr: video.ctr,
      watchTime: video.avgViewDuration,
      rpm: video.estimatedRevenue / video.views
    }
  );
}

console.log('Rankings:', bandit.getRankings());
```

**Schedule as GitHub Action:**

```yaml
# .github/workflows/daily-bandit-reward.yml
name: Daily Bandit Reward
on:
  schedule:
    - cron: '0 2 * * *' # 2 AM UTC daily

jobs:
  reward:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
      - run: npm ci
      - run: npm run bandit:reward
        env:
          YT_CLIENT_ID: ${{ secrets.YT_CLIENT_ID }}
          YT_CLIENT_SECRET: ${{ secrets.YT_CLIENT_SECRET }}
          YT_REFRESH_TOKEN: ${{ secrets.YT_REFRESH_TOKEN }}
```

---

## 8. Verification Checklist

- [ ] Render service deployed and health check returns 200
- [ ] Vercel env vars configured
- [ ] Extension captures 13-slide story successfully
- [ ] P0/P1/P2 gates pass in smoke test
- [ ] Video uploads to YouTube with correct title/captions
- [ ] Bandit state persists after each pick/reward cycle

---

## Next: Run Smoke Test

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
node scripts/smoke-test-pipeline.js
```

Expected output:
```
✅ P0 gate: audio.length === image.length (13 === 13)
✅ P1 gate: sync error within threshold
✅ P2 gate: render completed in 87s (target ≤120s)
✅ YouTube upload: videoId=ABC123XYZ
```

