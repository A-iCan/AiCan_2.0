#!/usr/bin/env bash
# Phase 2 Expansion Installer - DevAge & Guardrails
# Based on incremental adoption principles
set -euo pipefail

echo "🔧 PHASE 2: EXPAND & GUARDRAIL"
echo "=============================="
echo "Prerequisites: Phase 1 Foundation must be deployed"
echo ""

# Validate Phase 1
if [ ! -f "./bin/aican" ]; then
    echo "❌ Phase 1 foundation required. Run './install-phase-1.sh' first"
    exit 1
fi

echo "✅ Phase 1 foundation validated"
echo ""

# Phase 2 capabilities deployment
echo "🚀 Deploying Phase 2 capabilities..."

# 1. DevAge Orchestrator Enhancement
echo "1️⃣ Enhancing DevAge Orchestrator..."
if [ -x "./bin/aican-s2" ]; then
    echo "  ✅ DevAge orchestrator available"
    
    # Add advanced orchestration templates
    mkdir -p ./templates/orchestration
    cat > ./templates/orchestration/multi-stage-pipeline.json << 'EOF'
{
  "name": "multi-stage-pipeline",
  "description": "Advanced multi-stage development pipeline with guardrails",
  "stages": [
    {
      "name": "analysis",
      "model": "gemini-2.5-pro",
      "guardrails": ["security-scan", "code-quality"],
      "timeout": "30s"
    },
    {
      "name": "implementation", 
      "model": "claude+gpt5",
      "guardrails": ["testing-required", "documentation"],
      "timeout": "60s"
    },
    {
      "name": "validation",
      "model": "codex+deepseek", 
      "guardrails": ["performance-check", "security-verify"],
      "timeout": "45s"
    }
  ],
  "policies": {
    "cost_limit": "$0.05",
    "performance_sla": "2000ms",
    "security_compliance": "required"
  }
}
EOF
    echo "  ✅ Advanced orchestration templates created"
else
    echo "  ❌ DevAge orchestrator not available"
    exit 1
fi

# 2. CI/CD Integration
echo "2️⃣ Setting up CI/CD Integration..."
mkdir -p ./.github/workflows
cat > ./.github/workflows/platform-ci.yml << 'EOF'
name: Platform CI/CD with Guardrails
on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Install dependencies
        run: npm install
      - name: Run platform tests
        run: ./bin/aican production health-check
      - name: Security scan
        run: ./bin/aican production security-scan
      - name: Performance check
        run: ./bin/aican production performance-check

  deploy:
    needs: validate
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to staging
        run: ./bin/aican orchestrate deploy-staging
      - name: Run integration tests
        run: ./bin/aican production integration-test
      - name: Deploy to production
        run: ./bin/aican orchestrate deploy-production
EOF

echo "  ✅ CI/CD pipeline configured"

# 3. Policy Guardrails
echo "3️⃣ Implementing Policy Guardrails..."
mkdir -p ./policies
cat > ./policies/security-policy.yml << 'EOF'
# Security Policy Guardrails
apiVersion: policy/v1
kind: SecurityPolicy
metadata:
  name: platform-security
spec:
  rules:
    - name: no-hardcoded-secrets
      description: "Prevent hardcoded secrets in code"
      pattern: "(password|token|key)\s*=\s*['"]"
      severity: high
      
    - name: secure-dependencies
      description: "Only allow approved dependencies"
      approved_registries: ["npmjs.com", "pypi.org"]
      severity: medium
      
    - name: access-control
      description: "Require proper access controls"
      minimum_reviews: 2
      require_approval: ["security-team"]
      severity: high
EOF

cat > ./policies/performance-policy.yml << 'EOF'  
# Performance Policy Guardrails
apiVersion: policy/v1
kind: PerformancePolicy
metadata:
  name: platform-performance
spec:
  thresholds:
    response_time_p95: "2000ms"
    memory_usage: "512MB" 
    cpu_usage: "80%"
    cost_per_request: "$0.01"
  actions:
    - name: alert
      condition: "threshold_exceeded"
    - name: auto_scale
      condition: "sustained_load"
EOF

echo "  ✅ Policy guardrails implemented"

echo ""
echo "✅ PHASE 2 EXPANSION COMPLETE"
echo "============================="
echo "New capabilities:"
echo "  ✅ Advanced DevAge orchestration"
echo "  ✅ CI/CD pipeline integration"  
echo "  ✅ Security & performance guardrails"
echo ""
echo "Next: Run 'aican feedback' for Phase 3 input"
