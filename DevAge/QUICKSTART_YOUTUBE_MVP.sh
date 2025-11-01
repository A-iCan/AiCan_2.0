#!/bin/bash
# QUICKSTART: YouTube Monetization MVP
# Run this after setting up YouTube OAuth credentials

set -e

echo "🚀 AiCan YouTube Monetization MVP - Quick Start"
echo ""

# Check prerequisites
if [ -z "$YT_CLIENT_ID" ] || [ -z "$YT_CLIENT_SECRET" ] || [ -z "$YT_REFRESH_TOKEN" ]; then
  echo "❌ Missing YouTube credentials!"
  echo ""
  echo "Please set:"
  echo "  export YT_CLIENT_ID='your_client_id'"
  echo "  export YT_CLIENT_SECRET='your_client_secret'"
  echo "  export YT_REFRESH_TOKEN='your_refresh_token'"
  echo ""
  echo "See YOUTUBE_MONETIZATION_DEPLOY.md for OAuth setup instructions."
  exit 1
fi

PROJECT_ID="${1:-aican-render}"
REGION="${2:-us-central1}"

echo "✅ YouTube credentials found"
echo ""

# Step 1: Deploy render service
echo "📦 Step 1/5: Deploying render service to Cloud Run..."
cd /Users/nguythe/DevAge/render-service

# Create secrets
gcloud secrets create youtube-client-id --data-file=- <<< "$YT_CLIENT_ID" 2>/dev/null || \
  gcloud secrets versions add youtube-client-id --data-file=- <<< "$YT_CLIENT_ID"

gcloud secrets create youtube-client-secret --data-file=- <<< "$YT_CLIENT_SECRET" 2>/dev/null || \
  gcloud secrets versions add youtube-client-secret --data-file=- <<< "$YT_CLIENT_SECRET"

gcloud secrets create youtube-refresh-token --data-file=- <<< "$YT_REFRESH_TOKEN" 2>/dev/null || \
  gcloud secrets versions add youtube-refresh-token --data-file=- <<< "$YT_REFRESH_TOKEN"

# Deploy
./deploy.sh "$PROJECT_ID" "$REGION"

# Get service URL
RENDER_URL=$(gcloud run services describe aican-render --region "$REGION" --project "$PROJECT_ID" --format 'value(status.url)')
echo ""
echo "✅ Render service deployed: $RENDER_URL"
echo ""

# Step 2: Test health endpoint
echo "🏥 Step 2/5: Testing render service health..."
HEALTH_RESPONSE=$(curl -s "$RENDER_URL/health")
echo "$HEALTH_RESPONSE" | jq .

if echo "$HEALTH_RESPONSE" | jq -e '.ok' > /dev/null; then
  echo "✅ Health check passed"
else
  echo "❌ Health check failed"
  exit 1
fi
echo ""

# Step 3: Configure Vercel (manual step - print instructions)
echo "⚙️  Step 3/5: Configure Vercel environment variables"
echo ""
echo "Run these commands in your Vercel project:"
echo ""
echo "  cd /Users/nguythe/DevAge/projects/AiCan_Read"
echo "  vercel env add RENDER_SERVICE_URL"
echo "  # Paste: $RENDER_URL/render"
echo ""
echo "  vercel env add YT_CLIENT_ID"
echo "  vercel env add YT_CLIENT_SECRET"
echo "  vercel env add YT_REFRESH_TOKEN"
echo ""
read -p "Press Enter after configuring Vercel env vars..."
echo ""

# Step 4: Run smoke test
echo "🧪 Step 4/5: Running smoke test..."
cd /Users/nguythe/DevAge/projects/AiCan_Read

export RENDER_SERVICE_URL="$RENDER_URL/render"
npx tsx scripts/smoke-test-pipeline.ts

if [ $? -eq 0 ]; then
  echo "✅ Smoke test passed"
else
  echo "❌ Smoke test failed"
  exit 1
fi
echo ""

# Step 5: Publish batch (optional)
echo "🎬 Step 5/5: Ready to publish 10-video batch"
echo ""
read -p "Publish 10 videos now? (y/N): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
  npx tsx scripts/batch-publish-10.ts
  
  if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Batch published successfully!"
    echo ""
    echo "📊 Next steps:"
    echo "  1. Wait 24-48h for YouTube analytics"
    echo "  2. Run: npx tsx scripts/reward-bandit.ts"
    echo "  3. Monitor CTR/RPM improvements"
  else
    echo "❌ Batch publish failed"
    exit 1
  fi
else
  echo ""
  echo "⏭️  Skipped batch publish"
  echo ""
  echo "To publish later, run:"
  echo "  cd /Users/nguythe/DevAge/projects/AiCan_Read"
  echo "  npx tsx scripts/batch-publish-10.ts"
fi

echo ""
echo "🎉 QUICKSTART COMPLETE!"
echo ""
echo "📈 Render service: $RENDER_URL"
echo "📁 Logs: /Users/nguythe/DevAge/outcome_locks/"
echo "📚 Full guide: /Users/nguythe/DevAge/YOUTUBE_MONETIZATION_DEPLOY.md"
echo ""

