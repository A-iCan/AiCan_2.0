# OIDC Workload Identity Federation Setup Guide

**SOP v25.1 Compliant**  
**Framework:** NNP, F2S2, H0M

## Overview

This guide sets up GitHub Actions → Google Cloud Workload Identity Federation (OIDC) for secure, prompt-free deployments. No long-lived tokens in the repo.

## Prerequisites

- GCP Project with billing enabled
- GitHub repository: A-iCan/AiCan_2.0
- `gcloud` CLI installed and authenticated

## Step 1: Create Workload Identity Pool

```bash
# Set variables
PROJECT_ID=your-project-id
POOL_ID=github-actions-pool
PROVIDER_ID=github-provider

# Create pool
gcloud iam workload-identity-pools create $POOL_ID \
  --project=$PROJECT_ID \
  --location=global \
  --display-name="GitHub Actions Pool"

# Create provider
gcloud iam workload-identity-pools providers create-oidc $PROVIDER_ID \
  --project=$PROJECT_ID \
  --location=global \
  --workload-identity-pool=$POOL_ID \
  --display-name="GitHub Provider" \
  --attribute-mapping="google.subject=assertion.sub,attribute.actor=assertion.actor,attribute.repository=assertion.repository" \
  --issuer-uri="https://token.actions.githubusercontent.com"
```

## Step 2: Create Service Account

```bash
# Create service account
SA_NAME=github-actions-deployer
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud iam service-accounts create $SA_NAME \
  --project=$PROJECT_ID \
  --display-name="GitHub Actions Deployer"

# Grant minimal permissions
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/iam.serviceAccountUser"

gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/artifactregistry.admin"
```

## Step 3: Allow GitHub Actions to Impersonate Service Account

```bash
# Get pool resource name
POOL_RESOURCE="projects/$PROJECT_ID/locations/global/workloadIdentityPools/$POOL_ID"

# Allow GitHub Actions to impersonate service account
gcloud iam service-accounts add-iam-policy-binding $SA_EMAIL \
  --project=$PROJECT_ID \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/A-iCan/AiCan_2.0"
```

## Step 4: Get Provider Resource Name

```bash
# Get full provider resource name
PROVIDER_RESOURCE="${POOL_RESOURCE}/providers/${PROVIDER_ID}"
echo "WIF_PROVIDER: $PROVIDER_RESOURCE"
echo "WIF_SERVICE_ACCOUNT: $SA_EMAIL"
```

## Step 5: Set GitHub Secrets

```bash
# Set secrets in GitHub
gh secret set WIF_PROVIDER -R A-iCan/AiCan_2.0 -b"$PROVIDER_RESOURCE"
gh secret set WIF_SERVICE_ACCOUNT -R A-iCan/AiCan_2.0 -b"$SA_EMAIL"
gh secret set GCP_REGION -R A-iCan/AiCan_2.0 -b"us-west1"
```

## Step 6: Verify Setup

```bash
# Test authentication (in GitHub Actions)
# The workflow will automatically authenticate using OIDC
# No tokens needed!
```

## Benefits

- ✅ **No long-lived tokens** in repo or secrets
- ✅ **Short-lived credentials** (automatic rotation)
- ✅ **Minimal permissions** (least privilege)
- ✅ **Audit trail** (all actions logged)
- ✅ **No prompts** (agents deploy automatically)

## Troubleshooting

### Authentication Fails

```bash
# Verify provider configuration
gcloud iam workload-identity-pools providers describe $PROVIDER_ID \
  --project=$PROJECT_ID \
  --location=global \
  --workload-identity-pool=$POOL_ID

# Check service account permissions
gcloud projects get-iam-policy $PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:serviceAccount:${SA_EMAIL}"
```

### Workflow Fails

- Check GitHub Actions logs for OIDC errors
- Verify repository name matches: `A-iCan/AiCan_2.0`
- Ensure `id-token: write` permission is set

## Related Documentation

- `docs/CREDENTIAL_MANAGEMENT.md` - Credential management guide
- `.github/workflows/deploy-ais-oidc.yml` - OIDC workflow example
- Google Cloud: https://cloud.google.com/iam/docs/workload-identity-federation

---

**Last Updated:** 2025-11-09T08:50:00Z  
**Agent:** Cursor User 2  
**SOP Version:** v25.1

