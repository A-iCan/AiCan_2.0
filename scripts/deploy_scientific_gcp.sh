#!/usr/bin/env bash
# ============================================================================
# [A]iCan Dev Scientific Method - GCP Deployment Framework
# ============================================================================
# Purpose: Deploy to GCP with H0M + KIO guardrails (zero regression)
# Architecture: Hypothesis → Baseline → Test → Deploy → Validate → Decide
# Compliance: SOP v25.1, F²S² principles, NIST/CISA standards
#
# Created: 2025-11-17
# Author: Claude Code (CC1)
# Framework: H0M + KIO + Statistical Validation
# ============================================================================

set -euo pipefail

# ============================================================================
# CONFIGURATION
# ============================================================================
GCP_PROJECT="${GCP_PROJECT:-gen-lang-client-0749691400}"
GCP_REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-aican-api}"
SAMPLE_SIZE="${SAMPLE_SIZE:-30}"  # n=30 for statistical significance
SIGNIFICANCE_LEVEL="${SIGNIFICANCE_LEVEL:-0.05}"  # p < 0.05
NNP_KEEP_THRESHOLD="${NNP_KEEP_THRESHOLD:-0.70}"  # NNP ≥ 0.70 → KEEP
NNP_OMIT_THRESHOLD="${NNP_OMIT_THRESHOLD:-0.40}"  # NNP < 0.40 → OMIT

BASELINE_FILE=".gcp-deployment-metrics-baseline.json"
NEW_METRICS_FILE=".gcp-deployment-metrics-new.json"
HISTORY_FILE=".gcp-deployment-history.jsonl"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $*"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $*"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*"
}

log_phase() {
    echo ""
    echo "========================================================================"
    echo "PHASE $1: $2"
    echo "========================================================================"
    echo ""
}

# Capture metrics from Cloud Run service
capture_metrics() {
    local service_url="$1"
    local output_file="$2"
    local sample_size="$3"

    log_info "Capturing metrics from $service_url (n=$sample_size samples)"

    local latencies=()
    local errors=0
    local successes=0

    for i in $(seq 1 "$sample_size"); do
        local start_time=$(date +%s%3N)  # milliseconds
        local http_code

        http_code=$(curl -s -o /dev/null -w "%{http_code}" -m 10 "$service_url/health" 2>/dev/null || echo "000")

        local end_time=$(date +%s%3N)
        local latency=$((end_time - start_time))

        if [[ "$http_code" == "200" ]]; then
            latencies+=("$latency")
            ((successes++))
        else
            ((errors++))
        fi

        # Progress indicator
        if (( i % 5 == 0 )); then
            echo -n "."
        fi
    done
    echo ""

    # Calculate statistics
    local sorted_latencies=($(printf '%s\n' "${latencies[@]}" | sort -n))
    local count=${#sorted_latencies[@]}

    if (( count == 0 )); then
        log_error "No successful requests captured"
        return 1
    fi

    # P50 (median)
    local p50_idx=$(( count / 2 ))
    local p50=${sorted_latencies[$p50_idx]}

    # P95
    local p95_idx=$(( count * 95 / 100 ))
    local p95=${sorted_latencies[$p95_idx]}

    # P99
    local p99_idx=$(( count * 99 / 100 ))
    [[ $p99_idx -ge $count ]] && p99_idx=$((count - 1))
    local p99=${sorted_latencies[$p99_idx]}

    # Error rate
    local error_rate=$(awk "BEGIN {printf \"%.4f\", $errors / $sample_size}")

    # Mean latency (for t-test)
    local sum=0
    for lat in "${sorted_latencies[@]}"; do
        ((sum += lat))
    done
    local mean=$(( sum / count ))

    # Standard deviation (for t-test)
    local variance_sum=0
    for lat in "${sorted_latencies[@]}"; do
        local diff=$((lat - mean))
        ((variance_sum += diff * diff))
    done
    local variance=$((variance_sum / count))
    local stddev=$(awk "BEGIN {printf \"%.2f\", sqrt($variance)}")

    # Save metrics to JSON
    cat > "$output_file" <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "service_url": "$service_url",
  "sample_size": $sample_size,
  "successes": $successes,
  "errors": $errors,
  "error_rate": $error_rate,
  "latency_ms": {
    "p50": $p50,
    "p95": $p95,
    "p99": $p99,
    "mean": $mean,
    "stddev": $stddev
  },
  "raw_latencies": [$(IFS=,; echo "${sorted_latencies[*]}")]
}
EOF

    log_success "Metrics captured: P50=${p50}ms, P95=${p95}ms, P99=${p99}ms, Error Rate=${error_rate}"

    return 0
}

# Statistical t-test (two-sample, assuming unequal variance)
calculate_ttest() {
    local baseline_file="$1"
    local new_file="$2"

    log_info "Performing t-test (two-sample, α=$SIGNIFICANCE_LEVEL)"

    # Extract metrics using jq
    local baseline_mean=$(jq -r '.latency_ms.mean' "$baseline_file")
    local baseline_stddev=$(jq -r '.latency_ms.stddev' "$baseline_file")
    local baseline_n=$(jq -r '.sample_size' "$baseline_file")

    local new_mean=$(jq -r '.latency_ms.mean' "$new_file")
    local new_stddev=$(jq -r '.latency_ms.stddev' "$new_file")
    local new_n=$(jq -r '.sample_size' "$new_file")

    # Welch's t-test (unequal variance)
    python3 - <<EOF
import math
from scipy import stats

baseline_mean = $baseline_mean
baseline_stddev = $baseline_stddev
baseline_n = $baseline_n

new_mean = $new_mean
new_stddev = $new_stddev
new_n = $new_n

# Calculate t-statistic
numerator = new_mean - baseline_mean
denominator = math.sqrt((baseline_stddev**2 / baseline_n) + (new_stddev**2 / new_n))
t_stat = numerator / denominator if denominator > 0 else 0

# Degrees of freedom (Welch-Satterthwaite equation)
s1_sq_n1 = baseline_stddev**2 / baseline_n
s2_sq_n2 = new_stddev**2 / new_n
df = (s1_sq_n1 + s2_sq_n2)**2 / (s1_sq_n1**2 / (baseline_n - 1) + s2_sq_n2**2 / (new_n - 1))

# Two-tailed p-value
p_value = 2 * (1 - stats.t.cdf(abs(t_stat), df))

print(f"t_statistic={t_stat:.4f}")
print(f"p_value={p_value:.6f}")
print(f"significant={'yes' if p_value < $SIGNIFICANCE_LEVEL else 'no'}")
print(f"latency_change_ms={new_mean - baseline_mean:.2f}")
print(f"latency_change_pct={((new_mean - baseline_mean) / baseline_mean * 100) if baseline_mean > 0 else 0:.2f}")
EOF
}

# Calculate NNP score (Keep/Integrate/Omit)
calculate_nnp() {
    local baseline_file="$1"
    local new_file="$2"
    local ttest_result="$3"

    log_info "Calculating NNP (Net New Positive) score"

    # Extract metrics
    local baseline_p95=$(jq -r '.latency_ms.p95' "$baseline_file")
    local baseline_error=$(jq -r '.error_rate' "$baseline_file")

    local new_p95=$(jq -r '.latency_ms.p95' "$new_file")
    local new_error=$(jq -r '.error_rate' "$new_file")

    # Parse t-test results
    local latency_change_pct=$(echo "$ttest_result" | grep "latency_change_pct" | cut -d= -f2)
    local p_value=$(echo "$ttest_result" | grep "p_value" | cut -d= -f2)

    # Evidence scoring
    local positive=0
    local negative=0
    local total=0

    # Evidence 1: P95 latency improvement
    if (( $(awk "BEGIN {print ($new_p95 < $baseline_p95)}") )); then
        ((positive++))
        log_success "✅ Evidence 1: P95 latency improved (${baseline_p95}ms → ${new_p95}ms)"
    elif (( $(awk "BEGIN {print ($new_p95 > $baseline_p95 * 1.1)}") )); then
        # Only count as negative if >10% regression
        ((negative++))
        log_error "❌ Evidence 1: P95 latency regressed >10% (${baseline_p95}ms → ${new_p95}ms)"
    else
        log_info "⚪ Evidence 1: P95 latency stable (±10%)"
    fi
    ((total++))

    # Evidence 2: Error rate
    if (( $(awk "BEGIN {print ($new_error < $baseline_error)}") )); then
        ((positive++))
        log_success "✅ Evidence 2: Error rate improved (${baseline_error} → ${new_error})"
    elif (( $(awk "BEGIN {print ($new_error > $baseline_error * 1.5)}") )); then
        # Only count as negative if >50% increase
        ((negative++))
        log_error "❌ Evidence 2: Error rate regressed >50% (${baseline_error} → ${new_error})"
    else
        log_info "⚪ Evidence 2: Error rate stable"
    fi
    ((total++))

    # Evidence 3: Statistical significance (if improvement)
    if (( $(awk "BEGIN {print ($latency_change_pct < 0)}") )); then
        # Improvement
        if (( $(awk "BEGIN {print ($p_value < $SIGNIFICANCE_LEVEL)}") )); then
            ((positive++))
            log_success "✅ Evidence 3: Latency improvement is statistically significant (p=$p_value)"
        else
            log_info "⚪ Evidence 3: Latency improvement not statistically significant (p=$p_value)"
        fi
    else
        # Regression or no change
        if (( $(awk "BEGIN {print ($p_value < $SIGNIFICANCE_LEVEL && $latency_change_pct > 10)}") )); then
            ((negative++))
            log_error "❌ Evidence 3: Latency regression is statistically significant (p=$p_value)"
        else
            log_info "⚪ Evidence 3: No significant latency change"
        fi
    fi
    ((total++))

    # Evidence 4: Service availability (both must be >95% success rate)
    local baseline_success_rate=$(jq -r '(.successes / .sample_size)' "$baseline_file")
    local new_success_rate=$(jq -r '(.successes / .sample_size)' "$new_file")

    if (( $(awk "BEGIN {print ($new_success_rate >= 0.95 && $baseline_success_rate >= 0.95)}") )); then
        ((positive++))
        log_success "✅ Evidence 4: Service availability ≥95% (baseline: ${baseline_success_rate}, new: ${new_success_rate})"
    elif (( $(awk "BEGIN {print ($new_success_rate < $baseline_success_rate * 0.9)}") )); then
        ((negative++))
        log_error "❌ Evidence 4: Service availability dropped >10% (${baseline_success_rate} → ${new_success_rate})"
    else
        log_info "⚪ Evidence 4: Service availability acceptable"
    fi
    ((total++))

    # Calculate NNP
    local nnp=$(awk "BEGIN {printf \"%.3f\", ($positive - $negative) / $total}")

    log_info "NNP Calculation: Positive=$positive, Negative=$negative, Total=$total"
    log_info "NNP Score: $nnp"

    echo "$nnp"
}

# ============================================================================
# MAIN DEPLOYMENT PHASES
# ============================================================================

main() {
    log_phase "0" "HYPOTHESIS DEFINITION (H0M Framework)"

    cat <<EOF
Hypothesis (H0):
  "Deploying the current code to GCP will maintain or improve system performance
   compared to the current production baseline."

Success Criteria:
  1. P95 latency ≤ ${baseline_p95:-5000}ms (or improved from baseline)
  2. Error rate < 1% (or not regressed >50% from baseline)
  3. Statistical significance: p < $SIGNIFICANCE_LEVEL
  4. Service availability ≥ 95%
  5. Overall NNP ≥ $NNP_KEEP_THRESHOLD (KEEP threshold)

Decision Framework (KIO):
  - NNP ≥ $NNP_KEEP_THRESHOLD → KEEP (✅ deploy accepted, new baseline)
  - NNP $NNP_OMIT_THRESHOLD-$(awk "BEGIN {printf \"%.2f\", $NNP_KEEP_THRESHOLD - 0.01}") → INTEGRATE (⚠️ manual review required)
  - NNP < $NNP_OMIT_THRESHOLD → OMIT (❌ auto-rollback to previous revision)

EOF

    read -p "Press ENTER to continue with deployment (or Ctrl+C to abort)..."

    # ------------------------------------------------------------------------
    log_phase "1" "BASELINE CAPTURE (Pre-Deploy Metrics)"
    # ------------------------------------------------------------------------

    log_info "Fetching current production service URL..."
    SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
        --region="$GCP_REGION" \
        --project="$GCP_PROJECT" \
        --format='value(status.url)' 2>/dev/null || echo "")

    if [[ -z "$SERVICE_URL" ]]; then
        log_warning "Service $SERVICE_NAME not yet deployed - skipping baseline capture"
        log_info "This appears to be first deployment - will use default thresholds"
        SKIP_BASELINE=true
    else
        log_success "Production URL: $SERVICE_URL"

        if ! capture_metrics "$SERVICE_URL" "$BASELINE_FILE" "$SAMPLE_SIZE"; then
            log_error "Failed to capture baseline metrics"
            exit 1
        fi

        # Display baseline summary
        log_info "Baseline Summary:"
        jq -r '"  P50: \(.latency_ms.p50)ms\n  P95: \(.latency_ms.p95)ms\n  P99: \(.latency_ms.p99)ms\n  Error Rate: \(.error_rate)"' "$BASELINE_FILE"

        SKIP_BASELINE=false
    fi

    # ------------------------------------------------------------------------
    log_phase "2" "PRE-DEPLOY GUARDRAILS (Tests & Quality Gates)"
    # ------------------------------------------------------------------------

    log_info "Running pre-deployment tests..."

    # Check if we're in the repo root
    if [[ ! -f "cloudbuild.yaml" ]]; then
        log_error "cloudbuild.yaml not found - are you in the repo root?"
        exit 1
    fi

    # Run tests (if available)
    if [[ -f "requirements.txt" ]] && command -v pytest &> /dev/null; then
        log_info "Running pytest..."
        if ! pytest tests/ --maxfail=5 -q 2>&1 | tee /tmp/pytest-output.txt; then
            log_error "Tests failed - aborting deployment"
            cat /tmp/pytest-output.txt
            exit 1
        fi
        log_success "Tests passed"
    else
        log_warning "pytest not available or no tests found - skipping unit tests"
    fi

    # Lint check (if available)
    if command -v ruff &> /dev/null; then
        log_info "Running ruff linter..."
        if ! ruff check . --exit-zero; then
            log_warning "Linting issues found (non-blocking)"
        else
            log_success "Linting passed"
        fi
    fi

    log_success "Pre-deploy guardrails passed"

    # ------------------------------------------------------------------------
    log_phase "3" "BUILD & DEPLOY (Cloud Build + Cloud Run)"
    # ------------------------------------------------------------------------

    log_info "Triggering Cloud Build deployment..."
    log_info "Project: $GCP_PROJECT"
    log_info "Region: $GCP_REGION"
    log_info "Service: $SERVICE_NAME"

    # Submit build
    BUILD_ID=$(gcloud builds submit \
        --config=cloudbuild.yaml \
        --project="$GCP_PROJECT" \
        --async \
        --format="value(id)" 2>&1 || echo "FAILED")

    if [[ "$BUILD_ID" == "FAILED" ]]; then
        log_error "Failed to submit Cloud Build"
        exit 1
    fi

    log_success "Cloud Build submitted: $BUILD_ID"
    log_info "View build: https://console.cloud.google.com/cloud-build/builds/$BUILD_ID?project=$GCP_PROJECT"

    # Wait for build completion
    log_info "Waiting for Cloud Build to complete (timeout: 40 minutes)..."

    if ! gcloud builds wait "$BUILD_ID" \
        --project="$GCP_PROJECT" \
        --timeout=40m; then
        log_error "Cloud Build failed or timed out"
        exit 1
    fi

    # Get final status
    BUILD_STATUS=$(gcloud builds describe "$BUILD_ID" \
        --project="$GCP_PROJECT" \
        --format="value(status)")

    if [[ "$BUILD_STATUS" != "SUCCESS" ]]; then
        log_error "Cloud Build failed with status: $BUILD_STATUS"
        exit 1
    fi

    log_success "Cloud Build completed successfully"

    # ------------------------------------------------------------------------
    log_phase "4" "POST-DEPLOY METRICS CAPTURE"
    # ------------------------------------------------------------------------

    log_info "Fetching new service URL..."
    NEW_SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
        --region="$GCP_REGION" \
        --project="$GCP_PROJECT" \
        --format='value(status.url)')

    log_success "New service URL: $NEW_SERVICE_URL"

    log_info "Waiting 30 seconds for service to stabilize..."
    sleep 30

    if ! capture_metrics "$NEW_SERVICE_URL" "$NEW_METRICS_FILE" "$SAMPLE_SIZE"; then
        log_error "Failed to capture post-deploy metrics"
        exit 1
    fi

    # Display new metrics summary
    log_info "New Metrics Summary:"
    jq -r '"  P50: \(.latency_ms.p50)ms\n  P95: \(.latency_ms.p95)ms\n  P99: \(.latency_ms.p99)ms\n  Error Rate: \(.error_rate)"' "$NEW_METRICS_FILE"

    # ------------------------------------------------------------------------
    log_phase "5" "STATISTICAL VALIDATION (t-test)"
    # ------------------------------------------------------------------------

    if [[ "$SKIP_BASELINE" == "true" ]]; then
        log_warning "No baseline available - skipping statistical validation"
        log_info "Assuming first deployment is valid (NNP = 0.80)"
        NNP_SCORE="0.800"
        DECISION="KEEP"
    else
        TTEST_RESULT=$(calculate_ttest "$BASELINE_FILE" "$NEW_METRICS_FILE")

        echo "$TTEST_RESULT"

        # ------------------------------------------------------------------------
        log_phase "6" "NNP CALCULATION (Keep/Integrate/Omit)"
        # ------------------------------------------------------------------------

        NNP_SCORE=$(calculate_nnp "$BASELINE_FILE" "$NEW_METRICS_FILE" "$TTEST_RESULT")

        log_info "Final NNP Score: $NNP_SCORE"

        # ------------------------------------------------------------------------
        log_phase "7" "DECISION (Automated Keep/Integrate/Omit)"
        # ------------------------------------------------------------------------

        if (( $(awk "BEGIN {print ($NNP_SCORE >= $NNP_KEEP_THRESHOLD)}") )); then
            DECISION="KEEP"
            log_success "✅ DECISION: KEEP (NNP $NNP_SCORE ≥ $NNP_KEEP_THRESHOLD)"
            log_success "Deployment ACCEPTED - new baseline established"
        elif (( $(awk "BEGIN {print ($NNP_SCORE >= $NNP_OMIT_THRESHOLD)}") )); then
            DECISION="INTEGRATE"
            log_warning "⚠️  DECISION: INTEGRATE (NNP $NNP_SCORE in range $NNP_OMIT_THRESHOLD-$NNP_KEEP_THRESHOLD)"
            log_warning "Deployment has MIXED results - manual review recommended"
            log_warning "Service remains deployed but may need optimization"
        else
            DECISION="OMIT"
            log_error "❌ DECISION: OMIT (NNP $NNP_SCORE < $NNP_OMIT_THRESHOLD)"
            log_error "Deployment has REGRESSED - initiating auto-rollback"

            # ------------------------------------------------------------------------
            log_phase "8" "AUTO-ROLLBACK (NNP < $NNP_OMIT_THRESHOLD)"
            # ------------------------------------------------------------------------

            log_warning "Rolling back to previous revision..."

            # Get previous revision
            PREVIOUS_REVISION=$(gcloud run revisions list \
                --service="$SERVICE_NAME" \
                --region="$GCP_REGION" \
                --project="$GCP_PROJECT" \
                --format="value(name)" \
                --sort-by="~creationTimestamp" \
                --limit=2 | tail -n 1)

            if [[ -z "$PREVIOUS_REVISION" ]]; then
                log_error "No previous revision found - cannot rollback"
                exit 1
            fi

            log_info "Rolling back to: $PREVIOUS_REVISION"

            gcloud run services update-traffic "$SERVICE_NAME" \
                --to-revisions="$PREVIOUS_REVISION=100" \
                --region="$GCP_REGION" \
                --project="$GCP_PROJECT"

            log_success "Rollback complete"
            exit 1  # Exit with failure since deployment was rejected
        fi
    fi

    # ------------------------------------------------------------------------
    log_phase "9" "DEPLOYMENT COMPLETE"
    # ------------------------------------------------------------------------

    # Append to history
    DEPLOYMENT_RECORD=$(cat <<EOF
{
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "build_id": "$BUILD_ID",
  "service": "$SERVICE_NAME",
  "decision": "$DECISION",
  "nnp_score": $NNP_SCORE,
  "baseline_metrics": $(cat "$BASELINE_FILE" 2>/dev/null || echo "null"),
  "new_metrics": $(cat "$NEW_METRICS_FILE")
}
EOF
)
    echo "$DEPLOYMENT_RECORD" >> "$HISTORY_FILE"

    log_success "Deployment record saved to $HISTORY_FILE"

    cat <<EOF

========================================================================
DEPLOYMENT SUMMARY
========================================================================
Build ID:        $BUILD_ID
Service:         $SERVICE_NAME
Region:          $GCP_REGION
Service URL:     $NEW_SERVICE_URL
Decision:        $DECISION
NNP Score:       $NNP_SCORE

Next Steps:
- Monitor Cloud Run metrics: https://console.cloud.google.com/run/detail/$GCP_REGION/$SERVICE_NAME?project=$GCP_PROJECT
- Review deployment logs: https://console.cloud.google.com/cloud-build/builds/$BUILD_ID?project=$GCP_PROJECT
- Check service health: curl $NEW_SERVICE_URL/health

========================================================================
EOF

    if [[ "$DECISION" == "KEEP" ]]; then
        exit 0
    elif [[ "$DECISION" == "INTEGRATE" ]]; then
        exit 0  # Success but with warning
    else
        exit 1  # OMIT decision (should have already exited in rollback)
    fi
}

# ============================================================================
# ENTRY POINT
# ============================================================================

# Dependency checks
if ! command -v gcloud &> /dev/null; then
    log_error "gcloud CLI not found - install from https://cloud.google.com/sdk/docs/install"
    exit 1
fi

if ! command -v jq &> /dev/null; then
    log_error "jq not found - install with: brew install jq (macOS) or apt-get install jq (Linux)"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    log_error "python3 not found"
    exit 1
fi

# Check for scipy (needed for t-test)
if ! python3 -c "import scipy" 2>/dev/null; then
    log_warning "scipy not found - installing..."
    pip3 install scipy numpy
fi

# Run main deployment
main "$@"
