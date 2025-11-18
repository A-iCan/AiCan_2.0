#!/bin/bash
# Fix Cloud Run API 404/503 Errors
# Addresses gunicorn/uvicorn mismatch and ensures correct deployment

set -e

PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-aican-api}"

echo "🔧 Fixing Cloud Run API Deployment: ${SERVICE_NAME}"
echo "   Project: ${PROJECT_ID}"
echo "   Region: ${REGION}"
echo ""

# Step 1: Verify Dockerfile is correct
echo "📋 Step 1: Verifying Dockerfile configuration..."
if [ ! -f "aican/api/Dockerfile" ]; then
    echo "❌ ERROR: aican/api/Dockerfile not found!"
    exit 1
fi

if ! grep -q "uvicorn.*aican.api.app:app" aican/api/Dockerfile; then
    echo "❌ ERROR: Dockerfile doesn't use uvicorn with aican.api.app:app"
    exit 1
fi
echo "✅ Dockerfile correctly configured"

# Step 2: Verify requirements.txt has all dependencies
echo ""
echo "📋 Step 2: Verifying dependencies..."
if [ ! -f "aican/api/requirements.txt" ]; then
    echo "❌ ERROR: aican/api/requirements.txt not found!"
    exit 1
fi

REQUIRED_DEPS=("fastapi" "uvicorn" "APScheduler" "pydantic")
for dep in "${REQUIRED_DEPS[@]}"; do
    if ! grep -qi "$dep" aican/api/requirements.txt; then
        echo "⚠️  WARNING: $dep not found in requirements.txt"
    fi
done
echo "✅ Dependencies verified"

# Step 3: Build and test locally
echo ""
echo "📋 Step 3: Building Docker image locally..."
docker build -t aican-api:test -f aican/api/Dockerfile . || {
    echo "❌ ERROR: Docker build failed!"
    exit 1
}
echo "✅ Docker image built successfully"

# Step 4: Test container locally
echo ""
echo "📋 Step 4: Testing container locally..."
CONTAINER_ID=$(docker run -d --rm -p 8001:8000 aican-api:test)
sleep 3

if curl -sf http://localhost:8001/health > /dev/null; then
    echo "✅ Container health check passed"
    HEALTH_RESPONSE=$(curl -s http://localhost:8001/health)
    echo "   Response: $HEALTH_RESPONSE"
else
    echo "❌ ERROR: Container health check failed!"
    docker logs "$CONTAINER_ID"
    docker stop "$CONTAINER_ID" > /dev/null 2>&1
    exit 1
fi

docker stop "$CONTAINER_ID" > /dev/null 2>&1
echo "✅ Local container test passed"

# Step 5: Check Cloud Run service configuration
echo ""
echo "📋 Step 5: Checking Cloud Run service configuration..."
if command -v gcloud > /dev/null 2>&1; then
    echo "   Checking service details..."
    gcloud run services describe "$SERVICE_NAME" \
        --project="$PROJECT_ID" \
        --region="$REGION" \
        --format="value(spec.template.spec.containers[0].image)" > /tmp/current_image.txt 2>&1 || {
        echo "⚠️  WARNING: Could not fetch service details (may need auth)"
        echo "   Run: gcloud auth login"
    }
    
    if [ -f /tmp/current_image.txt ] && [ -s /tmp/current_image.txt ]; then
        CURRENT_IMAGE=$(cat /tmp/current_image.txt)
        echo "   Current image: $CURRENT_IMAGE"
    fi
    
    echo ""
    echo "   Checking recent logs for errors..."
    gcloud run services logs read "$SERVICE_NAME" \
        --project="$PROJECT_ID" \
        --region="$REGION" \
        --limit=20 2>&1 | grep -i "error\|gunicorn\|uvicorn\|import" | head -5 || {
        echo "   (No recent errors found or logs unavailable)"
    }
else
    echo "⚠️  WARNING: gcloud CLI not found - skipping Cloud Run checks"
fi

# Step 6: Create deployment instructions
echo ""
echo "✅ All local checks passed!"
echo ""
echo "🚀 Deployment Instructions:"
echo ""
echo "Option 1: Deploy using Cloud Build (Recommended)"
echo "  1. Ensure you have a cloudbuild.yaml that uses aican/api/Dockerfile"
echo "  2. Run: gcloud builds submit --config=cloudbuild.yaml"
echo ""
echo "Option 2: Deploy directly to Cloud Run"
echo "  1. Build and push image:"
echo "     gcloud builds submit --tag gcr.io/${PROJECT_ID}/${SERVICE_NAME}:latest"
echo ""
echo "  2. Deploy to Cloud Run:"
echo "     gcloud run deploy ${SERVICE_NAME} \\"
echo "       --image gcr.io/${PROJECT_ID}/${SERVICE_NAME}:latest \\"
echo "       --platform managed \\"
echo "       --region ${REGION} \\"
echo "       --project ${PROJECT_ID} \\"
echo "       --allow-unauthenticated \\"
echo "       --port 8000"
echo ""
echo "Option 3: Fix existing service (if gunicorn issue)"
echo "  1. Check service config:"
echo "     gcloud run services describe ${SERVICE_NAME} --project=${PROJECT_ID} --region=${REGION}"
echo ""
echo "  2. If CMD is overridden, update service:"
echo "     gcloud run services update ${SERVICE_NAME} \\"
echo "       --project=${PROJECT_ID} \\"
echo "       --region=${REGION} \\"
echo "       --clear-env-vars \\"
echo "       --update-env-vars PYTHONPATH=/app"
echo ""
echo "  3. Rebuild and redeploy with correct image"
echo ""
echo "🔍 Verification:"
echo "  After deployment, test:"
echo "    curl https://${SERVICE_NAME}-*.run.app/health"
echo "    curl https://${SERVICE_NAME}-*.run.app/api/webhooks/gumroad -X POST -H 'Content-Type: application/json' -d '{}'"
echo ""

