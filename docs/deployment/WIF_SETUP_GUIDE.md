# Workload Identity Federation (WIF) Setup Guide

This guide walks through setting up keyless authentication for GitHub Actions to deploy to Google Cloud Run using Workload Identity Federation (WIF).

## Prerequisites

- Google Cloud Project with billing enabled
- `gcloud` CLI installed and authenticated
- Owner or Security Admin role on the GCP project

## Step 1: Enable Required APIs

```bash
gcloud services enable \
  iamcredentials.googleapis.com \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com
```

## Step 2: Create Workload Identity Pool

```bash
export PROJECT_ID="gen-lang-client-0749691400"
export POOL_ID="github-actions-pool"
export PROVIDER_ID="github-provider"
export SERVICE_ACCOUNT="github-ci-cd-sa"

# Create the pool
gcloud iam workload-identity-pools create $POOL_ID \
  --project=$PROJECT_ID \
  --location="global" \
  --display-name="GitHub Actions Pool"

# Create the provider
gcloud iam workload-identity-pools providers create-oidc $PROVIDER_ID \
  --project=$PROJECT_ID \
  --location="global" \
  --workload-identity-pool=$POOL_ID \
  --display-name="GitHub Provider" \
  --attribute-mapping="google.subject=assertion.sub,attribute.actor=assertion.actor,attribute.repository=assertion.repository" \
  --issuer-uri="https://token.actions.githubusercontent.com"
```

## Step 3: Create Service Account for CI/CD

```bash
# Create the service account
gcloud iam service-accounts create $SERVICE_ACCOUNT \
  --project=$PROJECT_ID \
  --display-name="GitHub Actions CI/CD Service Account"

# Grant required IAM roles (least-privilege model)
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/artifactregistry.writer"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/run.developer"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/iam.serviceAccountUser"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/cloudbuild.builds.editor"
```

## Step 4: Bind WIF Identity to Service Account

```bash
# Get the pool resource name
export POOL_RESOURCE="projects/$PROJECT_ID/locations/global/workloadIdentityPools/$POOL_ID"

# Allow GitHub Actions from your repository to impersonate the service account
gcloud iam service-accounts add-iam-policy-binding \
  "${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --project=$PROJECT_ID \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/A-iCan/AiCan_2.0"
```

## Step 5: Create Artifact Registry Repository

```bash
export REGION="us-central1"
export REPOSITORY="docker-images"

gcloud artifacts repositories create $REPOSITORY \
  --repository-format=docker \
  --location=$REGION \
  --project=$PROJECT_ID
```

## Step 6: Verify Existing Setup

Before deploying, verify the existing WIF setup has all required permissions:

```bash
bash ops/scripts/verify-wif-setup.sh
```

This script checks:
- WIF pool and provider exist
- Service account exists
- Required IAM roles are granted
- Artifact Registry repository exists

## Step 7: Update GitHub Actions Workflow

The workflow file `.github/workflows/deploy-fullstack-gcp.yml` is configured to use the existing WIF setup:

```yaml
workload_identity_provider: 'projects/448945015343/locations/global/workloadIdentityPools/github-pool/providers/github-provider'
service_account: 'github-actions-accessor@gen-lang-client-0749691400.iam.gserviceaccount.com'
```

**No secrets need to be added to GitHub!** The authentication is completely keyless.

If you need to use a different service account, update the workflow file and ensure that service account has the required roles listed in Step 3.

## Step 8: Verify Setup

Run a test workflow push to verify authentication works:

```bash
git commit --allow-empty -m "test: verify WIF authentication"
git push origin main
```

Check the GitHub Actions logs to confirm authentication succeeds.

## Troubleshooting

### Error: "Permission denied"
- Verify the service account has the required roles
- Check that the WIF binding includes your repository name exactly

### Error: "Workload Identity Pool not found"
- Ensure the pool and provider were created in the correct project
- Verify the pool ID matches in the workflow file

### Error: "Service account not found"
- Verify the service account name matches exactly
- Check that the project ID is correct

## Security Best Practices

1. **Least Privilege**: Only grant the minimum required roles (as shown above)
2. **Repository Scoping**: The binding restricts access to only your repository
3. **Branch Protection**: Consider restricting to specific branches:
   ```bash
   --member="principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/A-iCan/AiCan_2.0,attribute.ref=refs/heads/main"
   ```
4. **Audit Logging**: Enable Cloud Audit Logs to monitor service account usage

## Additional Resources

- [Google Cloud WIF Documentation](https://cloud.google.com/iam/docs/workload-identity-federation)
- [GitHub Actions OIDC Documentation](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect)
- [Workflow File Reference](./deploy-fullstack-gcp.yml)

