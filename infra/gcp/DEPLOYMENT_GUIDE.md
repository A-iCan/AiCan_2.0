# Master TAA Orchestration - Deployment Guide

## 🎯 Overview

This guide provides complete instructions for deploying the **Master TAA (Triple Agent Assessment) Orchestration** workflow to Google Cloud Platform for persistent, autonomous operation.

**Architecture:**
```
Cloud Scheduler → HTTP/Pub/Sub → Cloud Run API → Master TAA Workflow
                                                   ├─ H63: Continuous Evaluation
                                                   ├─ H61/H62: Quality Gates
                                                   └─ TAA1st: Autonomous PR
```

**Purpose:** Enable autonomous, scheduled execution of the MLOps improvement loop for H59 (Product Agent) and H60 (Sales Agent) monetization metrics.

---

## 📋 Prerequisites

### 1. Required Tools

```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Install Docker
# See: https://docs.docker.com/get-docker/

# Verify installations
gcloud --version
docker --version
```

### 2. GCP Project Setup

```bash
# Set your project ID
export PROJECT_ID="your-gcp-project-id"

# Authenticate with GCP
gcloud auth login
gcloud config set project $PROJECT_ID

# Enable required APIs
gcloud services enable \
  run.googleapis.com \
  cloudscheduler.googleapis.com \
  pubsub.googleapis.com \
  containerregistry.googleapis.com \
  secretmanager.googleapis.com
```

### 3. Service Account Creation

```bash
# Create service account for Cloud Scheduler
gcloud iam service-accounts create scheduler-sa \
  --display-name="Cloud Scheduler Service Account for TAA"

# Create service account for Pub/Sub (if using Pub/Sub architecture)
gcloud iam service-accounts create pubsub-sa \
  --display-name="Pub/Sub Service Account for TAA"

# Set environment variables
export SCHEDULER_SA="scheduler-sa@${PROJECT_ID}.iam.gserviceaccount.com"
export PUBSUB_SA="pubsub-sa@${PROJECT_ID}.iam.gserviceaccount.com"
```

---

## 🚀 Deployment Options

You have **two deployment architectures** to choose from:

### Option A: Direct HTTP Trigger (Simpler)
**Cloud Scheduler → HTTP POST → Cloud Run**

**Pros:**
- Simpler architecture
- Fewer moving parts
- Lower latency

**Cons:**
- Tight coupling between scheduler and API
- No event-driven extensibility

### Option B: Pub/Sub Architecture (Recommended for Production)
**Cloud Scheduler → Pub/Sub → Push Subscription → Cloud Run**

**Pros:**
- Decoupled components
- Guaranteed delivery with retries
- Dead letter queue for failed messages
- Multiple subscribers possible

**Cons:**
- Slightly more complex setup
- Additional GCP service dependency

---

## 🏗️ Deployment Steps

### Step 1: Deploy API to Cloud Run

#### Option 1: Automated Deployment Script

```bash
cd /home/user/AiCan_2.0

# Full deployment (build + deploy)
./infra/gcp/deploy-api.sh \
  --project $PROJECT_ID \
  --region us-central1 \
  --env prod

# The script will output the Cloud Run service URL
# Save this URL for the next steps
export CLOUD_RUN_URL="https://aican-api-XXXXX-uc.a.run.app"
```

#### Option 2: Manual Deployment

```bash
cd /home/user/AiCan_2.0

# Build Docker image
docker build \
  -f infra/docker/Dockerfile.api \
  -t gcr.io/${PROJECT_ID}/aican-workflow-api:latest \
  .

# Push to GCR
docker push gcr.io/${PROJECT_ID}/aican-workflow-api:latest

# Deploy to Cloud Run
gcloud run deploy aican-api \
  --image gcr.io/${PROJECT_ID}/aican-workflow-api:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --max-instances 10 \
  --min-instances 1

# Get service URL
export CLOUD_RUN_URL=$(gcloud run services describe aican-api \
  --region us-central1 \
  --format="value(status.url)")

echo "Cloud Run URL: $CLOUD_RUN_URL"
```

### Step 2: Test the API

```bash
# Test health endpoint
curl -sf ${CLOUD_RUN_URL}/health | jq .

# Test manual workflow trigger
curl -X POST ${CLOUD_RUN_URL}/api/trigger/master-taa-loop \
  -H "Content-Type: application/json" \
  -d '{
    "trigger_source": "manual",
    "metadata": {"test": true}
  }' | jq .

# Expected response:
# {
#   "status": "success",
#   "execution_id": "exec_...",
#   "message": "Master TAA workflow completed successfully",
#   "result": { ... }
# }
```

### Step 3A: Set Up Cloud Scheduler (Direct HTTP)

```bash
# Grant Cloud Run invoker permission to scheduler service account
gcloud run services add-iam-policy-binding aican-api \
  --region=us-central1 \
  --member="serviceAccount:${SCHEDULER_SA}" \
  --role="roles/run.invoker"

# Create Cloud Scheduler job (daily at 6 AM)
gcloud scheduler jobs create http master-taa-daily \
  --location=us-central1 \
  --schedule="0 6 * * *" \
  --time-zone="America/Los_Angeles" \
  --uri="${CLOUD_RUN_URL}/api/trigger/master-taa-loop" \
  --http-method=POST \
  --headers="Content-Type=application/json" \
  --message-body='{"trigger_source":"scheduler"}' \
  --oidc-service-account-email=${SCHEDULER_SA}

# Verify the job
gcloud scheduler jobs describe master-taa-daily \
  --location=us-central1

# Test manual execution
gcloud scheduler jobs run master-taa-daily \
  --location=us-central1

# Monitor logs
gcloud scheduler jobs logs master-taa-daily \
  --location=us-central1 \
  --limit=20
```

### Step 3B: Set Up Pub/Sub Architecture (Alternative)

```bash
# Grant Cloud Run invoker permission to Pub/Sub service account
gcloud run services add-iam-policy-binding aican-api \
  --region=us-central1 \
  --member="serviceAccount:${PUBSUB_SA}" \
  --role="roles/run.invoker"

# Create Pub/Sub topic
gcloud pubsub topics create master-taa-trigger

# Create dead letter topic
gcloud pubsub topics create master-taa-dead-letter

# Create push subscription
gcloud pubsub subscriptions create master-taa-push-subscription \
  --topic=master-taa-trigger \
  --push-endpoint="${CLOUD_RUN_URL}/api/trigger/pubsub/master-taa-loop" \
  --push-auth-service-account=${PUBSUB_SA} \
  --dead-letter-topic=master-taa-dead-letter \
  --max-delivery-attempts=5 \
  --ack-deadline=30

# Create Cloud Scheduler job (publishes to Pub/Sub)
gcloud scheduler jobs create pubsub master-taa-daily-pubsub \
  --location=us-central1 \
  --schedule="0 6 * * *" \
  --time-zone="America/Los_Angeles" \
  --topic=master-taa-trigger \
  --message-body='{"trigger_source":"scheduler"}'

# Test Pub/Sub flow
gcloud pubsub topics publish master-taa-trigger \
  --message='{"trigger_source":"manual","execution_id":"test_pubsub_123"}'
```

---

## 📊 Monitoring & Observability

### Cloud Run Logs

```bash
# Tail logs in real-time
gcloud run logs tail aican-api \
  --region us-central1 \
  --follow

# View logs in Cloud Console
# https://console.cloud.google.com/run/detail/us-central1/aican-api/logs
```

### Cloud Scheduler Monitoring

```bash
# View scheduler job status
gcloud scheduler jobs describe master-taa-daily \
  --location=us-central1

# View execution history
gcloud scheduler jobs logs master-taa-daily \
  --location=us-central1 \
  --limit=50
```

### Pub/Sub Monitoring (if using Pub/Sub)

```bash
# Check subscription status
gcloud pubsub subscriptions describe master-taa-push-subscription

# View dead letter messages
gcloud pubsub subscriptions pull master-taa-dead-letter-subscription \
  --limit=10 \
  --auto-ack
```

---

## 🔧 Configuration

### Schedule Customization

Edit the schedule in Cloud Scheduler:

```bash
# Daily at 6 AM
gcloud scheduler jobs update http master-taa-daily \
  --location=us-central1 \
  --schedule="0 6 * * *"

# Every 6 hours
gcloud scheduler jobs update http master-taa-daily \
  --location=us-central1 \
  --schedule="0 */6 * * *"

# Weekdays at 9 AM
gcloud scheduler jobs update http master-taa-daily \
  --location=us-central1 \
  --schedule="0 9 * * 1-5"
```

### Environment Variables

Update Cloud Run environment variables:

```bash
gcloud run services update aican-api \
  --region us-central1 \
  --set-env-vars "ENVIRONMENT=production,LOG_LEVEL=INFO"
```

---

## 🧪 Testing

### Manual Workflow Trigger

```bash
# Test via API
curl -X POST ${CLOUD_RUN_URL}/api/trigger/master-taa-loop \
  -H "Content-Type: application/json" \
  -d '{"trigger_source":"manual"}' | jq .

# Test via Cloud Scheduler
gcloud scheduler jobs run master-taa-daily \
  --location=us-central1

# Test via Pub/Sub
gcloud pubsub topics publish master-taa-trigger \
  --message='{"trigger_source":"test"}'
```

### Local Testing

```bash
# Run API locally
cd /home/user/AiCan_2.0
python3 -m uvicorn aican.api.main:app --reload --port 8080

# Test in another terminal
curl -X POST http://localhost:8080/api/trigger/master-taa-loop \
  -H "Content-Type: application/json" \
  -d '{"trigger_source":"manual"}' | jq .
```

---

## 🚨 Troubleshooting

### Issue: Cloud Run deployment fails

```bash
# Check build logs
gcloud builds list --limit=5

# View detailed build log
gcloud builds log BUILD_ID

# Common fix: Increase timeout
gcloud run deploy aican-api \
  --timeout 600 \
  --memory 4Gi
```

### Issue: Scheduler job fails

```bash
# Check scheduler logs
gcloud scheduler jobs logs master-taa-daily \
  --location=us-central1 \
  --limit=20

# Verify service account permissions
gcloud run services get-iam-policy aican-api \
  --region=us-central1

# Re-grant permissions if needed
gcloud run services add-iam-policy-binding aican-api \
  --region=us-central1 \
  --member="serviceAccount:${SCHEDULER_SA}" \
  --role="roles/run.invoker"
```

### Issue: Workflow execution errors

```bash
# Check Cloud Run logs
gcloud run logs read aican-api \
  --region us-central1 \
  --limit=100 \
  --format=json | jq '.textPayload' -r

# Check scientific_notebook.db exists
# Ensure database is properly initialized before workflow runs
```

---

## 📚 Additional Resources

- **Cloud Run Documentation**: https://cloud.google.com/run/docs
- **Cloud Scheduler Documentation**: https://cloud.google.com/scheduler/docs
- **Pub/Sub Documentation**: https://cloud.google.com/pubsub/docs
- **FastAPI Documentation**: https://fastapi.tiangolo.com/

---

## 🎯 Success Criteria

After deployment, verify:

- ✅ Cloud Run service is deployed and healthy
- ✅ `/health` endpoint returns 200 OK
- ✅ Manual workflow trigger executes successfully
- ✅ Cloud Scheduler job is created and scheduled
- ✅ Automated execution completes without errors
- ✅ Logs show H63 evaluation, quality gates, and TAA analysis
- ✅ NNP scores are calculated and stored

---

**SOP Compliance:** v25.1
**Industry Best Practices:** Google Cloud Run 2025, FastAPI Async Patterns
**Last Updated:** 2025-11-16
