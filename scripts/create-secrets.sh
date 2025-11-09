#!/bin/bash
# Create secrets in Secret Manager
# Usage: ./scripts/create-secrets.sh
# Or: GOOGLE_AI_STUDIO_API_KEY=your-key ./scripts/create-secrets.sh

set -e

PROJECT_ID="${GCP_PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || echo '')}"

if [ -z "$PROJECT_ID" ]; then
  echo "❌ GCP_PROJECT_ID not set"
  echo "Run: export GCP_PROJECT_ID=your-project-id"
  exit 1
fi

echo "================================================================================
🔐 CREATING SECRETS IN SECRET MANAGER
Project: $PROJECT_ID
================================================================================"

# Function to create or update secret
create_secret() {
  local secret_name=$1
  local secret_value=$2
  
  if [ -z "$secret_value" ]; then
    echo "⚠️  Skipping $secret_name (no value provided)"
    return 1
  fi
  
  if gcloud secrets describe "$secret_name" --project="$PROJECT_ID" >/dev/null 2>&1; then
    echo "📝 Updating existing secret: $secret_name"
    echo -n "$secret_value" | gcloud secrets versions add "$secret_name" \
      --project="$PROJECT_ID" \
      --data-file=-
    echo "✅ Updated $secret_name"
  else
    echo "➕ Creating new secret: $secret_name"
    echo -n "$secret_value" | gcloud secrets create "$secret_name" \
      --project="$PROJECT_ID" \
      --data-file=- \
      --replication-policy="automatic"
    echo "✅ Created $secret_name"
  fi
}

# Read secrets from environment or prompt
GOOGLE_AI_STUDIO_API_KEY="${GOOGLE_AI_STUDIO_API_KEY:-}"

if [ -z "$GOOGLE_AI_STUDIO_API_KEY" ]; then
  echo ""
  echo "⚠️  GOOGLE_AI_STUDIO_API_KEY not in environment"
  echo "Please provide your Google AI Studio API key:"
  read -s GOOGLE_AI_STUDIO_API_KEY
fi

# Create secrets
create_secret "GOOGLE_AI_STUDIO_API_KEY" "$GOOGLE_AI_STUDIO_API_KEY"

# Grant runtime SA access to secrets
RUNTIME_SA="run-app@${PROJECT_ID}.iam.gserviceaccount.com"

echo ""
echo "Granting runtime SA access to secrets..."

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role="roles/secretmanager.secretAccessor" 2>/dev/null || echo "✅ Permission already granted or will be set by setup-iam.sh"

echo ""
echo "================================================================================
✅ SECRET SETUP COMPLETE
================================================================================"
echo ""
echo "Secrets created:"
gcloud secrets list --project="$PROJECT_ID" --filter="name:GOOGLE_AI_STUDIO_API_KEY" --format="table(name,createTime)" || echo "⚠️  No secrets found"

