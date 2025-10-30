#!/bin/bash
# Deploy Render Service to CURRENT project (gen-lang-client-0749691400)
# Alternative deployment path after permission issue with aican-render

set -e

echo "🚀 Deploy Render Service to Current Project"
echo "============================================"
echo ""

# Get current project
CURRENT_PROJECT=$(gcloud config get-value project 2>/dev/null || echo "NOT_SET")
echo "Current project: $CURRENT_PROJECT"
echo ""

if [ "$CURRENT_PROJECT" == "NOT_SET" ]; then
  echo "❌ Error: No gcloud project configured"
  echo "   Run: gcloud config set project YOUR_PROJECT_ID"
  exit 1
fi

# Check authentication
echo "🔐 Checking authentication..."
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" &>/dev/null; then
  echo "❌ Error: Not authenticated"
  echo "   Run: gcloud auth login"
  exit 1
fi

ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)")
echo "✅ Authenticated as: $ACTIVE_ACCOUNT"
echo ""

# Check render-service directory
if [ ! -d "render-service" ]; then
  echo "❌ Error: render-service directory not found"
  echo "   Run from DevAge root directory"
  exit 1
fi

# Show what will be deployed
echo "📦 What will be deployed:"
echo "  - Data URI support for images/audio"
echo "  - Null audio handling"
echo "  - 10MB maxBuffer for ffmpeg"
echo "  - Branch: fix/intake-path-bus-outbox"
echo "  - Commit: 2d7b36b5a8"
echo "  - Project: $CURRENT_PROJECT"
echo ""

read -p "🚀 Deploy to $CURRENT_PROJECT? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
  echo "❌ Aborted"
  exit 0
fi

echo ""
echo "🚀 Deploying to Cloud Run..."
echo "   Service: aican-render"
echo "   Region: us-central1"
echo "   Project: $CURRENT_PROJECT"
echo ""

cd render-service

# Deploy without secrets (they don't exist yet)
gcloud run deploy aican-render \
  --source . \
  --platform managed \
  --region us-central1 \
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
  exit 1
}

cd ..

# Get service URL
SERVICE_URL=$(gcloud run services describe aican-render \
  --region us-central1 \
  --project $CURRENT_PROJECT \
  --format 'value(status.url)' 2>/dev/null || echo "UNKNOWN")

echo ""
echo "✅ Deployment complete!"
echo ""
echo "🌐 Service URL: $SERVICE_URL/render"
echo ""
echo "📝 Next steps:"
echo ""
echo "1. Test health endpoint:"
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
echo "4. Test from Next.js app:"
echo "   curl http://localhost:3001/api/pipeline -X POST -H 'Content-Type: application/json' -d '{\"manifest\":{\"image\":[\"data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==\"],\"audio\":[null],\"transcript\":[\"Test\"]}}'"
echo ""
echo "🎉 Done!"

