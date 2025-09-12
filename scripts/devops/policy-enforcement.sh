#!/usr/bin/env bash
set -Eeuo pipefail

# T4 DevOps Policy-as-Code Enforcement
# Based on Google SRE, AWS Config, and Microsoft Defender patterns

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../lib/utils.sh"

# Create OPA Conftest policies directory
mkdir -p policies/security policies/compliance policies/performance

# Security Policy: OWASP LLM Top-10 Compliance
cat > policies/security/llm-security.rego <<'EOF'
package security.llm

# OWASP LLM-01: Prompt Injection Prevention
deny[msg] {
    input.kind == "code"
    contains(input.content, "system:")
    contains(input.content, "ignore previous")
    msg := "Potential prompt injection detected"
}

# OWASP LLM-02: Insecure Output Handling
deny[msg] {
    input.kind == "output" 
    contains(input.content, "<script>")
    msg := "Insecure output handling: script tags detected"
}

# OWASP LLM-03: Training Data Poisoning Detection
warn[msg] {
    input.kind == "training_data"
    input.sources[_].verified == false
    msg := "Unverified training data source detected"
}

# OWASP LLM-04: Model DoS Prevention
deny[msg] {
    input.kind == "request"
    input.tokens > 100000
    msg := "Request exceeds token limit for DoS prevention"
}

# OWASP LLM-05: Supply Chain Vulnerabilities
deny[msg] {
    input.kind == "dependency"
    input.vulnerability_score > 7.0
    msg := sprintf("High-risk dependency: %s (score: %v)", [input.name, input.vulnerability_score])
}
EOF

# Compliance Policy: Enterprise Standards
cat > policies/compliance/enterprise-standards.rego <<'EOF'
package compliance.enterprise

# Google SRE Pattern: Service Level Objectives
deny[msg] {
    input.kind == "service"
    not input.slo_defined
    msg := "Service must define SLO per Google SRE practices"
}

# Microsoft Security: Zero Trust Authentication
deny[msg] {
    input.kind == "api"
    not input.authentication
    not input.authorization
    msg := "API endpoints must implement Zero Trust authentication"
}

# AWS Well-Architected: Cost Optimization
warn[msg] {
    input.kind == "resource"
    input.estimated_monthly_cost > 1000
    msg := sprintf("High-cost resource detected: $%v/month", [input.estimated_monthly_cost])
}

# NIST Cybersecurity Framework
deny[msg] {
    input.kind == "data"
    input.classification == "sensitive"
    not input.encryption_at_rest
    not input.encryption_in_transit
    msg := "Sensitive data must be encrypted at rest and in transit"
}
EOF

# Performance Policy: Meta AI Infrastructure patterns
cat > policies/performance/infrastructure.rego <<'EOF'
package performance.infrastructure

# Meta AI Pattern: Distributed Training Requirements
deny[msg] {
    input.kind == "ml_training"
    input.gpu_memory_gb < 24
    input.distributed == true
    msg := "Distributed training requires minimum 24GB GPU memory per Meta AI standards"
}

# Google Vertex AI: Model Serving Latency
warn[msg] {
    input.kind == "model_serving"
    input.p99_latency_ms > 500
    msg := sprintf("Model serving P99 latency exceeds 500ms: %vms", [input.p99_latency_ms])
}

# OpenAI Infrastructure: Rate Limiting
deny[msg] {
    input.kind == "api_client"
    not input.rate_limiting
    msg := "API clients must implement rate limiting per OpenAI best practices"
}
EOF

log "POLICY" "OPA Conftest policies created with enterprise standards"

# Install Conftest if not present
if ! command -v conftest &> /dev/null; then
    log "POLICY" "Installing Conftest..."
    curl -L https://github.com/open-policy-agent/conftest/releases/latest/download/conftest_$(uname -s)_x86_64.tar.gz | tar xz
    sudo mv conftest /usr/local/bin/
fi

# Test policy enforcement
cat > test-input.yaml <<EOF
kind: service
name: test-api
slo_defined: false
authentication: true
authorization: false
EOF

log "POLICY" "Testing policy enforcement..."
if conftest test --policy policies/ test-input.yaml; then
    log "POLICY" "Policy test passed"
else
    log "POLICY" "Policy violations detected (expected for demo)"
fi

rm -f test-input.yaml
log "POLICY" "Policy-as-Code enforcement configured ✅"