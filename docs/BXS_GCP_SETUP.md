# BXS GCP Deployment Setup Guide

**Created:** 2025-11-17
**Status:** Ready for deployment
**Purpose:** Guarded, zero-regression deployment of BXS to Google Cloud Run

---

## 🎯 What Was Created

This setup implements the **AiCan adversarial deployment protocol** for BXS (Binh Xap Sam) API:

### Files Created:

1. **`scripts/deploy_bxs_gcp.sh`** (9.5KB)
   - Guarded deployment script with pre/post-flight guardrails
   - Tests → Build → Deploy → Verify workflow
   - Zero-regression enforcement

2. **`cloudbuild.bxs.yaml`**
   - Google Cloud Build pipeline configuration
   - 8-stage CI/CD: Validation → Dependencies → Build → Test → Type Check → Docker → Deploy → Smoke Tests
   - Production-ready with proper error handling

3. **`DevAge/packages/api/Dockerfile`**
   - Multi-stage production Dockerfile
   - Optimized for Cloud Run (minimal image, non-root user)
   - Health check included

---

## 📋 Prerequisites

Before running the deployment, you must have:

### 1. GCP Project Setup

```bash
# Check if gcloud CLI is installed
gcloud --version

# If not installed, install from:
# https://cloud.google.com/sdk/docs/install

# Authenticate
gcloud auth login

# Set your GCP project ID
gcloud config set project YOUR_GCP_PROJECT_ID

# Set default region
gcloud config set compute/region us-central1
```

### 2. Enable Required GCP APIs

```bash
# Enable Cloud Build API
gcloud services enable cloudbuild.googleapis.com

# Enable Cloud Run API
gcloud services enable run.googleapis.com

# Enable Container Registry API
gcloud services enable containerregistry.googleapis.com

# Enable Secret Manager API (for GEMINI_API_KEY)
gcloud services enable secretmanager.googleapis.com
```

### 3. Create GCP Secrets

BXS requires the Gemini API key for LLM-backed `/explain` endpoint:

```bash
# Create secret for Gemini API key
echo -n "YOUR_ACTUAL_GEMINI_API_KEY" | gcloud secrets create gemini-api-key \
  --data-file=- \
  --replication-policy=automatic

# Grant Cloud Run service account access to the secret
PROJECT_NUMBER=$(gcloud projects describe $(gcloud config get-value project) --format="value(projectNumber)")

gcloud secrets add-iam-policy-binding gemini-api-key \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### 4. Configure Environment Variables

Edit `scripts/deploy_bxs_gcp.sh` and set:

```bash
# Line 13-15:
GCP_PROJECT="YOUR_GCP_PROJECT_ID"          # e.g. aican-dev-123456
GCP_REGION="us-central1"                   # e.g. us-central1
BXS_SERVICE_NAME="bxs-api"                 # Cloud Run service name
```

**OR** export environment variables before running:

```bash
export GCP_PROJECT_ID="your-gcp-project-id"
export GCP_REGION="us-central1"
export BXS_SERVICE_NAME="bxs-api"
```

### 5. Local Dependencies

BXS requires Node.js 18+ and npm:

```bash
# Check Node.js version (must be 18+)
node --version

# Check npm version
npm --version

# Install dependencies locally (for pre-deploy guardrails)
cd /home/user/AiCan_2.0/DevAge/packages/engine
npm install

cd ../api
npm install
```

---

## 🚀 Deployment Commands

### Quick Start (TL;DR)

From repo root:

```bash
# 1. Set GCP project (one-time setup)
gcloud auth login
gcloud config set project YOUR_GCP_PROJECT_ID

# 2. Enable required APIs (one-time setup)
gcloud services enable cloudbuild.googleapis.com run.googleapis.com

# 3. Create Gemini API secret (one-time setup)
echo -n "YOUR_GEMINI_API_KEY" | gcloud secrets create gemini-api-key --data-file=-

# 4. Grant secret access (one-time setup)
PROJECT_NUMBER=$(gcloud projects describe $(gcloud config get-value project) --format="value(projectNumber)")
gcloud secrets add-iam-policy-binding gemini-api-key \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

# 5. Configure environment variables
export GCP_PROJECT_ID="your-gcp-project-id"
export GCP_REGION="us-central1"

# 6. Run guarded deploy
./scripts/deploy_bxs_gcp.sh
```

### Step-by-Step Deployment

#### Step 1: Verify Prerequisites

```bash
# Check GCP project
gcloud config get-value project

# Check Cloud Run services
gcloud run services list --platform=managed --region=us-central1

# Verify secrets exist
gcloud secrets list | grep gemini-api-key
```

#### Step 2: Local Pre-Flight Checks

```bash
# Test BXS Engine
cd /home/user/AiCan_2.0/DevAge/packages/engine
npm install
npm test
npm run build

# Test BXS API
cd ../api
npm install
npm test
npm run build
```

#### Step 3: Run Guarded Deployment

```bash
# From repo root
cd /home/user/AiCan_2.0

# Run deployment script
./scripts/deploy_bxs_gcp.sh
```

**What the script does:**

1. **Pre-deploy guardrails:**
   - ✅ Validates configuration (GCP_PROJECT_ID set)
   - ✅ Checks cloudbuild.bxs.yaml exists
   - ✅ Builds BXS Engine (`npm run build`)
   - ✅ Builds BXS API (`npm run build`)
   - ✅ Runs BXS Engine tests (`npm test`)
   - ✅ Runs BXS API tests (`npm test`)
   - ✅ TypeScript type checking (`npm run build:check`)
   - ⚠️  Optional: Python BXSAgent smoke test

2. **Deploy to Cloud Run:**
   - Submits build to Google Cloud Build
   - Builds Docker image from Dockerfile
   - Pushes to Google Container Registry (GCR)
   - Deploys to Cloud Run as `bxs-api` service

3. **Post-deploy smoke tests:**
   - Discovers Cloud Run service URL
   - Waits 10 seconds for service to stabilize
   - Calls `/health` endpoint
   - Verifies 200 OK response
   - Displays health response body

4. **Failure handling:**
   - ❌ If any guardrail fails → **abort deployment**
   - ❌ If Cloud Build fails → **abort deployment**
   - ❌ If health check fails → **report as FAILED deployment**

---

## 🔍 Verification & Testing

After deployment succeeds, verify BXS is working:

### 1. Health Check

```bash
# Get Cloud Run URL
SERVICE_URL=$(gcloud run services describe bxs-api \
  --region=us-central1 \
  --format='value(status.url)')

# Test health endpoint
curl $SERVICE_URL/health

# Expected response (200 OK):
# {
#   "status": "healthy",
#   "timestamp": "2025-11-17T...",
#   "uptime": 123.45,
#   "version": "1.0.0",
#   "services": { "api": true }
# }
```

### 2. BXS Analyze Endpoint

```bash
# Test analyze endpoint (find optimal arrangements)
curl -X POST $SERVICE_URL/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "cards": ["AH", "KH", "QH", "JH", "TH", "9H", "8H", "7H", "6H", "5H", "4H", "3H", "2H"]
  }'

# Expected response (200 OK):
# {
#   "arrangements": [...],
#   "count": 42,
#   "beam_used": { "backTopK": 80, "middleTopK": 80 },
#   "duration_ms": 718.5
# }
```

### 3. Monitor Logs

```bash
# Tail Cloud Run logs (real-time)
gcloud logging tail \
  "resource.type=cloud_run_revision AND resource.labels.service_name=bxs-api" \
  --format=json

# Read recent logs (last 50 entries)
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=bxs-api" \
  --limit 50 \
  --format json
```

### 4. Check Service Status

```bash
# Get detailed service information
gcloud run services describe bxs-api --region=us-central1

# Check active revisions
gcloud run revisions list --service=bxs-api --region=us-central1

# Check metrics (requests, latency, errors)
gcloud monitoring dashboards list | grep bxs-api
```

---

## 🛡️ Guardrails & Safety

### Pre-Deployment Guardrails

The deployment script enforces **zero-regression** via:

1. **Build verification:**
   - BXS Engine must build successfully
   - BXS API must build successfully
   - TypeScript compilation must succeed

2. **Test verification:**
   - BXS Engine tests must pass
   - BXS API tests must pass
   - Type checking must pass (warnings allowed)

3. **Configuration validation:**
   - `GCP_PROJECT_ID` must be set
   - `cloudbuild.bxs.yaml` must exist
   - BXS directories must exist

### Post-Deployment Verification

1. **Health endpoint check:**
   - Must return HTTP 200
   - Response body must be valid JSON
   - Must contain `{"status": "healthy"}`

2. **Cold start handling:**
   - 10-second wait before health check
   - Allows service to fully initialize

3. **Failure reporting:**
   - Clear error messages with next steps
   - Log inspection commands provided
   - Service status commands provided

### What Gets Blocked

Deployment will **ABORT** if:

- ❌ Any npm build fails
- ❌ Any npm test fails
- ❌ Cloud Build submission fails
- ❌ Cloud Run deployment fails
- ❌ Health endpoint returns non-200

### What's Non-Blocking (Warnings Only)

- ⚠️  Type check warnings
- ⚠️  Python BXSAgent smoke test (if API not running locally)
- ⚠️  Alternative health endpoint `/api/health` (if not implemented)

---

## 📊 Expected Deployment Output

```
================================================
[AiCan][Guardrail] BXS Pre-Deploy Guardrails
================================================

[AiCan][Guardrail] Configuration:
  - GCP Project: aican-dev-123456
  - GCP Region: us-central1
  - Service Name: bxs-api
  - Cloud Build Config: /home/user/AiCan_2.0/cloudbuild.bxs.yaml

[AiCan][Guardrail] Directory structure verified.

[AiCan][Guardrail] Building BXS Engine...
[AiCan][Guardrail] BXS Engine build PASSED.

[AiCan][Guardrail] Building BXS API...
[AiCan][Guardrail] BXS API build PASSED.

[AiCan][Guardrail] Running BXS Engine tests...
[AiCan][Guardrail] BXS Engine tests PASSED.

[AiCan][Guardrail] Running BXS API tests...
[AiCan][Guardrail] BXS API tests PASSED.

[AiCan][Guardrail] TypeScript type checking...
[AiCan][Guardrail] Type checking PASSED.

[AiCan][Guardrail] ✅ All pre-deploy guardrails PASSED.

================================================
[AiCan][Deploy] Deploying to GCP Cloud Run
================================================

[AiCan][Deploy] Setting GCP project: aican-dev-123456

[AiCan][Deploy] Submitting build with /home/user/AiCan_2.0/cloudbuild.bxs.yaml...
[Cloud Build output...]
[AiCan][Deploy] Cloud Build COMPLETED.

================================================
[AiCan][Deploy] Discovering Cloud Run URL
================================================

[AiCan][Deploy] Looking up Cloud Run URL for service: bxs-api in us-central1...
[AiCan][Deploy] ✅ Cloud Run URL: https://bxs-api-XXXXXXXX-uc.a.run.app

================================================
[AiCan][Guardrail] Post-Deploy Smoke Tests
================================================

[AiCan][Guardrail] Waiting 10 seconds for service to stabilize...

[AiCan][Guardrail] Checking primary health endpoint: https://bxs-api-XXXXXXXX-uc.a.run.app/health
[AiCan][Guardrail] Primary health status: 200
[AiCan][Guardrail] Primary health body:
{"status":"healthy","timestamp":"2025-11-17T01:34:00.000Z","uptime":12.34,"version":"1.0.0","services":{"api":true}}

[AiCan][Guardrail] ✅ Primary health PASSED (200).

[AiCan][Guardrail] Checking BXS-specific health (if implemented): https://bxs-api-XXXXXXXX-uc.a.run.app/api/health
[AiCan][Guardrail] BXS health status: 404
[AiCan][Guardrail] BXS health body:
{"error":"Not Found"}

[AiCan][Guardrail] ⚠️  BXS-specific health NOT OK (status 404).
  - If you haven't implemented this endpoint yet, this is expected.
  - This is non-blocking; primary health check passed.

================================================
[AiCan][Deploy] ✅ BXS DEPLOYMENT SUCCESSFUL
================================================

Summary:
  - Service: bxs-api
  - Region: us-central1
  - URL: https://bxs-api-XXXXXXXX-uc.a.run.app
  - Primary health: ✅ 200

Next steps:
  1. Test BXS API functionality:
     curl -X POST https://bxs-api-XXXXXXXX-uc.a.run.app/analyze -H 'Content-Type: application/json' -d '{"cards":["AH","KH","QH","JH","TH","9H","8H","7H","6H","5H","4H","3H","2H"]}'

  2. Update BXS_DEPLOYMENT.md with actual Cloud Run URL

  3. Monitor logs for errors:
     gcloud logging tail "resource.type=cloud_run_revision AND resource.labels.service_name=bxs-api"

  4. Set up monitoring alerts (P0: health check failures)

BXS deploy to GCP PASSED all REQUIRED guardrails.
Live service URL: https://bxs-api-XXXXXXXX-uc.a.run.app
```

---

## 🐛 Troubleshooting

### Error: "GCP_PROJECT_ID not set"

**Solution:**

```bash
# Option 1: Export environment variable
export GCP_PROJECT_ID="your-gcp-project-id"

# Option 2: Edit script directly
# Edit line 13 in scripts/deploy_bxs_gcp.sh:
GCP_PROJECT="your-gcp-project-id"
```

### Error: "Cloud Build config not found"

**Solution:**

```bash
# Verify cloudbuild.bxs.yaml exists
ls -lh /home/user/AiCan_2.0/cloudbuild.bxs.yaml

# If not found, it should have been created as part of this setup
# Check if file was created correctly
```

### Error: "npm test FAILED"

**Solution:**

```bash
# Check test failures
cd /home/user/AiCan_2.0/DevAge/packages/api
npm test

# Fix failing tests before deploying
# Deployment will abort until tests pass
```

### Error: "Health check FAILED (status 500)"

**Symptom:** Deployment succeeded, but health endpoint returns 500 Internal Server Error

**Solution:**

```bash
# Check Cloud Run logs for errors
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=bxs-api" \
  --limit 50 \
  --format json

# Common issues:
# - Missing GEMINI_API_KEY secret
# - Port configuration (must be 8080)
# - Missing environment variables
# - Startup errors in Node.js
```

### Error: "Permission denied" during Cloud Build

**Symptom:** Cloud Build fails with permission errors

**Solution:**

```bash
# Grant Cloud Build service account required roles
PROJECT_NUMBER=$(gcloud projects describe $(gcloud config get-value project) --format="value(projectNumber)")

gcloud projects add-iam-policy-binding $(gcloud config get-value project) \
  --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding $(gcloud config get-value project) \
  --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
  --role="roles/iam.serviceAccountUser"
```

---

## 📈 Performance Monitoring

### Key Metrics to Track

1. **Latency (P95):**
   - Target: < 800ms for `/analyze` with K=200 beam
   - Monitor via Cloud Run metrics dashboard

2. **Error Rate:**
   - Target: < 5% for 15-minute window
   - Set up alert if exceeded

3. **Health Check Uptime:**
   - Target: 99.9% availability
   - P0 alert if < 99% for 5 minutes

4. **Cold Start Frequency:**
   - Monitor how often min-instances=0 causes cold starts
   - Consider increasing min-instances if high traffic

### Setting Up Alerts

```bash
# Create alert policy for health check failures
gcloud alpha monitoring policies create \
  --notification-channels=YOUR_CHANNEL_ID \
  --display-name="BXS API Health Check Failures" \
  --condition-display-name="Health endpoint returning non-200" \
  --condition-threshold-value=0.95 \
  --condition-threshold-duration=300s

# Create alert policy for high error rate
gcloud alpha monitoring policies create \
  --notification-channels=YOUR_CHANNEL_ID \
  --display-name="BXS API High Error Rate" \
  --condition-display-name="Error rate > 5%" \
  --condition-threshold-value=0.05 \
  --condition-threshold-duration=600s
```

---

## 🔄 Next Steps After Deployment

1. **Update Documentation:**
   ```bash
   # Edit docs/BXS_DEPLOYMENT.md
   # Replace "BXS_GCLOUD_URL=https://bxs-api-XXXXXXXX-uc.a.run.app" with actual URL
   ```

2. **Test Python BXSAgent Integration:**
   ```bash
   # Update BXSAgent to use Cloud Run URL
   cd /home/user/AiCan_2.0
   python3 -c "
   import asyncio
   from aican.agents.bxs import BXSAgent, BXSConfig

   async def test():
       config = BXSConfig(api_url='https://bxs-api-XXXXXXXX-uc.a.run.app')
       async with BXSAgent(config) as agent:
           health = await agent.health_check()
           print(f'BXS Cloud Run health: {health}')

   asyncio.run(test())
   "
   ```

3. **Set Up CI/CD Integration:**
   - Create GitHub Actions workflow for automated deployments
   - Trigger on push to `main` branch
   - Use Cloud Build + guarded deploy script

4. **Monitor Costs:**
   - Track Cloud Run costs (requests, CPU, memory)
   - Set budget alerts
   - Consider min-instances=1 for production (avoid cold starts)

5. **Performance Benchmarking:**
   - Run beam search optimality experiment (N=500 hands)
   - Compare Cloud Run latency vs Vercel
   - Adjust machine type if needed (currently 1 CPU, 512Mi)

---

## 📚 References

- **BXS Deployment Docs:** `docs/BXS_DEPLOYMENT.md`
- **Cloud Build Config:** `cloudbuild.bxs.yaml`
- **Deployment Script:** `scripts/deploy_bxs_gcp.sh`
- **Dockerfile:** `DevAge/packages/api/Dockerfile`
- **AiCan SOP:** `.claude/UNIFIED_SOP_V25_1.md`
- **Team Bus Protocol:** `.claude/commands/bus.md`

---

## ✅ Summary

This setup provides:

✅ **Zero-regression deployment** via pre/post-flight guardrails
✅ **Production-ready Cloud Run** deployment (multi-stage Docker, non-root user)
✅ **Automated CI/CD** pipeline via Cloud Build (8 stages)
✅ **Health monitoring** with automatic smoke tests
✅ **Error handling** with clear failure messages and next steps
✅ **Security** via Secret Manager for API keys
✅ **Scalability** via Cloud Run autoscaling (0-10 instances)

**Ready to deploy?** Run `./scripts/deploy_bxs_gcp.sh` after completing prerequisites.
