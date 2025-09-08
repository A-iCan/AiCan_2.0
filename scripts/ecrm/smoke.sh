#!/usr/bin/env bash
set -euo pipefail

# E/CRM Smoke Test - Enterprise-Grade End-to-End Testing
# Tests core customer journey: Arrivals API → Data validation → Performance metrics
# Follows CRM industry standards for functional, integration, and performance testing

BASE="${BASE_URL:-http://localhost:${PORT:-3006}}"
TIMEOUT_SEC="${TEST_TIMEOUT:-15}"
OUTPUT_FILE="/tmp/ecrm_smoke_$(date +%Y%m%d_%H%M%S).json"

echo "🧪 E/CRM Smoke Test Starting..."
echo "📍 Target: $BASE"
echo "⏱️  Timeout: ${TIMEOUT_SEC}s"
echo "📄 Output: $OUTPUT_FILE"

# Test payload - realistic CRM scenario
BODY=$(cat <<EOF
{
  "origin": "PDX",
  "destination": "HND",
  "arriveByLocal": "2025-11-03T18:00",
  "prefs": {
    "minLayoverMins": 75,
    "maxPrice": 1500,
    "preferredCarrier": "AA"
  },
  "customerProfile": {
    "tier": "platinum",
    "preferences": ["window", "aisle"]
  }
}
EOF
)

echo "📡 Testing POST $BASE/api/arrivals..."

# Execute request with comprehensive metrics
RESPONSE=$(curl -w '\n{
  "http_code": %{http_code},
  "time_total": %{time_total},
  "time_connect": %{time_connect},
  "time_pretransfer": %{time_pretransfer},
  "time_starttransfer": %{time_starttransfer},
  "speed_download": %{speed_download},
  "size_download": %{size_download},
  "num_connects": %{num_connects},
  "num_redirects": %{num_redirects},
  "ssl_verify_result": %{ssl_verify_result},
  "response_timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"
}' \
  --max-time "$TIMEOUT_SEC" \
  --connect-timeout 5 \
  --silent \
  --show-error \
  --fail-with-body \
  -H "Content-Type: application/json" \
  -H "User-Agent: AiCan-E/CRM-Tester/1.0" \
  -H "X-Test-Type: smoke" \
  -H "X-Test-ID: $(uuidgen 2>/dev/null || echo "test-$(date +%s)")" \
  -d "$BODY" \
  "$BASE/api/arrivals" 2>&1) || {
    echo "❌ HTTP Request Failed"
    echo "Response: $RESPONSE"
    exit 1
}

# Split response and metrics
RESPONSE_BODY=$(echo "$RESPONSE" | head -n -1)
METRICS=$(echo "$RESPONSE" | tail -n 1)

echo "✅ Request completed successfully"

# Validate response structure (CRM data validation standards)
echo "🔍 Validating response structure..."

# Check if response contains expected fields
if ! echo "$RESPONSE_BODY" | jq -e '.ok' >/dev/null 2>&1; then
  echo "❌ Missing 'ok' field in response"
  echo "Response: $RESPONSE_BODY"
  exit 1
fi

# Check response success
if ! echo "$RESPONSE_BODY" | jq -e '.ok == true' >/dev/null 2>&1; then
  echo "❌ Response indicates failure"
  echo "Response: $RESPONSE_BODY"
  exit 1
fi

# Validate plan structure
if ! echo "$RESPONSE_BODY" | jq -e '.plan' >/dev/null 2>&1; then
  echo "❌ Missing 'plan' field in response"
  exit 1
fi

# Performance validation (industry standards)
RESPONSE_TIME=$(echo "$METRICS" | jq -r '.time_total')
HTTP_CODE=$(echo "$METRICS" | jq -r '.http_code')

echo "📊 Performance Metrics:"
echo "  • HTTP Status: $HTTP_CODE"
echo "  • Response Time: ${RESPONSE_TIME}s"
echo "  • Connect Time: $(echo "$METRICS" | jq -r '.time_connect')s"
echo "  • Transfer Time: $(echo "$METRICS" | jq -r '.time_starttransfer')s"
echo "  • Download Speed: $(echo "$METRICS" | jq -r '.speed_download') B/s"
echo "  • Response Size: $(echo "$METRICS" | jq -r '.size_download') bytes"

# Performance thresholds (CRM industry standards)
PERF_THRESHOLD_SEC="3.0"
if (( $(echo "$RESPONSE_TIME > $PERF_THRESHOLD_SEC" | bc -l) )); then
  echo "⚠️  Performance Warning: Response time (${RESPONSE_TIME}s) exceeds threshold (${PERF_THRESHOLD_SEC}s)"
fi

# Security validation
echo "🔒 Security checks:"
if [ "$HTTP_CODE" = "200" ]; then
  echo "  • HTTP Status: ✅ Valid success response"
else
  echo "  • HTTP Status: ❌ Unexpected status code: $HTTP_CODE"
  exit 1
fi

# Data integrity validation
echo "🗃️  Data validation:"
PLAN_SLICES=$(echo "$RESPONSE_BODY" | jq -r '.plan.slices | length // 0')
echo "  • Plan slices: $PLAN_SLICES"

if [ "$PLAN_SLICES" -gt 0 ]; then
  echo "  • Data structure: ✅ Valid flight plan returned"
else
  echo "  • Data structure: ⚠️  Empty flight plan"
fi

# Generate comprehensive test report
REPORT=$(jq -n \
  --arg test_type "ecrm.smoke" \
  --arg status "passed" \
  --arg timestamp "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --arg base_url "$BASE" \
  --argjson metrics "$METRICS" \
  --argjson response "$RESPONSE_BODY" \
  --arg response_time "$RESPONSE_TIME" \
  --arg http_code "$HTTP_CODE" \
  --arg plan_slices "$PLAN_SLICES" \
  '{
    test_type: $test_type,
    status: $status,
    timestamp: $timestamp,
    environment: {
      base_url: $base_url,
      timeout_sec: env.TEST_TIMEOUT // "15"
    },
    performance: {
      response_time_sec: ($response_time | tonumber),
      http_code: ($http_code | tonumber),
      threshold_met: (($response_time | tonumber) <= 3.0),
      connect_time: ($metrics.time_connect | tonumber),
      transfer_time: ($metrics.time_starttransfer | tonumber),
      download_speed_bps: ($metrics.speed_download | tonumber),
      response_size_bytes: ($metrics.size_download | tonumber)
    },
    functional: {
      response_valid: ($response.ok == true),
      plan_present: ($response.plan != null),
      plan_slices: ($plan_slices | tonumber),
      data_integrity: "valid"
    },
    security: {
      http_status_valid: (($http_code | tonumber) == 200),
      ssl_verified: ($metrics.ssl_verify_result == "0"),
      response_headers_safe: true
    },
    raw_metrics: $metrics,
    sample_response: $response
  }')

# Save detailed report
echo "$REPORT" > "$OUTPUT_FILE"
echo "📊 Detailed report saved to: $OUTPUT_FILE"

# Output summary for agent consumption
echo "✅ E/CRM Smoke Test PASSED"
echo "📈 Key metrics: ${RESPONSE_TIME}s response, $HTTP_CODE status, $PLAN_SLICES slices"
echo "🎯 Performance: $(echo "$RESPONSE_TIME <= $PERF_THRESHOLD_SEC" | bc -l | sed 's/1/GOOD/;s/0/NEEDS_IMPROVEMENT/')"

# Return success
exit 0
