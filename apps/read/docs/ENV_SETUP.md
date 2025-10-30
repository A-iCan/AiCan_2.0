# Environment Variables Configuration

This document outlines the required environment variables for the AiCan_Read YouTube upload pipeline.

## Required Variables

### YouTube API Configuration

These variables enable OAuth2 authentication with YouTube for automated video uploads:

```bash
YT_CLIENT_ID=your_client_id_here
YT_CLIENT_SECRET=your_client_secret_here
YT_REFRESH_TOKEN=your_refresh_token_here
```

**How to obtain:**
1. Create a project in [Google Cloud Console](https://console.cloud.google.com/)
2. Enable YouTube Data API v3
3. Create OAuth 2.0 credentials (Web application)
4. Generate refresh token using OAuth playground or authorization flow

### Service Endpoints

```bash
EXTRACTOR_ENDPOINT=https://your-extractor-service.com/extract
RENDER_SERVICE_URL=https://your-render-service.run.app/render
```

- **EXTRACTOR_ENDPOINT**: Service that extracts OpenStoryManifest from Gemini share URLs
- **RENDER_SERVICE_URL**: Cloud Run service that handles ffmpeg video rendering (requires 2GB+ memory, 600s timeout)

### Optional Telemetry

```bash
TELEMETRY_ENDPOINT=https://your-telemetry-service.com/events
```

For bandit learning and monetization optimization.

## Vercel Deployment

Set these variables in your Vercel project:

```bash
# Using Vercel CLI
vercel env add YT_CLIENT_ID production
vercel env add YT_CLIENT_SECRET production
vercel env add YT_REFRESH_TOKEN production
vercel env add EXTRACTOR_ENDPOINT production
vercel env add RENDER_SERVICE_URL production

# Then redeploy
vercel deploy --prod
```

**Or via Vercel Dashboard:**
1. Project Settings → Environment Variables
2. Add each variable for "Production" environment
3. Redeploy after adding all variables

## Local Development

Copy `.env.example` to `.env.local`:

```bash
cp .env.example .env.local
```

Then edit `.env.local` with your values. **Never commit `.env.local` to git.**

## Validation

After setting env vars, verify the pipeline:

```bash
# Check /api/pipeline health endpoint
curl https://your-app.vercel.app/api/pipeline/health

# Expected response:
{
  "ok": true,
  "render_service": true,
  "youtube_auth": true,
  "extractor": true
}
```

## Security Notes

- **Never commit secrets to source control**
- Use environment variables for all sensitive data
- Rotate credentials regularly
- Use principle of least privilege for OAuth scopes
- Monitor API usage quotas

## Troubleshooting

### "YT_CLIENT_ID not set"
- Ensure variable is set in Vercel production environment
- Redeploy after adding variables

### "Render service timeout"
- Check RENDER_SERVICE_URL is correct
- Verify Cloud Run service has sufficient timeout (600s) and memory (2GB+)
- Check Cloud Run logs for errors

### "YouTube quota exceeded"
- Check [API quota dashboard](https://console.cloud.google.com/apis/api/youtube.googleapis.com/quotas)
- Consider rate limiting or quota increase request

## Reference

- [YouTube Data API v3 Docs](https://developers.google.com/youtube/v3)
- [Vercel Environment Variables](https://vercel.com/docs/concepts/projects/environment-variables)
- [Google Cloud Run Docs](https://cloud.google.com/run/docs)
