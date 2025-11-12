#!/bin/bash
# H12: Cloud Run Deployment Validation
# Comprehensive checks for render service deployment

set -e

SERVICE_NAME="${1:-aican-render}"
REGION="${2:-us-central1}"
PROJECT_ID="${3:-$(gcloud config get project 2>/dev/null)}"

echo "🔍 H12: Cloud Run Deployment Validation"
echo "========================================="
echo ""
echo "Service: $SERVICE_NAME"
echo "Region: $REGION"
echo "Project: $PROJECT_ID"
echo ""

SCORE=0
MAX_SCORE=10
ISSUES=()

# Check 1: Service exists
echo "1️⃣ Checking if service exists..."
if gcloud run services describe "$SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" &>/dev/null; then
  echo "   ✅ Service exists"
  SCORE=$((SCORE + 1))
else
  echo "   ❌ Service not found"
  ISSUES+=("service_not_found")
fi

# Check 2: Service is deployed
echo ""
echo "2️⃣ Checking deployment status..."
STATUS=$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" --format="value(status.conditions[0].status)" 2>/dev/null || echo "Unknown")

if [ "$STATUS" = "True" ]; then
  echo "   ✅ Service is ready"
  SCORE=$((SCORE + 1))
else
  echo "   ❌ Service not ready (status: $STATUS)"
  ISSUES+=("service_not_ready")
fi

# Check 3: Get service URL
echo ""
echo "3️⃣ Getting service URL..."
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" --format="value(status.url)" 2>/dev/null || echo "")

if [ -n "$SERVICE_URL" ]; then
  echo "   ✅ URL: $SERVICE_URL"
  SCORE=$((SCORE + 1))
else
  echo "   ❌ No URL available"
  ISSUES+=("no_url")
fi

# Check 4: Health endpoint
echo ""
echo "4️⃣ Testing health endpoint..."
if [ -n "$SERVICE_URL" ]; then
  HEALTH_RESPONSE=$(curl -s -w "\n%{http_code}" "$SERVICE_URL/health" || echo -e "\n000")
  HTTP_CODE=$(echo "$HEALTH_RESPONSE" | tail -1)
  BODY=$(echo "$HEALTH_RESPONSE" | head -1)
  
  if [ "$HTTP_CODE" = "200" ]; then
    echo "   ✅ Health check passed (HTTP 200)"
    echo "   Response: $BODY"
    SCORE=$((SCORE + 2))
  else
    echo "   ❌ Health check failed (HTTP $HTTP_CODE)"
    ISSUES+=("health_check_failed")
  fi
else
  echo "   ⏭️ Skipped (no URL)"
fi

# Check 5: Test minimal render
echo ""
echo "5️⃣ Testing /render endpoint..."
if [ -n "$SERVICE_URL" ]; then
  TEST_MANIFEST='{"manifest":{"version":"1.0","title":"Test","image":["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0icmVkIi8+PC9zdmc+"],"audio":["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],"transcript":["Test"]}}'
  
  RENDER_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$SERVICE_URL/render" \
    -H "Content-Type: application/json" \
    -d "$TEST_MANIFEST" || echo -e "\n000")
  
  RENDER_CODE=$(echo "$RENDER_RESPONSE" | tail -1)
  RENDER_BODY=$(echo "$RENDER_RESPONSE" | head -1)
  
  if [ "$RENDER_CODE" = "200" ]; then
    echo "   ✅ Render endpoint works (HTTP 200)"
    SCORE=$((SCORE + 2))
    
    # Check if response has videoId or renderTimeS
    if echo "$RENDER_BODY" | jq -e '.ok' &>/dev/null; then
      echo "   ✅ Render succeeded"
      SCORE=$((SCORE + 1))
    fi
  else
    echo "   ❌ Render endpoint failed (HTTP $RENDER_CODE)"
    echo "   Error: $RENDER_BODY"
    ISSUES+=("render_failed")
  fi
else
  echo "   ⏭️ Skipped (no URL)"
fi

# Check 6: Resource configuration
echo ""
echo "6️⃣ Checking resource configuration..."
MEMORY=$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" --format="value(spec.template.spec.containers[0].resources.limits.memory)" 2>/dev/null || echo "")
TIMEOUT=$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --project="$PROJECT_ID" --format="value(spec.template.spec.timeoutSeconds)" 2>/dev/null || echo "")

if [ -n "$MEMORY" ]; then
  echo "   Memory: $MEMORY"
  if [[ "$MEMORY" =~ ^[0-9]+Gi$ ]] && [ "${MEMORY%Gi}" -ge 2 ]; then
    echo "   ✅ Memory ≥ 2Gi"
    SCORE=$((SCORE + 1))
  else
    echo "   ⚠️ Memory < 2Gi (may cause OOM for large renders)"
  fi
fi

if [ -n "$TIMEOUT" ]; then
  echo "   Timeout: ${TIMEOUT}s"
  if [ "$TIMEOUT" -ge 600 ]; then
    echo "   ✅ Timeout ≥ 600s"
    SCORE=$((SCORE + 1))
  else
    echo "   ⚠️ Timeout < 600s (may fail for large videos)"
  fi
fi

# Check 7: Secrets configured
echo ""
echo "7️⃣ Checking secrets..."
if gcloud secrets list --project="$PROJECT_ID" 2>/dev/null | grep -q youtube; then
  echo "   ✅ YouTube secrets found"
  SCORE=$((SCORE + 1))
else
  echo "   ⚠️ YouTube secrets not found (videos will skip upload)"
  ISSUES+=("no_youtube_secrets")
fi

# Summary
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 VALIDATION SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Score: $SCORE / $MAX_SCORE"
echo ""

if [ $SCORE -ge 8 ]; then
  echo "✅ READY FOR PRODUCTION ($SCORE/10)"
  echo ""
  echo "Service URL: $SERVICE_URL"
  echo ""
  echo "📝 Set this in Vercel:"
  echo "  RENDER_SERVICE_URL=$SERVICE_URL/render"
  exit 0
elif [ $SCORE -ge 5 ]; then
  echo "⚠️ READY FOR ALPHA TESTING ($SCORE/10)"
  echo ""
  echo "Issues found:"
  for issue in "${ISSUES[@]}"; do
    echo "  • $issue"
  done
  echo ""
  echo "Can proceed with testing but may encounter issues"
  exit 0
else
  echo "❌ NOT READY ($SCORE/10)"
  echo ""
  echo "Critical issues:"
  for issue in "${ISSUES[@]}"; do
    echo "  • $issue"
  done
  echo ""
  echo "Fix issues before proceeding"
  exit 1
fi

