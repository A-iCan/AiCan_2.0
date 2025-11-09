# Secret Manager Setup Guide for Cloud Run

This guide explains how to securely manage runtime secrets for Cloud Run services using Google Secret Manager.

## Overview

Instead of storing secrets in environment variables or Docker images, we use Google Secret Manager to store secrets securely and mount them as environment variables in Cloud Run. This approach:

- **Eliminates secret exposure**: Secrets never appear in code, Docker images, or CI/CD logs
- **Enables rotation**: Update secrets without redeploying
- **Provides auditability**: All secret access is logged
- **Supports versioning**: Roll back to previous secret versions if needed

## Step 1: Create Secrets in Secret Manager

```bash
export PROJECT_ID="gen-lang-client-0749691400"
export SERVICE_NAME="bsx-api"

# Create a database password secret
echo -n "your-secure-password" | gcloud secrets create ${SERVICE_NAME}-db-password \
  --project=$PROJECT_ID \
  --data-file=-

# Create an API key secret
echo -n "your-api-key" | gcloud secrets create ais-api-key \
  --project=$PROJECT_ID \
  --data-file=-

# Or create from a file
gcloud secrets create ${SERVICE_NAME}-db-password \
  --project=$PROJECT_ID \
  --data-file=./secrets/db-password.txt
```

## Step 2: Create Runtime Service Account

The runtime service account is different from the CI/CD service account. This is the account that your Cloud Run service runs as.

```bash
export RUNTIME_SA="${SERVICE_NAME}-runtime-sa"

# Create runtime service account
gcloud iam service-accounts create $RUNTIME_SA \
  --project=$PROJECT_ID \
  --display-name="BSX API Runtime Service Account"

# Grant Secret Manager accessor role
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:${RUNTIME_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

## Step 3: Configure Cloud Run to Use Runtime Service Account

When deploying via GitHub Actions, the workflow automatically uses the runtime service account. For manual deployment:

```bash
gcloud run deploy $SERVICE_NAME \
  --service-account="${RUNTIME_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --region=us-central1 \
  --project=$PROJECT_ID
```

## Step 4: Mount Secrets in Cloud Run Deployment

The GitHub Actions workflow (`.github/workflows/deploy-fullstack-gcp.yml`) includes a `secrets` section:

```yaml
secrets: |
  DB_PASSWORD=${SERVICE_NAME}-db-password:latest
  EXTERNAL_API_KEY=ais-api-key:latest
```

This mounts secrets as environment variables:
- `DB_PASSWORD` → value from `${SERVICE_NAME}-db-password` secret (latest version)
- `EXTERNAL_API_KEY` → value from `ais-api-key` secret (latest version)

## Step 5: Access Secrets in Application Code

Your application code simply reads environment variables:

```typescript
// No Secret Manager client library needed!
const dbPassword = process.env.DB_PASSWORD;
const apiKey = process.env.EXTERNAL_API_KEY;
```

Cloud Run automatically fetches the latest version of each secret when a new instance starts.

## Step 6: Update Secrets Without Redeployment

To rotate a secret:

```bash
# Create a new version
echo -n "new-password" | gcloud secrets versions add ${SERVICE_NAME}-db-password \
  --project=$PROJECT_ID \
  --data-file=-

# New Cloud Run instances will automatically use the new version
# Existing instances continue using the old version until they restart
```

To force all instances to use the new version, trigger a new deployment (even without code changes):

```bash
gcloud run deploy $SERVICE_NAME \
  --region=us-central1 \
  --project=$PROJECT_ID \
  --no-traffic
```

## Step 7: Access Control Best Practices

### Restrict Secret Access by Service Account

Only grant `roles/secretmanager.secretAccessor` to the specific service account that needs it:

```bash
# Grant access to a specific secret (more restrictive)
gcloud secrets add-iam-policy-binding ${SERVICE_NAME}-db-password \
  --project=$PROJECT_ID \
  --member="serviceAccount:${RUNTIME_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Use Secret Versions for Staging/Production

Create separate secrets for different environments:

```bash
# Production secret
gcloud secrets create ${SERVICE_NAME}-db-password-prod

# Staging secret
gcloud secrets create ${SERVICE_NAME}-db-password-staging
```

Then reference the appropriate secret in your deployment workflow based on the environment.

## Troubleshooting

### Error: "Permission denied on secret"
- Verify the runtime service account has `roles/secretmanager.secretAccessor`
- Check that the secret name matches exactly (case-sensitive)
- Ensure the service account is correctly set on the Cloud Run service

### Error: "Secret not found"
- Verify the secret exists: `gcloud secrets list --project=$PROJECT_ID`
- Check the secret name in the workflow matches exactly
- Ensure you're using the correct project ID

### Secrets not updating
- New instances automatically get the latest version
- Existing instances continue using the version they started with
- Trigger a new deployment to force all instances to restart

## Security Best Practices

1. **Never commit secrets**: Use `.gitignore` to exclude secret files
2. **Rotate regularly**: Update secrets on a schedule (e.g., quarterly)
3. **Use least privilege**: Only grant secret access to the specific service account that needs it
4. **Enable audit logs**: Monitor secret access in Cloud Audit Logs
5. **Use versioning**: Pin to specific versions in production, use `latest` only in development

## Additional Resources

- [Google Cloud Secret Manager Documentation](https://cloud.google.com/secret-manager/docs)
- [Cloud Run Secret Mounting](https://cloud.google.com/run/docs/configuring/secrets)
- [Workflow File Reference](../.github/workflows/deploy-fullstack-gcp.yml)

