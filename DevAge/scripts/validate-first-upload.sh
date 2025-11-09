#!/bin/bash
# H24: First Upload End-to-End Validation Script
# Complete validation of YouTube MVP pipeline

set -e

echo "🎬 H24: First Upload Validation - End-to-End Test"
echo "===================================================="
echo ""

RENDER_SERVICE_URL="${1:-${RENDER_SERVICE_URL}}"
VERCEL_APP_URL="${2:-${VERCEL_APP_URL}}"

if [ -z "$RENDER_SERVICE_URL" ]; then
  echo "Usage: $0 RENDER_SERVICE_URL [VERCEL_APP_URL]"
  echo ""
  echo "Example:"
  echo "  $0 https://aican-render-xxxxx.run.app https://aican-read.vercel.app"
  echo ""
  exit 1
fi

SCORE=0
MAX_SCORE=10
ISSUES=()

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1: Validate Render Service Health"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

HEALTH_RESPONSE=$(curl -s -w "\n%{http_code}" "$RENDER_SERVICE_URL/health" 2>/dev/null || echo -e "\n000")
HEALTH_CODE=$(echo "$HEALTH_RESPONSE" | tail -1)
HEALTH_BODY=$(echo "$HEALTH_RESPONSE" | head -1)

if [ "$HEALTH_CODE" = "200" ]; then
  echo "✅ Health check passed"
  echo "   Response: $HEALTH_BODY"
  SCORE=$((SCORE + 2))
else
  echo "❌ Health check failed (HTTP $HEALTH_CODE)"
  ISSUES+=("health_check_failed")
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2: Validate P0 Gate (Audio/Image Parity)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Test manifest with MISMATCHED counts (should fail P0)
BAD_MANIFEST='{"manifest":{"version":"1.0","title":"P0 Test","image":["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PC9zdmc+","data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PC9zdmc+"],"audio":["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],"transcript":["a","b"]}}'

P0_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$RENDER_SERVICE_URL/render" \
  -H "Content-Type: application/json" \
  -d "$BAD_MANIFEST" 2>/dev/null || echo -e "\n000")

P0_CODE=$(echo "$P0_RESPONSE" | tail -1)
P0_BODY=$(echo "$P0_RESPONSE" | head -1)

if [ "$P0_CODE" = "400" ] && echo "$P0_BODY" | grep -q "P0 gate"; then
  echo "✅ P0 gate correctly rejects mismatched audio/image counts"
  SCORE=$((SCORE + 2))
else
  echo "❌ P0 gate failed to reject bad manifest (HTTP $P0_CODE)"
  echo "   Response: $P0_BODY"
  ISSUES+=("p0_gate_not_working")
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3: Validate Successful Render (3-slide test)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

GOOD_MANIFEST='{"manifest":{"version":"1.0","title":"Validation Test","image":["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0iIzQyODVGNCIvPjwvc3ZnPg==","data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0iIzM0QTg1MyIvPjwvc3ZnPg==","data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3QgZmlsbD0iI0VBNDMzNSIvPjwvc3ZnPg=="],"audio":["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=","data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=","data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],"transcript":["Slide 1","Slide 2","Slide 3"]}}'

RENDER_RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$RENDER_SERVICE_URL/render" \
  -H "Content-Type: application/json" \
  -d "$GOOD_MANIFEST" 2>/dev/null || echo -e "\n000")

RENDER_CODE=$(echo "$RENDER_RESPONSE" | tail -1)
RENDER_BODY=$(echo "$RENDER_RESPONSE" | head -1)

if [ "$RENDER_CODE" = "200" ]; then
  echo "✅ Render succeeded (HTTP 200)"
  
  # Validate response structure
  if echo "$RENDER_BODY" | jq -e '.ok' &>/dev/null; then
    echo "✅ Response has 'ok' field"
    SCORE=$((SCORE + 1))
    
    RENDER_TIME=$(echo "$RENDER_BODY" | jq -r '.renderTimeS')
    SLIDES=$(echo "$RENDER_BODY" | jq -r '.slides')
    VIDEO_ID=$(echo "$RENDER_BODY" | jq -r '.videoId // "null"')
    
    echo "   Render time: ${RENDER_TIME}s"
    echo "   Slides: $SLIDES"
    echo "   VideoId: $VIDEO_ID"
    
    if [ "$SLIDES" = "3" ]; then
      echo "✅ Correct slide count"
      SCORE=$((SCORE + 1))
    fi
    
    # P2 gate: render time reasonable
    if [ -n "$RENDER_TIME" ] && (( $(echo "$RENDER_TIME < 30" | bc -l) )); then
      echo "✅ Render time acceptable (${RENDER_TIME}s < 30s for 3 slides)"
      SCORE=$((SCORE + 1))
    fi
  fi
else
  echo "❌ Render failed (HTTP $RENDER_CODE)"
  echo "   Error: $RENDER_BODY"
  ISSUES+=("render_failed")
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 4: Validate Vercel API Orchestrator (if provided)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -n "$VERCEL_APP_URL" ]; then
  VERCEL_RESPONSE=$(curl -s -w "\n%{http_code}" "$VERCEL_APP_URL" 2>/dev/null || echo -e "\n000")
  VERCEL_CODE=$(echo "$VERCEL_RESPONSE" | tail -1)
  
  if [ "$VERCEL_CODE" = "200" ]; then
    echo "✅ Vercel app responding"
    SCORE=$((SCORE + 1))
  else
    echo "⚠️ Vercel app not responding (HTTP $VERCEL_CODE)"
    ISSUES+=("vercel_not_responding")
  fi
else
  echo "⏭️ Skipped (no Vercel URL provided)"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 5: Validate Feature Flags"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -f "/Users/nguythe/DevAge/projects/AiCan_Read/lib/feature-flags.ts" ]; then
  echo "✅ Feature flag system exists"
  SCORE=$((SCORE + 1))
  
  # Check for alpha preset
  if grep -q "ALPHA_FLAGS" "/Users/nguythe/DevAge/projects/AiCan_Read/lib/feature-flags.ts"; then
    echo "✅ Alpha preset configured"
    SCORE=$((SCORE + 1))
  fi
else
  echo "⚠️ Feature flag system not found"
  ISSUES+=("no_feature_flags")
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 6: Validate Monitoring Dashboard"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -f "/Users/nguythe/DevAge/projects/AiCan_Read/lib/monitoring-dashboard.ts" ]; then
  echo "✅ Monitoring dashboard exists"
  SCORE=$((SCORE + 1))
else
  echo "⚠️ Monitoring dashboard not found"
  ISSUES+=("no_monitoring")
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 VALIDATION SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Score: $SCORE / $MAX_SCORE"
echo ""

if [ ${#ISSUES[@]} -gt 0 ]; then
  echo "⚠️ Issues Found:"
  for issue in "${ISSUES[@]}"; do
    echo "  • $issue"
  done
  echo ""
fi

if [ $SCORE -ge 9 ]; then
  echo "✅ READY FOR FIRST UPLOAD ($SCORE/10)"
  echo ""
  echo "Next steps:"
  echo "  1. Set YouTube OAuth envs:"
  echo "     /Users/nguythe/DevAge/scripts/setup-youtube-envs.sh"
  echo ""
  echo "  2. Deploy Vercel:"
  echo "     cd /Users/nguythe/DevAge/projects/AiCan_Read"
  echo "     vercel deploy --prod"
  echo ""
  echo "  3. First upload:"
  echo "     npx tsx scripts/smoke-test-pipeline.ts"
  echo ""
  exit 0
elif [ $SCORE -ge 6 ]; then
  echo "⚠️ ALPHA READY WITH WARNINGS ($SCORE/10)"
  echo ""
  echo "Can proceed but address issues first"
  exit 0
else
  echo "❌ NOT READY FOR UPLOAD ($SCORE/10)"
  echo ""
  echo "Critical issues must be fixed"
  exit 1
fi

