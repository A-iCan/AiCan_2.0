#!/bin/bash
###############################################################################
# BATCH EXTRACTION SCRIPT
# Autonomous extraction of multiple URLs with progress tracking
# Per CC2's delegation for statistical validation
###############################################################################

set -e

OUTPUT_BASE="/Users/nguythe/aican-backend/extractions"
BACKEND_URL="http://localhost:4820/api/extract"
RESULTS_LOG="./batch-results.log"
URLS_FILE="./urls-to-test.txt"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 BATCH EXTRACTION SCRIPT"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check backend health
echo "Checking backend..."
HEALTH=$(curl -s http://localhost:4820/api/health | jq -r '.status' 2>/dev/null)

if [ "$HEALTH" != "ok" ]; then
  echo "❌ Backend not healthy"
  echo "Start backend: cd ~/aican-backend && node extraction-server.mjs &"
  exit 1
fi

echo "✅ Backend healthy"
echo ""

# Check for URLs file
if [ ! -f "$URLS_FILE" ]; then
  echo "Creating URLs file template..."
  cat <<'URLEOF' > "$URLS_FILE"
# Add Gemini /share/ URLs here (one per line)
# Lines starting with # are ignored
#
# Example:
# https://gemini.google.com/share/abc123
# https://gemini.google.com/share/def456
#
# Add 73 URLs for statistical validation

https://gemini.google.com/share/b3c73940a8ed
https://gemini.google.com/share/9e5d8366c7f8
URLEOF
  
  echo "✅ Created $URLS_FILE"
  echo ""
  echo "Add 71 more URLs, then run this script again."
  exit 0
fi

# Read URLs (skip comments and blank lines)
URLS=$(grep -v '^#' "$URLS_FILE" | grep -v '^$' || true)
URL_COUNT=$(echo "$URLS" | grep -c . || echo 0)

echo "URLs to test: $URL_COUNT"
echo ""

if [ "$URL_COUNT" -lt 73 ]; then
  echo "⚠️  Only $URL_COUNT URLs (need 73 for statistical validation)"
  echo "Add $((73 - URL_COUNT)) more URLs to $URLS_FILE"
  echo ""
fi

# Test each URL
COUNTER=0
SUCCESS=0
FAILED=0

echo "Starting batch extraction..."
echo "" > "$RESULTS_LOG"

while IFS= read -r url; do
  if [ -z "$url" ]; then continue; fi
  
  COUNTER=$((COUNTER + 1))
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "Test $COUNTER/$URL_COUNT"
  echo "URL: $url"
  
  START_TIME=$(date +%s)
  
  # Call backend
  RESPONSE=$(curl -s -X POST "$BACKEND_URL" \
    -H "Content-Type: application/json" \
    -d "{\"url\":\"$url\"}" \
    -w "\nHTTP_STATUS:%{http_code}")
  
  HTTP_STATUS=$(echo "$RESPONSE" | grep "HTTP_STATUS" | cut -d: -f2)
  JSON_RESPONSE=$(echo "$RESPONSE" | grep -v "HTTP_STATUS")
  
  END_TIME=$(date +%s)
  DURATION=$((END_TIME - START_TIME))
  
  # Parse result
  if [ "$HTTP_STATUS" = "200" ]; then
    IMAGES=$(echo "$JSON_RESPONSE" | jq -r '.stats.images' 2>/dev/null || echo 0)
    AUDIO=$(echo "$JSON_RESPONSE" | jq -r '.stats.audio' 2>/dev/null || echo 0)
    TEXT=$(echo "$JSON_RESPONSE" | jq -r '.stats.textExtracted' 2>/dev/null || echo 0)
    
    SUCCESS=$((SUCCESS + 1))
    echo "  ✅ SUCCESS"
    echo "     Images: $IMAGES, Audio: $AUDIO, Text: $TEXT"
    echo "     Time: ${DURATION}s"
    
    echo "$COUNTER,$url,SUCCESS,$IMAGES,$AUDIO,$TEXT,$DURATION" >> "$RESULTS_LOG"
  else
    FAILED=$((FAILED + 1))
    ERROR=$(echo "$JSON_RESPONSE" | jq -r '.error' 2>/dev/null || echo "Unknown error")
    echo "  ❌ FAILED: $ERROR"
    
    echo "$COUNTER,$url,FAILED,0,0,0,$DURATION,\"$ERROR\"" >> "$RESULTS_LOG"
  fi
  
  # Progress
  SUCCESS_RATE=$(echo "scale=1; $SUCCESS * 100 / $COUNTER" | bc)
  echo "  Progress: $SUCCESS/$COUNTER success ($SUCCESS_RATE%)"
  
  # Wait between tests
  sleep 2
  
done <<< "$URLS"

# Final summary
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 BATCH EXTRACTION COMPLETE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Total: $COUNTER tests"
echo "Success: $SUCCESS"
echo "Failed: $FAILED"

if [ "$COUNTER" -gt 0 ]; then
  FINAL_RATE=$(echo "scale=1; $SUCCESS * 100 / $COUNTER" | bc)
  echo "Success Rate: $FINAL_RATE%"
  echo ""
  
  if (( $(echo "$FINAL_RATE >= 95.0" | bc -l) )); then
    echo "✅ TARGET MET (≥95% success)"
    echo "   Statistical validation achieved!"
    echo "   Automation approved!"
  else
    echo "⚠️  TARGET NOT MET (< 95% success)"
    echo "   Need to investigate failures"
    echo "   Automation not yet approved"
  fi
else
  echo "❌ No tests run"
fi

echo ""
echo "Results saved to: $RESULTS_LOG"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

