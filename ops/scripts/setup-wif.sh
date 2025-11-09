#!/bin/bash
# Workload Identity Federation Setup Script
# This script automates the setup of WIF for GitHub Actions to Google Cloud

set -euo pipefail

# Configuration
PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
POOL_ID="${WIF_POOL_ID:-github-actions-pool}"
PROVIDER_ID="${WIF_PROVIDER_ID:-github-provider}"
SERVICE_ACCOUNT="${CI_CD_SA:-github-ci-cd-sa}"
REGION="${GCP_REGION:-us-central1}"
REPOSITORY="${GAR_REPOSITORY:-docker-images}"
GITHUB_REPO="${GITHUB_REPO:-A-iCan/AiCan_2.0}"

echo "🚀 Setting up Workload Identity Federation for GitHub Actions"
echo "Project: $PROJECT_ID"
echo "Repository: $GITHUB_REPO"
echo ""

# Step 1: Enable required APIs
echo "📦 Enabling required APIs..."
gcloud services enable \
  iamcredentials.googleapis.com \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  --project="$PROJECT_ID" \
  --quiet

# Step 2: Create Workload Identity Pool
echo "🔐 Creating Workload Identity Pool..."
if gcloud iam workload-identity-pools describe "$POOL_ID" \
  --project="$PROJECT_ID" \
  --location="global" \
  --quiet >/dev/null 2>&1; then
  echo "  ✓ Pool already exists"
else
  gcloud iam workload-identity-pools create "$POOL_ID" \
    --project="$PROJECT_ID" \
    --location="global" \
    --display-name="GitHub Actions Pool"
  echo "  ✓ Pool created"
fi

# Step 3: Create OIDC Provider
echo "🔑 Creating OIDC Provider..."
if gcloud iam workload-identity-pools providers describe "$PROVIDER_ID" \
  --project="$PROJECT_ID" \
  --location="global" \
  --workload-identity-pool="$POOL_ID" \
  --quiet >/dev/null 2>&1; then
  echo "  ✓ Provider already exists"
else
  gcloud iam workload-identity-pools providers create-oidc "$PROVIDER_ID" \
    --project="$PROJECT_ID" \
    --location="global" \
    --workload-identity-pool="$POOL_ID" \
    --display-name="GitHub Provider" \
    --attribute-mapping="google.subject=assertion.sub,attribute.actor=assertion.actor,attribute.repository=assertion.repository" \
    --issuer-uri="https://token.actions.githubusercontent.com"
  echo "  ✓ Provider created"
fi

# Step 4: Create Service Account
echo "👤 Creating CI/CD Service Account..."
if gcloud iam service-accounts describe "${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --project="$PROJECT_ID" \
  --quiet >/dev/null 2>&1; then
  echo "  ✓ Service account already exists"
else
  gcloud iam service-accounts create "$SERVICE_ACCOUNT" \
    --project="$PROJECT_ID" \
    --display-name="GitHub Actions CI/CD Service Account"
  echo "  ✓ Service account created"
fi

# Step 5: Grant IAM Roles
echo "🔒 Granting IAM roles..."
ROLES=(
  "roles/artifactregistry.writer"
  "roles/run.developer"
  "roles/iam.serviceAccountUser"
  "roles/storage.objectAdmin"
  "roles/cloudbuild.builds.editor"
)

for ROLE in "${ROLES[@]}"; do
  if gcloud projects get-iam-policy "$PROJECT_ID" \
    --flatten="bindings[].members" \
    --filter="bindings.members:serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com AND bindings.role:${ROLE}" \
    --format="value(bindings.role)" \
    --quiet | grep -q "$ROLE"; then
    echo "  ✓ $ROLE already granted"
  else
    gcloud projects add-iam-policy-binding "$PROJECT_ID" \
      --member="serviceAccount:${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
      --role="$ROLE" \
      --condition=None \
      --quiet
    echo "  ✓ $ROLE granted"
  fi
done

# Step 6: Bind WIF Identity to Service Account
echo "🔗 Binding WIF identity to service account..."
POOL_RESOURCE="projects/$PROJECT_ID/locations/global/workloadIdentityPools/$POOL_ID"
MEMBER="principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/${GITHUB_REPO}"

# Check if binding already exists
if gcloud iam service-accounts get-iam-policy \
  "${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --project="$PROJECT_ID" \
  --flatten="bindings[].members" \
  --filter="bindings.members:${MEMBER}" \
  --format="value(bindings.members)" \
  --quiet | grep -q "$MEMBER"; then
  echo "  ✓ Binding already exists"
else
  gcloud iam service-accounts add-iam-policy-binding \
    "${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --project="$PROJECT_ID" \
    --role="roles/iam.workloadIdentityUser" \
    --member="$MEMBER" \
    --quiet
  echo "  ✓ Binding created"
fi

# Step 7: Create Artifact Registry Repository
echo "📦 Creating Artifact Registry repository..."
if gcloud artifacts repositories describe "$REPOSITORY" \
  --location="$REGION" \
  --project="$PROJECT_ID" \
  --quiet >/dev/null 2>&1; then
  echo "  ✓ Repository already exists"
else
  gcloud artifacts repositories create "$REPOSITORY" \
    --repository-format=docker \
    --location="$REGION" \
    --project="$PROJECT_ID" \
    --quiet
  echo "  ✓ Repository created"
fi

# Output summary
echo ""
echo "✅ Setup complete!"
echo ""
echo "Workload Identity Provider:"
echo "  projects/$PROJECT_ID/locations/global/workloadIdentityPools/$POOL_ID/providers/$PROVIDER_ID"
echo ""
echo "Service Account:"
echo "  ${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
echo ""
echo "Next steps:"
echo "  1. Verify the workflow file has the correct WIF provider path"
echo "  2. Push a commit to trigger the workflow"
echo "  3. Check GitHub Actions logs to verify authentication"
echo ""
echo "To restrict to specific branches, update the binding:"
echo "  gcloud iam service-accounts add-iam-policy-binding \\"
echo "    ${SERVICE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com \\"
echo "    --role=roles/iam.workloadIdentityUser \\"
echo "    --member='principalSet://iam.googleapis.com/${POOL_RESOURCE}/attribute.repository/${GITHUB_REPO},attribute.ref=refs/heads/main'"

