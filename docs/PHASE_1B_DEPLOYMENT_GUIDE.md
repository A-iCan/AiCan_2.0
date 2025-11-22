# MergeProof Phase 1b: Production Deployment Guide

## Overview

This guide covers production deployment of MergeProof SaaS MVP from Phase 1a (PostgreSQL database) to Phase 1b (GCP Cloud SQL + Cloud Run).

**Timeline:** 5-7 hours (GCP configuration + deployment + validation)
**Status:** Assets ready, awaiting GCP IAM permissions
**Cost estimate:** $16-28/month (small production deployment)

---

## Prerequisites Checklist

Before beginning Phase 1b deployment:

### 1. GCP Project Setup
- [ ] GCP project created
- [ ] Billing enabled
- [ ] User has Editor or Owner role in the project
- [ ] `gcloud` CLI installed and authenticated
- [ ] Service account created with Cloud SQL Admin + Cloud Run Admin roles

### 2. Local Environment
- [ ] PostgreSQL 14 installed (for local testing)
- [ ] Docker installed and running
- [ ] Docker Compose installed
- [ ] Python 3.10+ with dependencies installed
- [ ] All Phase 1a tests passing (27/27 integration tests)

### 3. GCP Services
- [ ] Cloud SQL API enabled
- [ ] Cloud Run API enabled
- [ ] Secret Manager API enabled
- [ ] Cloud Resource Manager API enabled
- [ ] Logging API enabled

---

## Phase 1b Deployment Steps

### Step 1: GCP Project Configuration (30 minutes)

**1a. Set active GCP project:**
```bash
GCP_PROJECT="your-project-id"
gcloud config set project "$GCP_PROJECT"
```

**1b. Enable required APIs:**
```bash
gcloud services enable \
  cloudsql.googleapis.com \
  cloudrun.googleapis.com \
  secretmanager.googleapis.com \
  logging.googleapis.com \
  monitoring.googleapis.com \
  cloudresourcemanager.googleapis.com
```

**1c. Create service account (if needed):**
```bash
gcloud iam service-accounts create mergeproof-sa \
  --display-name="MergeProof SaaS Service Account"

# Grant required roles
gcloud projects add-iam-policy-binding "$GCP_PROJECT" \
  --member="serviceAccount:mergeproof-sa@$GCP_PROJECT.iam.gserviceaccount.com" \
  --role="roles/cloudsql.admin"

gcloud projects add-iam-policy-binding "$GCP_PROJECT" \
  --member="serviceAccount:mergeproof-sa@$GCP_PROJECT.iam.gserviceaccount.com" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding "$GCP_PROJECT" \
  --member="serviceAccount:mergeproof-sa@$GCP_PROJECT.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Step 2: Deploy Cloud SQL Instance (45 minutes)

**2a. Create PostgreSQL instance:**
```bash
gcloud sql instances create mergeproof-prod \
  --database-version=POSTGRES_14 \
  --tier=db-f1-micro \
  --region=us-central1 \
  --availability-type=REGIONAL \
  --backup-start-time=03:00 \
  --retained-backups-count=30 \
  --transaction-log-retention-days=7 \
  --enable-bin-log
```

**2b. Create database:**
```bash
gcloud sql databases create mergeproof \
  --instance=mergeproof-prod \
  --charset=UTF8
```

**2c. Create application user:**
```bash
# Generate secure password
PASSWORD=$(openssl rand -base64 32)

gcloud sql users create mergeproof-app \
  --instance=mergeproof-prod \
  --password="$PASSWORD"

# Save credentials securely (use Secret Manager)
echo "$PASSWORD" | gcloud secrets create mergeproof-db-password --data-file=-
```

**2d. Get connection details:**
```bash
# Get instance IP
INSTANCE_IP=$(gcloud sql instances describe mergeproof-prod \
  --format="value(ipAddresses[0].ipAddress)")

echo "Database IP: $INSTANCE_IP"
echo "Connection string: postgresql://mergeproof-app:$PASSWORD@$INSTANCE_IP:5432/mergeproof"
```

**2e. Test connection locally:**
```bash
psql "postgresql://mergeproof-app:$PASSWORD@$INSTANCE_IP:5432/mergeproof" \
  -c "SELECT version();"
```

### Step 3: Containerize Application (30 minutes)

**3a. Build Docker image:**
```bash
docker build -t gcr.io/$GCP_PROJECT/mergeproof:v1.0 .
```

**3b. Push to Container Registry:**
```bash
gcloud auth configure-docker gcr.io
docker push gcr.io/$GCP_PROJECT/mergeproof:v1.0
```

**3c. Verify image:**
```bash
gcloud container images list --repository=gcr.io/$GCP_PROJECT
```

### Step 4: Deploy to Cloud Run (30 minutes)

**4a. Store database credentials in Secret Manager:**
```bash
# Database URL
DATABASE_URL="postgresql://mergeproof-app:$PASSWORD@$INSTANCE_IP:5432/mergeproof"
echo "$DATABASE_URL" | gcloud secrets create mergeproof-db-url --data-file=-

# API Secret Key
SECRET_KEY=$(openssl rand -hex 32)
echo "$SECRET_KEY" | gcloud secrets create mergeproof-secret-key --data-file=-
```

**4b. Create service account with Secret Manager access:**
```bash
gcloud iam service-accounts create mergeproof-cloud-run \
  --display-name="MergeProof Cloud Run Service Account"

gcloud secrets add-iam-policy-binding mergeproof-db-url \
  --member="serviceAccount:mergeproof-cloud-run@$GCP_PROJECT.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding mergeproof-secret-key \
  --member="serviceAccount:mergeproof-cloud-run@$GCP_PROJECT.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding mergeproof-db-password \
  --member="serviceAccount:mergeproof-cloud-run@$GCP_PROJECT.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

**4c. Deploy to Cloud Run:**
```bash
gcloud run deploy mergeproof-prod \
  --image=gcr.io/$GCP_PROJECT/mergeproof:v1.0 \
  --platform=managed \
  --region=us-central1 \
  --memory=512Mi \
  --cpu=2 \
  --timeout=60 \
  --max-instances=10 \
  --min-instances=1 \
  --allow-unauthenticated \
  --service-account=mergeproof-cloud-run@$GCP_PROJECT.iam.gserviceaccount.com \
  --set-env-vars "DATABASE_URL=postgresql://mergeproof-app:$PASSWORD@$INSTANCE_IP:5432/mergeproof,LOG_LEVEL=info,API_HOST=0.0.0.0,API_PORT=8080" \
  --source=.
```

**4d. Get service URL:**
```bash
SERVICE_URL=$(gcloud run services describe mergeproof-prod \
  --region=us-central1 \
  --format='value(status.url)')

echo "Service deployed at: $SERVICE_URL"
```

### Step 5: Validation & Testing (1 hour)

**5a. Health check:**
```bash
curl "$SERVICE_URL/v1/mergeproof/health" | jq .
```

**5b. Run integration tests against production:**
```bash
# Set production database URL
export DATABASE_URL="postgresql://mergeproof-app:$PASSWORD@$INSTANCE_IP:5432/mergeproof"

# Run tests
pytest tests/test_mergeproof_saas_integration.py -v

# Expected: All 27 tests passing
```

**5c. E2E validation:**
```bash
pytest tests/test_mergeproof_e2e_validation.py -v

# Expected: 5-step workflow passing
```

**5d. Load testing:**
```bash
python3 -m locust -f aican/mergeproof/load_test.py \
  --host="$SERVICE_URL" \
  --users=10 \
  --spawn-rate=2 \
  --run-time=5m \
  --headless
```

### Step 6: Monitoring Setup (30 minutes)

**6a. Enable Cloud Run logging:**
```bash
gcloud logging sinks create mergeproof-sink \
  logging.googleapis.com/projects/$GCP_PROJECT/logs/mergeproof \
  --log-filter='resource.type="cloud_run_revision" AND resource.labels.service_name="mergeproof-prod"'
```

**6b. Create monitoring dashboard:**
```bash
# View metrics in Cloud Console:
# Monitoring > Dashboards > Create Dashboard
# Add widgets for:
# - Request latency (P50, P95, P99)
# - Error rate
# - Request count
# - Database connection pool
```

**6c. Set up alerts:**
```bash
# Create alert policy for high error rate:
gcloud alpha monitoring policies create \
  --notification-channels=CHANNEL_ID \
  --display-name="MergeProof High Error Rate" \
  --condition-display-name="Error rate > 5%" \
  --condition-threshold-value=5 \
  --condition-threshold-duration=300s
```

### Step 7: Customer Onboarding (2 hours)

**7a. Create beta customer onboarding checklist:**
- [ ] Customer GCP project ID recorded
- [ ] Customer email configured
- [ ] API key generated and shared securely
- [ ] Customer notified of service URL
- [ ] Documentation provided (API_DOCUMENTATION.md)
- [ ] Support contact information shared

**7b. Generate API key for customer:**
```bash
# Via application endpoint:
curl -X POST "$SERVICE_URL/v1/mergeproof/register-repo" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "customer-org/repo-name",
    "description": "Customer repository",
    "contact_email": "customer@example.com"
  }' | jq .
```

**7c. Test customer integration:**
```bash
# Customer uses their API key to evaluate CI runs:
curl -X POST "$SERVICE_URL/v1/mergeproof/evaluate-ci" \
  -H "Authorization: Bearer mp_customer_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "customer-org/repo-name",
    "commit_sha": "abc123def456...",
    "test_count": 100,
    "test_passed": 98,
    "test_failed": 2,
    "test_skipped": 0,
    "duration_seconds": 45.0,
    "flake_score": 0.02,
    "coverage_percent": 85.5,
    "files_changed": 5,
    "lines_changed": 120
  }' | jq .
```

---

## Rollback Procedure

If production deployment encounters critical issues:

**1. Immediate rollback:**
```bash
# Delete current Cloud Run deployment
gcloud run services delete mergeproof-prod --region=us-central1

# Redeploy previous version
gcloud run deploy mergeproof-prod \
  --image=gcr.io/$GCP_PROJECT/mergeproof:v0.9 \
  --region=us-central1 \
  [... other parameters ...]
```

**2. Investigate issue:**
- Check Cloud Run logs: `gcloud run services logs read mergeproof-prod`
- Check database connections: Query Cloud SQL metrics in Cloud Console
- Review error metrics in Cloud Monitoring

**3. Fix and redeploy:**
- Fix the issue in code
- Build new image: `docker build -t gcr.io/$GCP_PROJECT/mergeproof:v1.1 .`
- Push: `docker push gcr.io/$GCP_PROJECT/mergeproof:v1.1`
- Redeploy with fixed image

---

## Monitoring Checklist (After Deployment)

Daily monitoring tasks:

- [ ] Check Cloud Run error rate (target: < 1%)
- [ ] Monitor database CPU usage (target: < 60%)
- [ ] Review API latency (target: P95 < 2s)
- [ ] Verify backup completion (daily 03:00 UTC)
- [ ] Check customer integration success rate
- [ ] Review security logs for unauthorized access attempts

---

## Cost Optimization

### Immediate Costs (First Month)
- **Cloud SQL:** ~$8-12 (db-f1-micro with 30-day backup retention)
- **Cloud Run:** ~$4-8 (1 vCPU, 512MB memory, 1M+ invocations)
- **Networking:** ~$2-3 (egress traffic)
- **Total:** ~$14-23/month

### To Reduce Costs
1. Use preemptible Cloud Run instances (50% discount)
2. Configure Cloud SQL to use shared-core db-g1-small ($3.50/month)
3. Reduce backup retention from 30 to 7 days
4. Use Cloud CDN for static API documentation

---

## Next Steps (Phase 2)

After Phase 1b deployment is stable:

1. **Beta customer onboarding** (2-3 customers)
2. **Real usage metrics collection** (2-4 weeks)
3. **Performance optimization** based on actual usage patterns
4. **GA launch preparation** (pricing, SLA, support model)
5. **Marketing & sales enablement** (case studies, demo environment)

---

## Support & Escalation

**Issue:** Cloud Run deployment fails with permission error
**Resolution:** Check service account has Cloud Run Admin role

**Issue:** Database connection timeout
**Resolution:** Verify Cloud SQL instance has public IP and firewall allows Cloud Run

**Issue:** API health checks failing
**Resolution:** Check database connection string in environment variables

**Issue:** Customer API keys not working
**Resolution:** Verify Bearer token format (mp_XXXXX) and check Secret Manager access

---

## Questions & Feedback

For questions about Phase 1b deployment, refer to:
- `aican/mergeproof/API_DOCUMENTATION.md` - Customer API reference
- `docker-compose.yml` - Local development setup
- `scripts/deploy-to-gcp.sh` - Automated deployment script
- Commit message: `feat(phase-1b): Add production deployment assets for MergeProof`
