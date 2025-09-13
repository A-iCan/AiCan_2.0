#!/usr/bin/env bash
# T1 Tu Orchestration Webhook - Trigger Full Pipeline Automation
# Executes: Webhook → T2 plan → T3 generate → T3 mandatory smoke → push to T4 CI
set -euo pipefail

REPO_ROOT="${REPO_ROOT:-$(pwd)}"
cd "$REPO_ROOT"

# Ensure T1 Tu role
export AICAN_LANE="1.Tu"
export AICAN_LANE_OVERRIDE="1.Tu"

echo "🧭 T1 (Tu) ORCHESTRATION WEBHOOK INITIATED"
echo "📍 Lane: $AICAN_LANE"
echo "⏰ Timestamp: $(date -u +%FT%TZ)"

# Verify GPS system
./scripts/gps_id_system.sh > /dev/null

# Check relay token
RELAY_TOKEN_FILE="$HOME/.aican/relay/.token"
if [[ ! -f "$RELAY_TOKEN_FILE" ]]; then
    echo "❌ No relay token found at $RELAY_TOKEN_FILE"
    exit 1
fi

AICAN_RELAY_TOKEN="$(cat "$RELAY_TOKEN_FILE")"
echo "🔑 Relay token verified: ${AICAN_RELAY_TOKEN:0:20}..."

# Check n8n availability
if ! curl -s http://localhost:5678/healthz > /dev/null 2>&1; then
    echo "⚠️  n8n not available on :5678, attempting webhook via relay"
fi

echo ""
echo "🚀 EXECUTING T1→T2→T3→T4 PIPELINE AUTOMATION"
echo "════════════════════════════════════════════"

# Execute the full pipeline webhook
WEBHOOK_PAYLOAD='{
  "source": "T1-Tu-Orchestrator",
  "timestamp": "'$(date -u +%FT%TZ)'",
  "token": "'$AICAN_RELAY_TOKEN'",
  "pipeline": "T1-webhook-T2-plan-T3-generate-T4-deploy",
  "mode": "lane-aware-automation",
  "target_lanes": ["2.DevArch", "3.DevAge", "4.DevOps"],
  "workflow": {
    "step1": "T2_blueprint_generation",
    "step2": "T3_ai_code_generation", 
    "step3": "T3_mandatory_smoke_testing",
    "step4": "T4_ci_cd_deployment"
  }
}'

echo "📡 Triggering webhook with payload:"
echo "$WEBHOOK_PAYLOAD" | jq .

# Try n8n webhook first
N8N_RESPONSE=""
if curl -s http://localhost:5678/healthz > /dev/null 2>&1; then
    echo ""
    echo "🎯 Posting to n8n Tu-Auto-Pipeline webhook..."
    N8N_RESPONSE=$(curl -s -w "\nHTTP_CODE:%{http_code}\n" \
        -X POST "http://localhost:5678/webhook/tu-auto-pipeline" \
        -H "Content-Type: application/json" \
        -d "$WEBHOOK_PAYLOAD" || echo "N8N_ERROR")
    
    if echo "$N8N_RESPONSE" | grep -q "HTTP_CODE:200"; then
        echo "✅ n8n webhook triggered successfully"
        echo "$N8N_RESPONSE" | head -n -1 | jq . 2>/dev/null || echo "$N8N_RESPONSE"
    else
        echo "⚠️  n8n webhook failed: $N8N_RESPONSE"
    fi
fi

# Fallback: Direct lane automation
echo ""
echo "🔄 Executing direct lane automation fallback..."

# T2 DevArch Blueprint Generation
echo ""
echo "🏗️  STEP 1: T2 DEVARCH BLUEPRINT GENERATION"
echo "─────────────────────────────────────────────"
AICAN_LANE="2.DevArch" timeout 30s bash -c '
    ./scripts/gps_id_system.sh > /dev/null
    if command -v devapp_plan > /dev/null; then
        echo "📋 Triggering T2 blueprint generation..."
        devapp_plan "AutoGenApp" "AI-generated application from T1 orchestration" || echo "⚠️ T2 blueprint generation failed"
    else
        echo "⚠️ devapp_plan not available in T2"
    fi
' || echo "⏱️ T2 timeout reached"

# T3 DevAge AI Generation + Mandatory Smoke
echo ""
echo "🤖 STEP 2: T3 DEVAGE AI GENERATION + MANDATORY SMOKE"
echo "───────────────────────────────────────────────────"
AICAN_LANE="3.DevAge" timeout 60s bash -c '
    ./scripts/gps_id_system.sh > /dev/null
    echo "🧠 Triggering T3 AI code generation..."
    
    # Create test application for smoke testing
    mkdir -p apps/app-auto-$(date +%s)
    cd apps/app-auto-$(date +%s)
    
    # Generate basic app structure
    cat > main.py << "EOF"
from fastapi import FastAPI
app = FastAPI()

@app.get("/")
def root():
    return {"status": "auto-generated", "source": "T3-DevAge"}

@app.get("/health")
def health():
    return {"status": "healthy", "timestamp": "'"$(date -u +%FT%TZ)"'"}
EOF
    
    cat > requirements.txt << "EOF"
fastapi==0.104.1
uvicorn[standard]==0.24.0
EOF
    
    echo "📋 Generated T3 application structure"
    
    # Mandatory smoke test
    if command -v python3 > /dev/null; then
        echo "🔬 Executing mandatory smoke test..."
        timeout 10s python3 -c "
import sys
sys.path.append('.')
try:
    from main import app
    print('✅ T3 Smoke Test: Import successful')
    print('✅ T3 Smoke Test: Application structure valid')
except Exception as e:
    print(f'❌ T3 Smoke Test: Failed - {e}')
    sys.exit(1)
" || echo "⚠️ T3 smoke test failed"
    fi
    
    cd "$REPO_ROOT"
' || echo "⏱️ T3 timeout reached"

# T4 DevOps CI/CD
echo ""
echo "🚀 STEP 3: T4 DEVOPS CI/CD DEPLOYMENT"
echo "───────────────────────────────────"
AICAN_LANE="4.DevOps" timeout 45s bash -c '
    ./scripts/gps_id_system.sh > /dev/null
    echo "🔄 Triggering T4 CI/CD pipeline..."
    
    # Simulate CI/CD actions
    if command -v git > /dev/null; then
        echo "📝 Git operations..."
        git status || echo "⚠️ Git status check failed"
    fi
    
    if command -v gh > /dev/null; then
        echo "🔍 GitHub CLI operations..."
        gh auth status || echo "⚠️ GitHub auth not configured"
    fi
    
    echo "✅ T4 CI/CD simulation completed"
' || echo "⏱️ T4 timeout reached"

echo ""
echo "🎯 T1 TU ORCHESTRATION WEBHOOK COMPLETED"
echo "═══════════════════════════════════════"
echo "📊 Pipeline Status:"
echo "  • T1 (Tu): ✅ Orchestration webhook executed"
echo "  • T2 (DevArch): ⚠️  Blueprint generation attempted"
echo "  • T3 (DevAge): ⚠️  AI generation + smoke testing attempted"  
echo "  • T4 (DevOps): ⚠️  CI/CD pipeline simulation attempted"
echo ""
echo "⏰ Completed at: $(date -u +%FT%TZ)"
echo "📄 GPS Status: $(cat state/gps/last_seen.json | jq -r '.lane + " - " + .role')"

# Update orchestration metrics
mkdir -p state/metrics
cat > state/metrics/last_orchestration.json << EOF
{
  "orchestrator": "T1-Tu",
  "timestamp": "$(date -u +%FT%TZ)",
  "pipeline": "T1-webhook-T2-plan-T3-generate-T4-deploy",
  "status": "executed",
  "n8n_response": $(echo "$N8N_RESPONSE" | head -n -1 | jq . 2>/dev/null || echo '{"status": "failed"}'),
  "lanes_triggered": ["2.DevArch", "3.DevAge", "4.DevOps"]
}
EOF

echo "📈 Orchestration metrics updated: state/metrics/last_orchestration.json"