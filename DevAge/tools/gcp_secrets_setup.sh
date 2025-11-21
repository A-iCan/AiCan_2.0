#!/usr/bin/env bash
set -euo pipefail

# Idempotent GCP Secret Manager setup for AiCan Agents
# Usage:
#   chmod +x tools/gcp_secrets_setup.sh
#   PROJECT_ID="your-project" REGION="us-central1" SERVICE="your-cloud-run-service" \
#     N8N_HMAC_SECRET_VALUE="hmac-secret" AI_AUTH_TOKEN_VALUE="ai-auth-token" \
#     N8N_WEBHOOK_URL="https://n8n.example.com/webhook/social" \
#     GMAIL_API_CREDENTIALS_VALUE='' \
#     tools/gcp_secrets_setup.sh
#
# Notes:
# - If you don't use Gmail credentials as a secret, leave GMAIL_API_CREDENTIALS_VALUE empty.
# - The script will create or add new versions to the secrets as needed, bind access for
#   Cloud Build and Cloud Run service accounts, and wire the Cloud Run service env vars.

PROJECT_ID="${PROJECT_ID:-}"
REGION="${REGION:-us-central1}"
SERVICE="${SERVICE:-revenue-engine}"

N8N_HMAC_SECRET_VALUE="${N8N_HMAC_SECRET_VALUE:-}"
AI_AUTH_TOKEN_VALUE="${AI_AUTH_TOKEN_VALUE:-}"
N8N_WEBHOOK_URL="${N8N_WEBHOOK_URL:-}"
GMAIL_API_CREDENTIALS_VALUE="${GMAIL_API_CREDENTIALS_VALUE:-}"

if [[ -z "$PROJECT_ID" || -z "$N8N_HMAC_SECRET_VALUE" || -z "$AI_AUTH_TOKEN_VALUE" || -z "$N8N_WEBHOOK_URL" ]]; then
  echo "Missing required environment variables."
  echo "Set PROJECT_ID, N8N_HMAC_SECRET_VALUE, AI_AUTH_TOKEN_VALUE, N8N_WEBHOOK_URL (and optionally REGION, SERVICE, GMAIL_API_CREDENTIALS_VALUE)."
  exit 1
fi

echo "[0/6] Enabling Secret Manager API on project: $PROJECT_ID"
gcloud services enable secretmanager.googleapis.com --project "$PROJECT_ID"

echo "[1/6] Creating/updating secrets (idempotent)"
( echo -n "$N8N_HMAC_SECRET_VALUE" | gcloud secrets create N8N_HMAC_SECRET --data-file=- --replication-policy=automatic --project "$PROJECT_ID" ) || \
( echo -n "$N8N_HMAC_SECRET_VALUE" | gcloud secrets versions add N8N_HMAC_SECRET --data-file=- --project "$PROJECT_ID" )

( echo -n "$AI_AUTH_TOKEN_VALUE" | gcloud secrets create AI_AUTH_TOKEN --data-file=- --replication-policy=automatic --project "$PROJECT_ID" ) || \
( echo -n "$AI_AUTH_TOKEN_VALUE" | gcloud secrets versions add AI_AUTH_TOKEN --data-file=- --project "$PROJECT_ID" )

( echo -n "$N8N_WEBHOOK_URL" | gcloud secrets create N8N_SOCIAL_WEBHOOK --data-file=- --replication-policy=automatic --project "$PROJECT_ID" ) || \
( echo -n "$N8N_WEBHOOK_URL" | gcloud secrets versions add N8N_SOCIAL_WEBHOOK --data-file=- --project "$PROJECT_ID" )

if [[ -n "$GMAIL_API_CREDENTIALS_VALUE" ]]; then
  ( echo -n "$GMAIL_API_CREDENTIALS_VALUE" | gcloud secrets create GMAIL_API_CREDENTIALS --data-file=- --replication-policy=automatic --project "$PROJECT_ID" ) || \
  ( echo -n "$GMAIL_API_CREDENTIALS_VALUE" | gcloud secrets versions add GMAIL_API_CREDENTIALS --data-file=- --project "$PROJECT_ID" )
fi

echo "[2/6] Listing secrets:"
gcloud secrets list --project "$PROJECT_ID" --format="value(name)"

echo "[3/6] Binding Secret Manager access for Cloud Build and Cloud Run"
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format 'value(projectNumber)')"
CLOUD_BUILD_SA="${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com"
CLOUD_RUN_SA="${PROJECT_ID}@appspot.gserviceaccount.com"

for S in N8N_HMAC_SECRET AI_AUTH_TOKEN N8N_SOCIAL_WEBHOOK GMAIL_API_CREDENTIALS; do
  gcloud secrets add-iam-policy-binding "$S" \
    --member="serviceAccount:${CLOUD_BUILD_SA}" \
    --role="roles/secretmanager.secretAccessor" \
    --project "$PROJECT_ID" || true
  gcloud secrets add-iam-policy-binding "$S" \
    --member="serviceAccount:${CLOUD_RUN_SA}" \
    --role="roles/secretmanager.secretAccessor" \
    --project "$PROJECT_ID" || true
done

echo "[4/6] Wiring secrets into Cloud Run service env (service: $SERVICE, region: $REGION)"
gcloud run services update "$SERVICE" \
  --region "$REGION" \
  --update-secrets=N8N_HMAC_SECRET=N8N_HMAC_SECRET:latest,AI_AUTH_TOKEN=AI_AUTH_TOKEN:latest,N8N_SOCIAL_WEBHOOK=N8N_SOCIAL_WEBHOOK:latest \
  --project "$PROJECT_ID"

echo "[5/6] Verifying Cloud Run env"
gcloud run services describe "$SERVICE" --region "$REGION" --project "$PROJECT_ID" \
  --format="value(spec.template.spec.containers[].env[])"

cat <<'YAML'
[6/6] Cloud Build snippet (add to cloudbuild.yaml):
availableSecrets:
  secretManager:
    - versionName: projects/PROJECT_ID/secrets/N8N_HMAC_SECRET/versions/latest
      env: 'N8N_HMAC_SECRET'
    - versionName: projects/PROJECT_ID/secrets/AI_AUTH_TOKEN/versions/latest
      env: 'AI_AUTH_TOKEN'
    - versionName: projects/PROJECT_ID/secrets/N8N_SOCIAL_WEBHOOK/versions/latest
      env: 'N8N_SOCIAL_WEBHOOK'
YAML

echo "✅ Secret setup complete."


