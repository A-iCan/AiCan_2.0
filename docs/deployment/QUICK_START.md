# Quick Start: Google Cloud Run Deployment

This guide provides a quick start for deploying the BSX API to Google Cloud Run.

## Prerequisites

- Google Cloud Project: `gen-lang-client-0749691400`
- `gcloud` CLI installed and authenticated
- GitHub repository: `A-iCan/AiCan_2.0`

## Step 1: Verify WIF Setup

The repository already has Workload Identity Federation configured. Verify it has all required permissions:

```bash
bash ops/scripts/verify-wif-setup.sh
```

If any roles are missing, the script will show you the commands to grant them.

## Step 2: Create Artifact Registry Repository (if needed)

```bash
gcloud artifacts repositories create docker-images \
  --repository-format=docker \
  --location=us-central1 \
  --project=gen-lang-client-0749691400
```

## Step 3: Deploy

The deployment is fully automated via GitHub Actions. Simply push to `main`:

```bash
git add .
git commit -m "feat: deploy BSX API to Cloud Run"
git push origin main
```

The workflow will:
1. Run tests
2. Build Docker image with Cloud Build
3. Push to Artifact Registry
4. Deploy to Cloud Run
5. Post STATUS to Team Bus #525

## Step 4: Verify Deployment

Check the GitHub Actions workflow run to see the deployment URL, or:

```bash
gcloud run services describe bsx-api \
  --region=us-central1 \
  --project=gen-lang-client-0749691400 \
  --format="value(status.url)"
```

Test the health endpoint:

```bash
curl $(gcloud run services describe bsx-api --region=us-central1 --project=gen-lang-client-0749691400 --format="value(status.url)")/healthz
```

## Troubleshooting

### Workflow Fails: Permission Denied

Run the verification script and grant any missing roles:

```bash
bash ops/scripts/verify-wif-setup.sh
```

### Build Fails

Check Cloud Build logs:

```bash
gcloud builds list --project=gen-lang-client-0749691400 --limit=5
```

### Service Not Starting

Check Cloud Run logs:

```bash
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=bsx-api" \
  --limit=20 \
  --project=gen-lang-client-0749691400
```

## Next Steps

- [Configure Secrets](SECRET_MANAGER_SETUP.md) for runtime configuration
- [Set up Log Sink](GOOGLE_CLOUD_RUN_DEPLOYMENT_BLUEPRINT.md#43-long-term-analytics-creating-a-log-sink-to-bigquery) for analytics
- [Integrate MLOps](GOOGLE_CLOUD_RUN_DEPLOYMENT_BLUEPRINT.md#section-5-strategic-integration-from-cicd-to-mlops) for model deployment automation

## Related Documentation

- [Full Deployment Blueprint](GOOGLE_CLOUD_RUN_DEPLOYMENT_BLUEPRINT.md)
- [WIF Setup Guide](WIF_SETUP_GUIDE.md)
- [Secret Manager Setup](SECRET_MANAGER_SETUP.md)
- [BSX API README](../../apps/bsx-api/README.md)

