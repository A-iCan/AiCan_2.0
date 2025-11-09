#!/bin/bash
# Verify Workload Identity Federation and Service Account Permissions
# This script checks if the WIF setup is correct and the service account has required permissions

set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
PROJECT_NUMBER="${GCP_PROJECT_NUMBER:-448945015343}"
SERVICE_ACCOUNT="${CI_CD_SA:-github-actions-accessor}"
POOL_ID="${WIF_POOL_ID:-github-pool}"
PROVIDER_ID="${WIF_PROVIDER_ID:-github-provider}"
GITHUB_REPO="${GITHUB_REPO:-A-iCan/AiCan_2.0}"

echo "🔍 Verifying Workload Identity Federation Setup"
echo "Project: $PROJECT_ID (Number: $PROJECT_NUMBER)"
echo "Service Account: ${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
echo ""

# Check if WIF pool exists
echo "1. Checking Workload Identity Pool..."
if gcloud iam workload-identity-pools describe "$POOL_ID" \
  --project="$PROJECT_ID" \
  --location="global" \
  --quiet >/dev/null 2>&1; then
  echo "   ✅ Pool '$POOL_ID' exists"
else
  echo "   ❌ Pool '$POOL_ID' not found"
  exit 1
fi

# Check if provider exists
echo "2. Checking OIDC Provider..."
if gcloud iam workload-identity-pools providers describe "$PROVIDER_ID" \
  --project="$PROJECT_ID" \
  --location="global" \
  --workload-identity-pool="$POOL_ID" \
  --quiet >/dev/null 2>&1; then
  echo "   ✅ Provider '$PROVIDER_ID' exists"
else
  echo "   ❌ Provider '$PROVIDER_ID' not found"
  exit 1
fi

# Check if service account exists
echo "3. Checking Service Account..."
if gcloud iam service-accounts describe "${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --project="$PROJECT_ID" \
  --quiet >/dev/null 2>&1; then
  echo "   ✅ Service account exists"
else
  echo "   ❌ Service account not found"
  exit 1
fi

# Check WIF binding
echo "4. Checking WIF Binding..."
POOL_RESOURCE="projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/$POOL_ID"
MEMBER="principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/${GITHUB_REPO}"

if gcloud iam service-accounts get-iam-policy \
  "${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --project="$PROJECT_ID" \
  --flatten="bindings[].members" \
  --filter="bindings.members:${MEMBER}" \
  --format="value(bindings.members)" \
  --quiet | grep -q "$MEMBER"; then
  echo "   ✅ WIF binding exists for repository"
else
  echo "   ⚠️  WIF binding may not exist for repository (check manually)"
fi

# Check required IAM roles
echo "5. Checking Required IAM Roles..."
REQUIRED_ROLES=(
  "roles/artifactregistry.writer"
  "roles/run.developer"
  "roles/iam.serviceAccountUser"
  "roles/storage.objectAdmin"
  "roles/cloudbuild.builds.editor"
)

MISSING_ROLES=()
for ROLE in "${REQUIRED_ROLES[@]}"; do
  if gcloud projects get-iam-policy "$PROJECT_ID" \
    --flatten="bindings[].members" \
    --filter="bindings.members:serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com AND bindings.role:${ROLE}" \
    --format="value(bindings.role)" \
    --quiet | grep -q "$ROLE"; then
    echo "   ✅ $ROLE"
  else
    echo "   ❌ Missing: $ROLE"
    MISSING_ROLES+=("$ROLE")
  fi
done

if [ ${#MISSING_ROLES[@]} -gt 0 ]; then
  echo ""
  echo "⚠️  Missing IAM roles detected. Grant them with:"
  for ROLE in "${MISSING_ROLES[@]}"; do
    echo "   gcloud projects add-iam-policy-binding $PROJECT_ID \\"
    echo "     --member=\"serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com\" \\"
    echo "     --role=\"$ROLE\""
  done
fi

# Check Artifact Registry repository
echo "6. Checking Artifact Registry Repository..."
GAR_REPO="${GAR_REPOSITORY:-docker-images}"
GAR_LOCATION="${GAR_LOCATION:-us-central1}"

if gcloud artifacts repositories describe "$GAR_REPO" \
  --location="$GAR_LOCATION" \
  --project="$PROJECT_ID" \
  --quiet >/dev/null 2>&1; then
  echo "   ✅ Repository '$GAR_REPO' exists in $GAR_LOCATION"
else
  echo "   ⚠️  Repository '$GAR_REPO' not found. Create with:"
  echo "      gcloud artifacts repositories create $GAR_REPO \\"
  echo "        --repository-format=docker \\"
  echo "        --location=$GAR_LOCATION \\"
  echo "        --project=$PROJECT_ID"
fi

echo ""
echo "✅ Verification complete!"
if [ ${#MISSING_ROLES[@]} -eq 0 ]; then
  echo "🎉 All checks passed. Ready for deployment!"
else
  echo "⚠️  Please grant missing roles before deploying."
fi

