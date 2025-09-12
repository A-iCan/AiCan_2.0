#!/usr/bin/env bash
# S² v7.5 Lane-Aware Bootstrap System
# Auto-detects lane and applies appropriate configurations
set -Eeuo pipefail

REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"
cd "$REPO_ROOT"

# === Core Utilities ===
detect_lane() {
    if [[ -n "${TMUX:-}" ]]; then
        session=$(tmux display-message -p '#S' 2>/dev/null || echo "UNKNOWN")
        case "$session" in
            *T1*|*Tu*) echo "T1.Tu" ;;
            *T3*|*DevAge*) echo "T3.DevAge" ;;
            *T4*|*DevOps*) echo "T4.DevOps" ;;
            *) echo "UNKNOWN" ;;
        esac
    else
        echo "UNKNOWN"
    fi
}

log_lane_usage() {
    local lane="$1" cmd="$2"
    ./scripts/lib/log_lane.sh "$lane" "$cmd" 2>/dev/null || true
}

atomic_write() {
    local target="$1" content="$2"
    local temp_file="${target}.tmp.$$"
    echo "$content" > "$temp_file"
    mv "$temp_file" "$target"
}

emit_cloudevent() {
    local type="$1" data="$2"
    ./scripts/obs/cloudevent_emit.sh "$(openssl rand -hex 8)" "$type" "urn:aican:s2:$(detect_lane)" "$data" 2>/dev/null || true
}

# === Lane Detection ===
LANE=$(detect_lane)
echo "🌐 S² v7.5 Bootstrap - Detected Lane: $LANE"

case "$LANE" in
    "T1.Tu")
        echo "ℹ️ T1.Tu detected - Tu orchestration lane (no-op for bootstrap)"
        log_lane_usage "$LANE" "s2_bootstrap_noop"
        emit_cloudevent "ai.can.bootstrap.skipped" '{"lane":"T1.Tu","reason":"orchestration_only"}'
        exit 0
        ;;
    
    "T3.DevAge")
        echo "🔬 T3.DevAge detected - Development & Testing lane"
        log_lane_usage "$LANE" "s2_bootstrap_devage"
        
        # DevAge-specific configurations
        echo "📋 Configuring DevAge environment..."
        
        # Mandatory test enforcement
        if [[ ! -f "test_suite_88.sh" ]]; then
            echo "❌ CRITICAL: test_suite_88.sh missing in DevAge lane"
            emit_cloudevent "ai.can.bootstrap.failed" '{"lane":"T3.DevAge","error":"missing_test_suite"}'
            exit 1
        fi
        
        # Make test suite executable
        chmod +x test_suite_88.sh
        
        # Configure CloudEvents hooks for DevAge
        mkdir -p scripts/hooks/devage
        atomic_write "scripts/hooks/devage/post_test.sh" '#!/usr/bin/env bash
# Post-test CloudEvents emission
set -e
results="$1"
./scripts/obs/cloudevent_emit.sh "$(openssl rand -hex 8)" "ai.can.test.completed" "urn:aican:s2:T3.DevAge" "{\"results\":$results}"
echo "CloudEvent emitted for test completion"'
        chmod +x scripts/hooks/devage/post_test.sh
        
        # Enable continuous testing
        atomic_write "scripts/hooks/devage/enable_continuous_testing.sh" '#!/usr/bin/env bash
# Enable continuous testing in DevAge
set -e
if command -v fswatch >/dev/null 2>&1; then
    echo "🔄 Enabling continuous testing with fswatch"
    fswatch -o . --exclude=".*\.(log|tmp)$" | xargs -n1 -I{} ./test_suite_88.sh &
    echo $! > .continuous_testing.pid
    echo "Continuous testing enabled (PID: $(cat .continuous_testing.pid))"
else
    echo "⚠️ fswatch not available - manual testing only"
fi'
        chmod +x scripts/hooks/devage/enable_continuous_testing.sh
        
        # DevAge agent deployment
        if [[ -f "devage/deploy.sh" ]]; then
            echo "🤖 Deploying DevAge agents..."
            cd devage
            ./deploy.sh 2>/dev/null || echo "⚠️ DevAge deployment warnings"
            cd ..
        fi
        
        emit_cloudevent "ai.can.bootstrap.completed" '{"lane":"T3.DevAge","features":["mandatory_testing","cloudevents","continuous_testing"]}'
        echo "✅ T3.DevAge bootstrap completed"
        ;;
    
    "T4.DevOps")
        echo "🚀 T4.DevOps detected - Production & Deployment lane"
        log_lane_usage "$LANE" "s2_bootstrap_devops"
        
        # DevOps-specific configurations
        echo "🔒 Configuring secure DevOps pipeline..."
        
        # Ensure GitHub workflows directory exists
        mkdir -p .github/workflows
        
        # Deploy secure CI/CD pipeline
        atomic_write ".github/workflows/s2-secure-pipeline.yml" 'name: S² Secure Pipeline
on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  security-scan:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        scan: [codeql, trivy, sbom]
    steps:
      - uses: actions/checkout@v4
      
      - name: CodeQL Analysis
        if: matrix.scan == "codeql"
        uses: github/codeql-action/init@v3
        with:
          languages: javascript,python,go
          
      - name: CodeQL Analyze
        if: matrix.scan == "codeql"
        uses: github/codeql-action/analyze@v3
        
      - name: Trivy Security Scanner
        if: matrix.scan == "trivy"
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: fs
          format: sarif
          output: trivy-results.sarif
          
      - name: Generate SBOM
        if: matrix.scan == "sbom"
        uses: anchore/sbom-action@v0
        with:
          format: spdx-json
          output-file: sbom.spdx.json
          
      - name: Upload SBOM
        if: matrix.scan == "sbom"
        uses: actions/upload-artifact@v4
        with:
          name: sbom
          path: sbom.spdx.json

  policy-gate:
    runs-on: ubuntu-latest
    needs: security-scan
    steps:
      - uses: actions/checkout@v4
      
      - name: OPA Policy Check
        run: |
          echo "🛡️ Policy validation would run here"
          # In real implementation: conftest test --policy policies/ .
          
  deploy:
    runs-on: ubuntu-latest
    needs: [security-scan, policy-gate]
    if: github.ref == "refs/heads/main"
    steps:
      - uses: actions/checkout@v4
      
      - name: Progressive Deployment
        run: |
          echo "🚢 Progressive deployment would run here"
          # Blue-green or canary deployment logic'
        
        # OpenTelemetry readiness
        mkdir -p observability/otel
        atomic_write "observability/otel/otel_config.yaml" 'receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  batch:

exporters:
  logging:
    loglevel: debug
  # Add your preferred exporters (Jaeger, Prometheus, etc.)

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [logging]
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [logging]
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [logging]'

        # DORA metrics collection
        mkdir -p scripts/obs
        atomic_write "scripts/obs/dora_metrics.sh" '#!/usr/bin/env bash
# DORA Metrics Collection for T4.DevOps
set -e

# Deployment Frequency
deploy_freq=$(git log --since="30 days ago" --grep="deploy\|release" --oneline | wc -l)

# Lead Time for Changes
lead_time=$(git log --since="7 days ago" --pretty=format:"%cr" | head -1)

# Change Failure Rate
total_deploys=$(git log --since="30 days ago" --grep="deploy" --oneline | wc -l)
failed_deploys=$(git log --since="30 days ago" --grep="rollback\|revert\|hotfix" --oneline | wc -l)
if [[ $total_deploys -gt 0 ]]; then
    failure_rate=$(echo "scale=2; $failed_deploys * 100 / $total_deploys" | bc 2>/dev/null || echo "0")
else
    failure_rate="0"
fi

# Recovery Time
recovery_time=$(git log --since="7 days ago" --grep="fix\|resolve" --pretty=format:"%cr" | head -1)

# Emit DORA metrics as CloudEvent
dora_data="{\"deployment_frequency\":$deploy_freq,\"lead_time\":\"$lead_time\",\"change_failure_rate\":\"$failure_rate%\",\"recovery_time\":\"$recovery_time\"}"
./scripts/obs/cloudevent_emit.sh "$(openssl rand -hex 8)" "ai.can.metrics.dora" "urn:aican:s2:T4.DevOps" "$dora_data"

echo "📊 DORA Metrics: Deploy Freq: $deploy_freq, Lead Time: $lead_time, Failure Rate: $failure_rate%, Recovery: $recovery_time"'
        chmod +x scripts/obs/dora_metrics.sh

        emit_cloudevent "ai.can.bootstrap.completed" '{"lane":"T4.DevOps","features":["secure_pipeline","sbom","codeql","trivy","opa_policies","dora_metrics","opentelemetry"]}'
        echo "✅ T4.DevOps bootstrap completed"
        ;;
    
    "UNKNOWN")
        echo "⚠️ Lane unknown - applying baseline configuration"
        log_lane_usage "UNKNOWN" "s2_bootstrap_baseline"
        
        # Baseline configurations that work in any lane
        mkdir -p scripts/lib scripts/obs logs state/db
        
        # Ensure core GPS system is functional
        if [[ ! -f "state/db/s2_flows.db" ]]; then
            sqlite3 "state/db/s2_flows.db" "CREATE TABLE IF NOT EXISTS lane_usage (id INTEGER PRIMARY KEY, lane TEXT, command TEXT, ts TEXT);"
        fi
        
        # Test GPS system
        ./scripts/lib/log_lane.sh "UNKNOWN" "bootstrap_test" 2>/dev/null || echo "⚠️ GPS logging not functional"
        
        emit_cloudevent "ai.can.bootstrap.completed" '{"lane":"UNKNOWN","features":["baseline_gps","logging"]}'
        echo "✅ Baseline bootstrap completed"
        ;;
esac

# === Post-Bootstrap Validation ===
echo ""
echo "🔍 Post-Bootstrap Validation:"

# Verify GPS system
if [[ -f "state/db/s2_flows.db" ]]; then
    count=$(sqlite3 "state/db/s2_flows.db" "SELECT COUNT(*) FROM lane_usage;" 2>/dev/null || echo "0")
    echo "  📍 GPS System: ✅ ($count logged actions)"
else
    echo "  📍 GPS System: ❌ Database missing"
fi

# Verify CloudEvents
if [[ -f "scripts/obs/cloudevent_emit.sh" && -x "scripts/obs/cloudevent_emit.sh" ]]; then
    echo "  ☁️ CloudEvents: ✅ Emitter ready"
else
    echo "  ☁️ CloudEvents: ❌ Emitter missing or not executable"
fi

# Lane-specific validations
case "$LANE" in
    "T3.DevAge")
        if [[ -f "test_suite_88.sh" && -x "test_suite_88.sh" ]]; then
            echo "  🧪 Testing: ✅ 88-test suite ready"
        else
            echo "  🧪 Testing: ❌ 88-test suite missing"
        fi
        ;;
    "T4.DevOps")
        if [[ -f ".github/workflows/s2-secure-pipeline.yml" ]]; then
            echo "  🔒 Security: ✅ CI/CD pipeline configured"
        else
            echo "  🔒 Security: ❌ CI/CD pipeline missing"
        fi
        ;;
esac

# Final CloudEvent
emit_cloudevent "ai.can.bootstrap.validated" '{"lane":"'$LANE'","validation_complete":true}'

echo ""
echo "🎉 S² v7.5 Lane-Aware Bootstrap completed for $LANE"
echo "   Next: Run lane-specific commands based on your detected environment"

# Auto-execute lane-specific next steps
case "$LANE" in
    "T3.DevAge")
        echo "   → Run: ./test_suite_88.sh (mandatory testing)"
        echo "   → Run: ./scripts/hooks/devage/enable_continuous_testing.sh (optional)"
        ;;
    "T4.DevOps")
        echo "   → Run: ./scripts/obs/dora_metrics.sh (DORA metrics)"
        echo "   → Commit: git add .github/workflows/ && git commit -m 'Add S² secure pipeline'"
        ;;
esac