#!/usr/bin/env bash
# Manual GCP Cloud Run deployment for S² Dashboard
# Student account optimized deployment script

set -euo pipefail

echo "🚀 S² Dashboard - Google Cloud Run Deployment"
echo "=============================================="
echo

# Check prerequisites
echo "📋 Checking prerequisites..."
if ! command -v gcloud >/dev/null 2>&1; then
    echo "❌ Google Cloud CLI not found"
    echo "   Install: brew install --cask google-cloud-sdk"
    exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
    echo "❌ Docker not found"
    echo "   Install: brew install --cask docker"
    exit 1
fi

echo "✅ Prerequisites verified"
echo

# Get or set project ID
if [[ -z "${GCP_PROJECT_ID:-}" ]]; then
    echo "📝 Enter your GCP Project ID:"
    read -r GCP_PROJECT_ID
    export GCP_PROJECT_ID
fi

echo "🎯 Using project: $GCP_PROJECT_ID"

# Authenticate if needed
echo "🔐 Checking authentication..."
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q "@"; then
    echo "🔓 Authentication required..."
    gcloud auth login
fi

# Set project
gcloud config set project "$GCP_PROJECT_ID"

# Enable required APIs
echo "⚙️ Enabling required APIs..."
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable containerregistry.googleapis.com

# Pre-deployment health check
echo "🏥 Running pre-deployment health check..."
if ! ./bin/devapp health check >/dev/null 2>&1; then
    echo "❌ Local services are not healthy"
    echo "   Run: ./bin/devapp start && ./bin/devapp health check"
    exit 1
fi
echo "✅ Local services healthy"

# Build and deploy
echo "🏗️ Building and deploying to Cloud Run..."
gcloud builds submit \
    --config=cloudbuild-s2.yaml \
    --substitutions=SHORT_SHA="$(date +%s)" \
    .

# Get service URL
echo "🌐 Getting service URL..."
SERVICE_URL=$(gcloud run services describe s2-dashboard \
    --platform=managed \
    --region=us-central1 \
    --format="value(status.url)")

echo
echo "🎉 DEPLOYMENT SUCCESSFUL!"
echo "========================"
echo "🌐 Service URL: $SERVICE_URL"
echo "📊 Health Check: $SERVICE_URL/health"
echo "📈 Metrics: $SERVICE_URL/metrics"
echo "🔧 Management: https://console.cloud.google.com/run/detail/us-central1/s2-dashboard"
echo

# Verify deployment
echo "🧪 Verifying deployment..."
sleep 5

if curl -sf "$SERVICE_URL/health" >/dev/null; then
    echo "✅ Cloud deployment health check PASSED"
    echo "🚀 S² Dashboard is live on Google Cloud Run!"
    
    # Show golden signals
    echo
    echo "📊 Golden Signals:"
    curl -s "$SERVICE_URL/health" | jq -r '.golden_signals | to_entries[] | "  \(.key): \(.value)"'
    
else
    echo "❌ Health check failed"
    echo "🔍 Check logs: gcloud run services logs read s2-dashboard --region=us-central1"
    exit 1
fi

echo
echo "💡 Next steps:"
echo "  • Monitor: https://console.cloud.google.com/monitoring"
echo "  • Logs: gcloud run services logs read s2-dashboard --region=us-central1"
echo "  • Scale: gcloud run services update s2-dashboard --max-instances=10"
echo "  • Custom domain: https://console.cloud.google.com/run/domains"