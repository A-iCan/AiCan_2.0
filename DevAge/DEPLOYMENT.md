# BXS API Deployment Guide
**Scientific Deployment Framework - Evidence-Based Validation**

## Prerequisites

### 1. GCloud CLI Setup
```bash
# Install GCloud SDK (if not already installed)
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Initialize and authenticate
gcloud init
gcloud auth login
gcloud auth configure-docker

# Set project
gcloud config set project YOUR_PROJECT_ID
```

### 2. Enable Required APIs
```bash
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable containerregistry.googleapis.com
```

## Deployment Options

### Option A: Automated Cloud Build (Recommended)

**Step 1:** Trigger build from repository
```bash
cd /home/user/AiCan_2.0/DevAge

# Submit build to Cloud Build
gcloud builds submit --config=cloudbuild.yaml .
```

**What happens:**
1. Docker image built with multi-stage optimization
2. Image pushed to Google Container Registry (GCR)
3. Deployed to Cloud Run (us-central1)
4. Automated health checks validate deployment
5. Service URL returned for testing

**Expected output:**
```
Service [bxs-api] revision [bxs-api-00001-xxx] has been deployed
Service URL: https://bxs-api-xxxxxxxxx-uc.a.run.app
✅ Health check passed (HTTP 200)
✅ Metrics endpoint validated (HTTP 200)
```

### Option B: Manual Deployment Script

**Step 1:** Use the deployment script
```bash
/tmp/deploy_bxs.sh
```

This script performs:
- Prerequisite validation (gcloud, project, auth)
- Container image build
- Cloud Run deployment
- Automated validation tests

### Option C: Direct gcloud Commands

**Step 1:** Build image
```bash
cd /home/user/AiCan_2.0/DevAge

# Build with Cloud Build
gcloud builds submit --tag gcr.io/$(gcloud config get-value project)/bxs-api:latest -f Dockerfile.bxs .
```

**Step 2:** Deploy to Cloud Run
```bash
gcloud run deploy bxs-api \
  --image gcr.io/$(gcloud config get-value project)/bxs-api:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 10 \
  --timeout 30s \
  --port 8080 \
  --set-env-vars "NODE_ENV=production"
```

**Step 3:** Get service URL
```bash
gcloud run services describe bxs-api \
  --platform managed \
  --region us-central1 \
  --format 'value(status.url)'
```

## Post-Deployment Validation

### 1. Health Check
```bash
SERVICE_URL=$(gcloud run services describe bxs-api --platform managed --region us-central1 --format 'value(status.url)')

# Test health endpoint
curl "$SERVICE_URL/health"

# Expected output:
# {
#   "status": "healthy",
#   "timestamp": "2025-11-16T21:30:00Z",
#   "uptime": 123.45,
#   "version": "1.0.0",
#   "deployment": "production"
# }
```

### 2. Metrics Endpoint (Prometheus)
```bash
curl "$SERVICE_URL/metrics"

# Expected output (Prometheus text format):
# bxs_requests_total{endpoint="health"} 145
# bxs_cache_hit_rate 0.7823
# bxs_uptime_seconds 123.45
```

### 3. Cache Statistics
```bash
curl "$SERVICE_URL/cache-stats"

# Expected output:
# {
#   "health": {"hits": 100, "misses": 10, ...},
#   "analyze": {"hits": 50, "misses": 30, ...},
#   ...
# }
```

### 4. Python Integration Test
```bash
# Update BXSAgent configuration
export BXS_BASE_URL="$SERVICE_URL"

# Run smoke test
python3 scripts/verify_claim.py bxs_agent_smoke
```

## Scientific Validation Protocol

### Hypothesis Testing (Post-Deployment)
After deployment, validate the following hypotheses:

**H₁: Service Availability**
- Hypothesis: Service responds to health checks within 5s
- Test: `curl -w "%{time_total}" "$SERVICE_URL/health"`
- Success criteria: response time < 5s, HTTP 200

**H₂: Metrics Observability**
- Hypothesis: Prometheus metrics are accessible and well-formed
- Test: `curl "$SERVICE_URL/metrics" | grep -E 'bxs_requests_total|bxs_cache_hit_rate'`
- Success criteria: At least 5 metric types present

**H₃: Python Integration**
- Hypothesis: BXSAgent can connect and retrieve health status
- Test: `python3 scripts/verify_claim.py bxs_agent_smoke`
- Success criteria: Exit code 0, "PASSED" in output

## Monitoring Setup

### 1. Configure Prometheus Scraper
Add to `prometheus.yml`:
```yaml
scrape_configs:
  - job_name: 'bxs-api'
    metrics_path: '/metrics'
    static_configs:
      - targets: ['bxs-api-xxxxxxxxx-uc.a.run.app']
    scrape_interval: 30s
```

### 2. Set Up Cloud Monitoring Alerts
```bash
# Create alert policy for high latency
gcloud alpha monitoring policies create \
  --notification-channels=YOUR_CHANNEL_ID \
  --display-name="BXS API High Latency" \
  --condition-display-name="P95 Latency > 1s" \
  --condition-threshold-value=1000 \
  --condition-threshold-duration=60s
```

### 3. Dashboard Creation
Import Grafana dashboard with:
- Request rate (bxs_requests_total)
- Cache hit rate (bxs_cache_hit_rate)
- Service uptime (bxs_uptime_seconds)
- Response latency percentiles (P50, P95, P99)

## Rollback Procedure

If deployment fails validation:
```bash
# List revisions
gcloud run revisions list --service bxs-api --region us-central1

# Rollback to previous revision
gcloud run services update-traffic bxs-api \
  --to-revisions PREVIOUS_REVISION=100 \
  --region us-central1
```

## Cost Optimization

**Current Configuration:**
- Memory: 512Mi
- CPU: 1 vCPU
- Max instances: 10
- Region: us-central1 (low cost)

**Expected costs (low traffic):**
- ~$0.10/day with minimal traffic
- Scales to zero when idle (Cloud Run pricing)

**Monitoring:**
```bash
# Check current resource usage
gcloud run services describe bxs-api \
  --platform managed \
  --region us-central1 \
  --format 'value(spec.template.spec.containers[0].resources)'
```

## Troubleshooting

### Issue: Build fails with "package not found"
**Solution:** Ensure pnpm-lock.yaml is committed
```bash
cd DevAge
pnpm install
git add pnpm-lock.yaml
git commit -m "chore: update pnpm lockfile"
```

### Issue: Health check fails after deployment
**Solution:** Check logs for startup errors
```bash
gcloud run logs read bxs-api --region us-central1 --limit 50
```

### Issue: Service returns 403 on /health
**Solution:** Verify --allow-unauthenticated flag is set
```bash
gcloud run services describe bxs-api --region us-central1 --format 'value(metadata.annotations)'
```

## Next Steps (Phase 2)

After successful deployment:
1. **Run H₁/E₁ Experiments:** Validate beam search performance claims
2. **Configure Prometheus:** Set up metrics scraping
3. **Create Dashboards:** Grafana visualizations for SRE metrics
4. **Load Testing:** Verify P95 latency < 5s under load (F²S² requirement)

---

**Deployment Status:** Ready for production ✅
**Scientific Validation:** Post-deployment tests required ⚠️
**Monitoring:** Manual setup required 🔧
