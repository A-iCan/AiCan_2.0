#!/usr/bin/env bash
# S² GPS ID System - Lane Role Identification & Assignment
set -euo pipefail

REPO_ROOT="${REPO_ROOT:-$(pwd)}"
cd "$REPO_ROOT"
mkdir -p state/gps

detect_lane() {
  if [[ -n "${AICAN_LANE_OVERRIDE:-}" ]]; then
    echo "$AICAN_LANE_OVERRIDE"; return 0
  fi
  if [[ -n "${TMUX:-}" ]]; then
    tmux display-message -p '#S' 2>/dev/null || echo ""
  else
    # Auto-detect based on context
    case "$PWD" in
      *T1*|*Tu*) echo "1.Tu" ;;
      *T2*|*DevArch*) echo "2.DevArch" ;;
      *T3*|*DevAge*) echo "3.DevAge" ;;
      *T4*|*DevOps*) echo "4.DevOps" ;;
      *T7*|*DevLab*) echo "7.DevLab" ;;
      *) echo "1.Tu" ;;  # Default to orchestrator
    esac
  fi
}

LANE="$(detect_lane)"
TIMESTAMP="$(date -u +%FT%TZ)"

case "$LANE" in
  "1.Tu")
    cat > state/gps/last_seen.json << 'EOF'
{
  "lane": "1.Tu",
  "role": "orchestrator", 
  "responsibilities": ["coordinate_lanes", "webhook_automation", "system_monitoring", "inter_lane_communication"],
  "tools": ["bin/tu", "webhook_relay", "n8n_workflows"],
  "status": "active"
}
EOF
    echo "🧭 GPS ID: T1 (Tu) - Orchestrator"
    echo "📋 Role: Central coordination and webhook automation"
    ;;
    
  "2.DevArch")
    cat > state/gps/last_seen.json << 'EOF'
{
  "lane": "2.DevArch",
  "role": "app_factory",
  "responsibilities": ["blueprint_generation", "schema_validation", "app_scaffolding", "contract_first_design"],
  "tools": ["bin/tu devapp", "blueprint_schemas", "openapi_generation"],
  "status": "active"
}
EOF
    echo "🧭 GPS ID: T2 (DevArch) - App Factory"
    echo "📋 Role: Blueprint generation and app scaffolding"
    ;;
    
  "3.DevAge")
    cat > state/gps/last_seen.json << 'EOF'
{
  "lane": "3.DevAge",
  "role": "ai_generator",
  "responsibilities": ["ai_code_generation", "mandatory_smoke_testing", "quality_gates", "devage_evaluation"],
  "tools": ["devage_orchestrator", "ai_verification_harness", "smoke_tests"],
  "status": "active"
}
EOF
    echo "🧭 GPS ID: T3 (DevAge) - AI Generator"
    echo "📋 Role: AI code generation with quality verification"
    ;;
    
  "4.DevOps")
    cat > state/gps/last_seen.json << 'EOF'
{
  "lane": "4.DevOps",
  "role": "ci_cd_pipeline",
  "responsibilities": ["github_actions", "security_scanning", "deployment_automation", "slsa_attestation"],
  "tools": ["github_cli", "trivy", "codeql", "flyctl"],
  "status": "active"
}
EOF
    echo "🧭 GPS ID: T4 (DevOps) - CI/CD Pipeline"
    echo "📋 Role: Security scanning and deployment automation"
    ;;
    
  "7.DevLab")
    cat > state/gps/last_seen.json << 'EOF'
{
  "lane": "7.DevLab",
  "role": "sandbox_environment",
  "responsibilities": ["environment_as_service", "monitoring_dashboards", "ai_verification", "experiment_governance"],
  "tools": ["real_time_dashboard", "ai_verification_spider_sense", "sandbox_management"],
  "status": "active"
}
EOF
    echo "🧭 GPS ID: T7 (DevLab) - Sandbox Environment"
    echo "📋 Role: Monitoring and AI verification governance"
    ;;
    
  *)
    echo "⚠️  Unknown lane: $LANE"
    echo "📍 Available lanes: 1.Tu, 2.DevArch, 3.DevAge, 4.DevOps, 7.DevLab"
    exit 1
    ;;
esac

# Update timestamp
jq --arg ts "$TIMESTAMP" '.ts = $ts' state/gps/last_seen.json > state/gps/last_seen.json.tmp
mv state/gps/last_seen.json.tmp state/gps/last_seen.json

echo "✅ GPS ID System initialized for lane: $LANE"
echo "📄 GPS file: state/gps/last_seen.json"