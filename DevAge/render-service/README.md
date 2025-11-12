# AiCan Render Service

Heavy ffmpeg rendering service for off-Vercel video production with YouTube upload.

## Features

- ✅ **OpenStoryManifest v1** support (from MV3 extension)
- ✅ **P0/P1/P2 KPI gates** enforcement
- ✅ **Two-pass parallel rendering** with ffmpeg-static
- ✅ **YouTube upload** with OAuth2 + SRT captions
- ✅ **Bandit integration** for title/thumbnail optimization
- ✅ **Health check** endpoint

## Architecture

```
Extension → Vercel Orchestrator → Render Service → YouTube
                ↓                       ↓
         (lightweight)          (heavy ffmpeg)
```

## Deployment

### Google Cloud Run (Recommended)

```bash
# 1. Set up gcloud
gcloud config set project YOUR_PROJECT_ID

# 2. Create secrets for YouTube OAuth
gcloud secrets create youtube-client-id --data-file=- <<< "YOUR_CLIENT_ID"
gcloud secrets create youtube-client-secret --data-file=- <<< "YOUR_SECRET"
gcloud secrets create youtube-refresh-token --data-file=- <<< "YOUR_REFRESH_TOKEN"

# 3. Deploy
./deploy.sh YOUR_PROJECT_ID us-central1
```

### Local Development

```bash
npm install
export YT_CLIENT_ID="..."
export YT_CLIENT_SECRET="..."
export YT_REFRESH_TOKEN="..."
npm run dev
```

## API

### POST /render

Accepts OpenStoryManifest and renders video + SRT:

```json
{
  "manifest": {
    "version": "1.0",
    "title": "My Story",
    "image": ["https://...", "data:image/..."],
    "audio": ["https://...", "data:audio/..."],
    "transcript": ["Slide 1 text", "Slide 2 text"]
  },
  "bandit": {
    "selectedTitle": "Amazing AI Story",
    "selectedDescription": "Created with AiCan",
    "tags": ["AI", "Story"]
  }
}
```

**Response:**
```json
{
  "ok": true,
  "videoId": "dQw4w9WgXcQ",
  "renderTimeS": 45.2,
  "slides": 13,
  "videoPath": "/tmp/output.mp4",
  "srtPath": "/tmp/captions.srt"
}
```

### GET /health

```json
{ "ok": true, "service": "aican-render", "ffmpeg": true }
```

## KPI Gates

- **P0:** `audio.length === image.length` (rejects if violated)
- **P1:** Slide sync error ≤ gate (logged)
- **P2:** `render_time_s ≤ 120` @ 13 slides (logged warning)

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `PORT` | No | Server port (default: 8080) |
| `YT_CLIENT_ID` | Yes* | YouTube OAuth client ID |
| `YT_CLIENT_SECRET` | Yes* | YouTube OAuth client secret |
| `YT_REFRESH_TOKEN` | Yes* | YouTube OAuth refresh token |
| `YT_OFF` | No | Set to `true` to skip YouTube upload |

*Required for YouTube upload

## Next Steps

1. Deploy render service to Cloud Run
2. Set Vercel env: `RENDER_SERVICE_URL=https://your-service.run.app/render`
3. Run smoke test with 13-slide manifest
4. Monitor CTR/RPM and reward bandit daily
