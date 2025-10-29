#!/bin/bash
# Deploy render service to Google Cloud Run
# Usage: ./deploy.sh [PROJECT_ID] [REGION]

set -e

PROJECT_ID="${1:-aican-render}"
REGION="${2:-us-central1}"
SERVICE_NAME="aican-render"

echo "🚀 Deploying AiCan Render Service to Cloud Run..."
echo "   Project: $PROJECT_ID"
echo "   Region: $REGION"
echo "   Service: $SERVICE_NAME"

# Build and deploy
gcloud run deploy "$SERVICE_NAME" \
  --source . \
  --platform managed \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 600s \
  --concurrency 4 \
  --min-instances 0 \
  --max-instances 10 \
  --set-env-vars "NODE_ENV=production,YT_OFF=false" \
  --set-secrets "YT_CLIENT_ID=youtube-client-id:latest,YT_CLIENT_SECRET=youtube-client-secret:latest,YT_REFRESH_TOKEN=youtube-refresh-token:latest"

# Get the service URL
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --region "$REGION" --project "$PROJECT_ID" --format 'value(status.url)')

echo "✅ Deployment complete!"
echo "🌐 Service URL: $SERVICE_URL"
echo ""
echo "📝 Next steps:"
echo "1. Set Vercel env var: RENDER_SERVICE_URL=$SERVICE_URL/render"
echo "2. Test health: curl $SERVICE_URL/health"
echo "3. Run smoke test with 13-slide manifest"

