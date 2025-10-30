#!/bin/bash
# Deploy Render Service Fix to Cloud Run
# Fixes: Data URI support, null audio handling, maxBuffer 10MB
# Branch: fix/intake-path-bus-outbox
# Commit: 2d7b36b5a8

set -e

echo "🔧 Deploy Render Service Fix"
echo "=============================="
echo ""

# Check if we're on the correct branch
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")
echo "Current branch: $CURRENT_BRANCH"
echo ""

if [ "$CURRENT_BRANCH" != "fix/intake-path-bus-outbox" ]; then
  echo "⚠️  Warning: Not on branch 'fix/intake-path-bus-outbox'"
  echo "   Fixes are on branch: fix/intake-path-bus-outbox"
  echo "   Current branch: $CURRENT_BRANCH"
  echo ""
  read -p "Continue anyway? (y/N) " -n 1 -r
  echo
  if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Aborted. Switch to fix/intake-path-bus-outbox first."
    exit 1
  fi
fi

# Check gcloud authentication
echo "🔐 Checking gcloud authentication..."
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" &>/dev/null; then
  echo "❌ No active gcloud authentication found"
  echo ""
  echo "Please run: gcloud auth login"
  exit 1
fi

ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)")
echo "✅ Authenticated as: $ACTIVE_ACCOUNT"
echo ""

# Check project
CURRENT_PROJECT=$(gcloud config get-value project 2>/dev/null || echo "NOT_SET")
echo "Current project: $CURRENT_PROJECT"
echo ""

# Set target project
TARGET_PROJECT="aican-render"
if [ "$CURRENT_PROJECT" != "$TARGET_PROJECT" ]; then
  echo "⚠️  Current project ($CURRENT_PROJECT) differs from target ($TARGET_PROJECT)"
  read -p "Set project to $TARGET_PROJECT? (y/N) " -n 1 -r
  echo
  if [[ $REPLY =~ ^[Yy]$ ]]; then
    gcloud config set project $TARGET_PROJECT
    echo "✅ Project set to $TARGET_PROJECT"
  fi
fi
echo ""

# Check gcloud permissions
echo "🔍 Checking IAM permissions..."
if ! gcloud projects describe $TARGET_PROJECT &>/dev/null; then
  echo "❌ Cannot access project $TARGET_PROJECT"
  echo "   Error: PERMISSION_DENIED"
  echo ""
  echo "Required roles:"
  echo "  - roles/run.admin (Cloud Run Admin)"
  echo "  - roles/iam.serviceAccountUser (Service Account User)"
  echo ""
  echo "Contact project owner: theanhbach@gmail.com"
  echo "Or run: gcloud projects add-iam-policy-binding $TARGET_PROJECT \\"
  echo "         --member=user:theanhbach@gmail.com \\"
  echo "         --role=roles/run.admin"
  exit 1
fi
echo "✅ Project accessible"
echo ""

# Check if render-service directory exists
if [ ! -d "render-service" ]; then
  echo "❌ Error: render-service directory not found"
  echo "   Run from DevAge root directory"
  exit 1
fi
echo "✅ render-service directory found"
echo ""

# Show what will be deployed
echo "📦 What will be deployed:"
echo "  - Data URI support for images/audio"
echo "  - Null audio handling"
echo "  - 10MB maxBuffer for ffmpeg"
echo "  - Branch: fix/intake-path-bus-outbox"
echo "  - Commit: 2d7b36b5a8"
echo ""

read -p "🚀 Deploy to Cloud Run? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
  echo "❌ Aborted"
  exit 0
fi

echo ""
echo "🚀 Deploying to Cloud Run..."
echo "   Service: aican-render"
echo "   Region: us-central1"
echo "   Project: $TARGET_PROJECT"
echo ""

cd render-service

# Deploy (without secrets if they don't exist)
gcloud run deploy aican-render \
  --source . \
  --platform managed \
  --region us-central1 \
  --project $TARGET_PROJECT \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 600s \
  --concurrency 4 \
  --min-instances 0 \
  --max-instances 10 \
  --set-env-vars "NODE_ENV=production,YT_OFF=false" || {
  echo ""
  echo "❌ Deployment failed"
  echo ""
  echo "Common issues:"
  echo "1. IAM permissions missing (roles/run.admin)"
  echo "2. Billing not enabled for project"
  echo "3. Cloud Run API not enabled"
  echo ""
  echo "Check: gcloud projects describe $TARGET_PROJECT"
  exit 1
}

cd ..

# Get service URL
SERVICE_URL=$(gcloud run services describe aican-render --region us-central1 --project $TARGET_PROJECT --format 'value(status.url)' 2>/dev/null || echo "UNKNOWN")

echo ""
echo "✅ Deployment complete!"
echo ""
echo "🌐 Service URL: $SERVICE_URL/render"
echo ""
echo "📝 Next steps:"
echo ""
echo "1. Verify deployment:"
echo "   curl $SERVICE_URL/health"
echo ""
echo "2. Test render endpoint:"
echo "   curl -X POST $SERVICE_URL/render \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"manifest\":{\"image\":[\"data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==\"],\"audio\":[null],\"transcript\":[\"Test\"]}}'"
echo ""
echo "3. Set Vercel environment variable:"
echo "   RENDER_SERVICE_URL=$SERVICE_URL/render"
echo ""
echo "4. (Optional) Configure YouTube OAuth:"
echo "   - Create secrets in Cloud Secret Manager"
echo "   - Add --set-secrets flag to deploy command"
echo ""
echo "🎉 Done!"

