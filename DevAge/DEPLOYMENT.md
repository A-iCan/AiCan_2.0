# BXS Helper - Production Deployment Guide

## Version 2.0.0 - Production Ready

This guide covers deployment to Google Cloud Platform.

---

## Prerequisites

1. **Google Cloud Project** configured
2. **gcloud CLI** installed and authenticated
3. **Docker** installed (for local testing)
4. **pnpm** v10+ installed

---

## Architecture

```
Production Stack:
├── Backend API     → Cloud Run (Docker container)
├── Frontend SPA    → Cloud Storage + Cloud CDN
└── Engine (lib)    → Bundled with API
```

---

## Part 1: Deploy Backend API to Cloud Run

### Step 1: Build and Test Docker Image Locally

```bash
cd DevAge/packages/api

# Build image
docker build -t bxs-api:2.0.0 -f Dockerfile ../..

# Test locally
docker run -p 8080:8080 \
  -e NODE_ENV=production \
  -e GEMINI_API_KEY=your_key_here \
  bxs-api:2.0.0

# Verify
curl http://localhost:8080/healthz
```

### Step 2: Deploy to Cloud Run

```bash
# Set your project
gcloud config set project YOUR_PROJECT_ID

# Deploy from source (Cloud Run will build automatically)
gcloud run deploy bxs-api \
  --source . \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars NODE_ENV=production \
  --set-env-vars ALLOWED_ORIGIN=https://your-frontend-url.com \
  --set-env-vars GEMINI_API_KEY=your_gemini_key \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 10 \
  --timeout 60

# Or deploy pre-built image
docker tag bxs-api:2.0.0 gcr.io/YOUR_PROJECT_ID/bxs-api:2.0.0
docker push gcr.io/YOUR_PROJECT_ID/bxs-api:2.0.0

gcloud run deploy bxs-api \
  --image gcr.io/YOUR_PROJECT_ID/bxs-api:2.0.0 \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated
```

### Step 3: Verify Deployment

```bash
# Get URL
API_URL=$(gcloud run services describe bxs-api --region us-central1 --format='value(status.url)')
echo "API URL: $API_URL"

# Test
curl $API_URL/healthz
curl -X POST $API_URL/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"cards":["AH","KH","QH","JH","TH","9H","8H","7D","6D","5D","4D","3D","2D"]}'
```

---

## Part 2: Deploy Frontend to Cloud Storage + CDN

### Step 1: Build Production Bundle

```bash
cd DevAge/packages/frontend

# Update API endpoint in production
# Edit vite.config.ts or use env var
export VITE_API_URL=https://your-api-url.run.app

# Build
pnpm run build

# Verify build
ls -lh dist/
```

### Step 2: Create Cloud Storage Bucket

```bash
# Create bucket (must be globally unique)
gsutil mb -p YOUR_PROJECT_ID \
  -c STANDARD \
  -l us-central1 \
  gs://bxs-helper-app

# Set website configuration
gsutil web set -m index.html -e index.html gs://bxs-helper-app

# Make public
gsutil iam ch allUsers:objectViewer gs://bxs-helper-app
```

### Step 3: Upload Frontend

```bash
cd DevAge/packages/frontend

# Upload dist folder
gsutil -m rsync -r -d dist gs://bxs-helper-app

# Set cache headers
gsutil -m setmeta -h "Cache-Control:public, max-age=31536000" \
  "gs://bxs-helper-app/assets/**"

gsutil -m setmeta -h "Cache-Control:no-cache" \
  "gs://bxs-helper-app/index.html"
```

### Step 4: Setup Cloud CDN (Optional but Recommended)

```bash
# Create backend bucket
gcloud compute backend-buckets create bxs-frontend-backend \
  --gcs-bucket-name=bxs-helper-app \
  --enable-cdn

# Create URL map
gcloud compute url-maps create bxs-url-map \
  --default-backend-bucket=bxs-frontend-backend

# Create target HTTP proxy
gcloud compute target-http-proxies create bxs-http-proxy \
  --url-map=bxs-url-map

# Reserve IP
gcloud compute addresses create bxs-frontend-ip \
  --global

# Create forwarding rule
gcloud compute forwarding-rules create bxs-http-forwarding-rule \
  --address=bxs-frontend-ip \
  --global \
  --target-http-proxy=bxs-http-proxy \
  --ports=80

# Get IP
gcloud compute addresses describe bxs-frontend-ip --global --format='value(address)'
```

### Step 5: Configure Custom Domain (Optional)

```bash
# Point your domain to the IP address above
# Then map domain in Cloud Console or:

gcloud compute url-maps import bxs-url-map \
  --global \
  --source domain-config.yaml
```

---

## Part 3: Environment Variables

### Backend (.env for local, Cloud Run secrets for production)

```bash
NODE_ENV=production
PORT=8080
ALLOWED_ORIGIN=https://your-frontend-domain.com
GEMINI_API_KEY=your_google_gemini_api_key  # Optional - for AI explanations
LOG_LEVEL=info
```

### Frontend

Frontend config is embedded at build time via Vite:

```bash
# .env.production
VITE_API_URL=https://your-cloud-run-api-url.run.app
```

---

## Verification Checklist

After deployment, verify:

### Backend API
- [ ] Health endpoint responds: `curl $API_URL/healthz`
- [ ] Analyze endpoint works with sample hand
- [ ] CORS headers allow frontend origin
- [ ] Rate limiting is active (test 31 rapid requests)
- [ ] Logging appears in Cloud Logging

### Frontend
- [ ] Website loads at bucket URL or custom domain
- [ ] Can select 13 cards
- [ ] Analyze button calls backend
- [ ] Results display correctly
- [ ] AI explanation shows (if Gemini configured)
- [ ] Mobile responsive

### Integration
- [ ] Frontend can reach backend API
- [ ] No CORS errors in browser console
- [ ] Error handling works (test with invalid cards)

---

## Monitoring

### Cloud Run Logs
```bash
gcloud run services logs read bxs-api \
  --region us-central1 \
  --limit 50
```

### Metrics
Monitor in Cloud Console:
- Request count
- Latency (P50, P95, P99)
- Error rate
- Container CPU/Memory

---

## Costs Estimate (USD/month)

Assuming 10,000 requests/month:

| Service | Cost |
|---------|------|
| Cloud Run (API) | ~$5 (2M requests free, then $0.40/M) |
| Cloud Storage | ~$0.50 (50GB free, then $0.020/GB) |
| Cloud CDN | ~$2 (1TB free/month, then $0.08/GB) |
| **Total** | **~$7.50/month** |

*Add Gemini API costs if using AI explanations*

---

## Rollback Procedure

### Backend
```bash
# List revisions
gcloud run revisions list --service bxs-api --region us-central1

# Rollback to previous
gcloud run services update-traffic bxs-api \
  --region us-central1 \
  --to-revisions REVISION_NAME=100
```

### Frontend
```bash
# Frontend rollback is manual - keep previous dist/ folder
gsutil -m rsync -r -d dist-backup gs://bxs-helper-app
```

---

## Security Considerations

1. **Enable Cloud Armor** for DDoS protection
2. **Set up Secret Manager** for API keys (don't use env vars)
3. **Enable Cloud Audit Logs**
4. **Implement request signing** for frontend→backend
5. **Add HTTPS** (automatic with Cloud Run, manual for custom domains)
6. **Review IAM permissions** (principle of least privilege)

---

## Performance Optimization

1. **Enable HTTP/2** on Cloud Run
2. **Use Cloud CDN** for frontend (done above)
3. **Set proper cache headers** on static assets
4. **Consider Cloud Load Balancer** for advanced routing
5. **Enable compression** in Cloud Run (gzip)

---

## Troubleshooting

### "Service Unavailable" errors
- Check Cloud Run logs
- Verify container starts successfully
- Check memory limits (increase if needed)

### "CORS error" in frontend
- Verify ALLOWED_ORIGIN env var matches frontend domain
- Check Cloud Run service allows unauthenticated requests

### "Module not found" errors
- Rebuild Docker image from DevAge root
- Verify pnpm workspace dependencies resolve correctly

---

## Production Checklist

Before going live:

- [ ] All tests passing (80/80 engine tests)
- [ ] Docker image builds successfully
- [ ] API responds to health checks
- [ ] Frontend builds without errors
- [ ] Environment variables configured
- [ ] Monitoring/alerting setup
- [ ] Backup strategy defined
- [ ] Security review completed
- [ ] Load testing performed (100+ concurrent users)
- [ ] Documentation updated

---

**Version:** 2.0.0
**Last Updated:** 2025-11-13
**Maintained By:** BXS Team
