# BSX Coach Infrastructure Runbook

One-page runbook for GCP infrastructure setup and maintenance.

## Prerequisites

- GCP Project with billing enabled
- `gcloud` CLI installed and authenticated
- Project owner or admin permissions

## One-Time Setup

### 1. Enable Required APIs

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  apigateway.googleapis.com \
  servicemanagement.googleapis.com \
  servicecontrol.googleapis.com \
  cloudscheduler.googleapis.com \
  pubsub.googleapis.com \
  bigquery.googleapis.com \
  secretmanager.googleapis.com
```

### 2. Create Artifact Registry Repository

```bash
gcloud artifacts repositories create bsx \
  --repository-format=docker \
  --location=us-west1 \
  --description="BSX Coach Docker images"
```

### 3. Create Service Account for Cloud Run

```bash
gcloud iam service-accounts create bsx-coach \
  --display-name="BSX Coach Service Account"

# Grant necessary permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:bsx-coach@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### 4. Grant Cloud Build Permissions

```bash
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
CLOUD_BUILD_SA="${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$CLOUD_BUILD_SA" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$CLOUD_BUILD_SA" \
  --role="roles/iam.serviceAccountUser"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:$CLOUD_BUILD_SA" \
  --role="roles/artifactregistry.admin"
```

### 5. Create Cloud Build Trigger

```bash
# Connect GitHub repository (one-time)
gcloud builds triggers create github \
  --name="bsx-coach-deploy" \
  --repo-name="AiCan_2.0" \
  --repo-owner="A-iCan" \
  --branch-pattern="^main$" \
  --build-config="cloudbuild.yaml" \
  --substitutions="_SERVICE=bsx-coach,_REGION=us-west1,_ARTIFACT_REPO=bsx"
```

## Deployment

### Manual Deployment

```bash
# Build and deploy
gcloud builds submit --config=cloudbuild.yaml
```

### Automatic Deployment

Push to `main` branch → Cloud Build trigger → Automatic deploy

## Monitoring

### Cloud Run Metrics

```bash
# View service metrics
gcloud run services describe bsx-coach --region=us-west1

# View logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=bsx-coach" --limit=50
```

### API Gateway Metrics

```bash
# View API Gateway metrics
gcloud api-gateway gateways describe bsx-gateway --location=us-west1
```

## Troubleshooting

### Build Failures

```bash
# Check build logs
gcloud builds list --limit=5
gcloud builds log BUILD_ID
```

### Deployment Failures

```bash
# Check Cloud Run service status
gcloud run services describe bsx-coach --region=us-west1

# Check service logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=bsx-coach" --limit=100
```

### API Gateway Issues

```bash
# Verify API Gateway config
gcloud api-gateway api-configs describe bsx-config --api=bsx-coach-api

# Check IAM permissions
gcloud run services get-iam-policy bsx-coach --region=us-west1
```

## Rollback

```bash
# List revisions
gcloud run revisions list --service=bsx-coach --region=us-west1

# Rollback to previous revision
gcloud run services update-traffic bsx-coach \
  --to-revisions=REVISION_NAME=100 \
  --region=us-west1
```

## Cost Optimization

- **Min instances**: 0 (scale to zero when idle)
- **Max instances**: 5 (adjust based on traffic)
- **CPU**: 2 (adjust based on workload)
- **Memory**: 2Gi (monitor and adjust)

## Security

- ✅ Cloud Run requires authentication
- ✅ API Gateway uses API keys
- ✅ Secrets stored in Secret Manager
- ✅ IAM roles follow least privilege

