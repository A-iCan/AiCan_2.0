# AiCan 2.0 Guardrails Implementation

## Executive Summary

This repository implements a comprehensive, production-grade guardrails system for multi-agent AI coordination, aligned with:

- **NIST AI RMF 1.0** (Governance, Risk Management)
- **Google SAIF** (Secure AI Framework)
- **AWS Bedrock Guardrails** (Content Safety)
- **Meta Purple Llama / Llama-Guard 3** (Secondary Safety Layer)
- **GitHub Security Best Practices** (Supply Chain Security)

## Architecture Overview

```
┌───────────────────────────────────────────────────────────────┐
│                    GitHub Security Layer                      │
├───────────────────────────────────────────────────────────────┤
│ • Secret Scanning + Push Protection                           │
│ • Branch Protection + Merge Queue                             │
│ • CodeQL Security Analysis                                    │
│ • SBOM + Attestation                                          │
│ • CODEOWNERS Required Reviews                                 │
└───────────────────────────────────────────────────────────────┘
                              ▼
┌───────────────────────────────────────────────────────────────┐
│                  Coordination Pattern Loop                    │
├───────────────────────────────────────────────────────────────┤
│ 1. READ: Poll bus for messages (schema v3)                   │
│ 2. ACK: Acknowledge receipt with correlation_id              │
│ 3. EXECUTE: Run directive via allow-listed executor          │
│ 4. STATUS: Post results with pointers (no payloads)          │
└───────────────────────────────────────────────────────────────┘
                              ▼
┌───────────────────────────────────────────────────────────────┐
│                      Safety Guardrails                        │
├───────────────────────────────────────────────────────────────┤
│ Primary:   AWS Bedrock ApplyGuardrail (Input/Output)         │
│ Secondary: Llama-Guard 3 Classifier (Defense-in-depth)       │
│ Execution: Allow-listed commands only (local-shell, gh)      │
│ Storage:   Atomic O_APPEND writes (crash-safe, thread-safe)  │
└───────────────────────────────────────────────────────────────┘
                              ▼
┌───────────────────────────────────────────────────────────────┐
│                    Observability Layer                        │
├───────────────────────────────────────────────────────────────┤
│ • OpenTelemetry (traces, metrics, logs)                      │
│ • Golden Signals (latency, traffic, errors, saturation)      │
│ • SLOs (99.9% availability, P95 < 5s, error rate < 0.1%)    │
│ • Alerting (critical/warning/info tiers)                     │
└───────────────────────────────────────────────────────────────┘
```

## Components Implemented

### 1. CI/CD Pipeline (`CC-1`)

**Files**:
- `.github/workflows/ci.yml` - Comprehensive CI with merge_group support
- `.github/workflows/codeql.yml` - CodeQL security analysis
- `.github/workflows/coordination-dispatch.yml` - v3 schema dispatcher

**Features**:
- Multi-version Python testing (3.10, 3.11)
- Pre-commit hooks (black, isort, flake8)
- Security scanning (bandit, pip-audit)
- Merge queue integration

### 2. Schema v3 + Settings (`CC-2`)

**Files**:
- `aican/common/schema_v3.py` - Pydantic v3 bus schema
- `aican/common/settings.py` - Typed, portable settings
- `.env.example` - Environment template

**Features**:
- Pointers-only architecture (no payloads)
- Idempotency via `idempotency_key`
- Correlation tracking via `correlation_id`
- Priority-based routing (P0-P3)

### 3. Execution Layer (`CC-3`)

**Files**:
- `aican/common/directive_executor.py` - Allow-listed command executor
- `aican/common/bus_writer.py` - Atomic O_APPEND writer
- `aican/common/obs.py` - OpenTelemetry integration
- `tests/test_atomic_write.py` - Concurrency tests

**Features**:
- True atomic writes (O_APPEND + fsync)
- Idempotency cache (prevents duplicate execution)
- Allow-listed execution modes (security)
- OpenTelemetry instrumentation

### 4. Safety Guardrails (`CC-4`)

**Files**:
- `.github/workflows/agent-safety-gate.yml` - AWS Bedrock integration
- `.repo/policies/llama-guard-integration.md` - Llama-Guard 3 guide

**Features**:
- AWS Bedrock `ApplyGuardrail` for inputs/outputs
- Provider-agnostic (works with any LLM)
- Secondary classifier option (Llama-Guard 3)

### 5. Branch Protection (`CC-5`)

**Files**:
- `.repo/policies/branch-protection.md` - Configuration guide

**Features**:
- Required PR reviews (1 approval)
- Required status checks (CI, CodeQL)
- Merge queue enabled
- CODEOWNERS enforcement

### 6. Secret Scanning (`CC-6`)

**Files**:
- `.repo/policies/secret-scanning.md` - Implementation guide

**Features**:
- Push protection (blocks commits with secrets)
- 200+ secret pattern detection
- Bypass logging and audit
- Incident response protocol

### 7. SBOM & Attestation (`CC-7`)

**Files**:
- `.github/workflows/sbom-attestation.yml` - Automated SBOM generation

**Features**:
- CycloneDX SBOM format
- Cryptographic attestation
- Dependency auditing (pip-audit)
- Automatic release attachment

### 8. Llama-Guard 3 (`CC-8`)

**Files**:
- `.repo/policies/llama-guard-integration.md` - Integration guide

**Features**:
- 12-category safety taxonomy
- Input/output classification
- Defense-in-depth strategy
- Self-hosting guide

### 9. Observability (`CC-9`)

**Files**:
- `.repo/policies/observability-golden-signals.md` - Implementation guide
- `aican/common/obs.py` - OTel integration

**Features**:
- Golden Signals (latency, traffic, errors, saturation)
- SLO tracking (99.9% availability, P95 < 5s)
- Prometheus + Jaeger exporters
- Grafana dashboard templates

### 10. Governance (`CC-10`)

**Files**:
- `.github/PULL_REQUEST_TEMPLATE.md` - NIST/SAIF checklist

**Features**:
- NIST AI RMF compliance (GOVERN/MAP/MEASURE/MANAGE)
- SAIF agent risk assessment
- Security checklist
- Observability requirements

## Quick Start

### For Developers

```bash
# 1. Clone and install
git clone https://github.com/A-iCan/AiCan_2.0.git
cd AiCan_2.0
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your settings

# 3. Install pre-commit hooks
pre-commit install

# 4. Run tests
pytest -v

# 5. Create feature branch
git checkout -b feature/your-feature

# 6. Make changes, commit, push
git add .
git commit -m "feat: add feature"
git push origin feature/your-feature

# 7. Create PR (use PR template)
gh pr create --fill

# 8. Enable auto-merge when checks pass
gh pr merge --auto --squash
```

### For Administrators

```bash
# 1. Enable branch protection (via GitHub UI or API)
# See .repo/policies/branch-protection.md

# 2. Enable secret scanning + push protection
# Settings → Code security and analysis → Enable all

# 3. Configure AWS Bedrock Guardrails (optional)
# Add secrets: GUARDRAIL_ID, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY

# 4. Set up observability backend (optional)
# Deploy OpenTelemetry Collector
# Configure OTEL_ENDPOINT in .env
```

## Compliance Matrix

| Framework | Requirement | Implementation |
|-----------|-------------|----------------|
| NIST AI RMF | GOVERN | PR template, CODEOWNERS |
| NIST AI RMF | MAP | Risk assessment in PRs |
| NIST AI RMF | MEASURE | OTel, Golden Signals |
| NIST AI RMF | MANAGE | Guardrails, CI gates |
| Google SAIF | Prompt Injection | Input validation (Bedrock) |
| Google SAIF | Data Poisoning | SBOM, dependency audit |
| Google SAIF | Rogue Actions | Allow-listed executor |
| AWS Best Practices | Content Safety | ApplyGuardrail |
| Meta Purple Llama | Safety Taxonomy | Llama-Guard 3 integration |
| GitHub Security | Supply Chain | CodeQL, secret scanning, SBOM |

## SLOs

| Metric | Target | Measurement |
|--------|--------|-------------|
| Availability | 99.9% | 30-day rolling |
| P95 Latency | ≤ 5s | Per-operation |
| Error Rate | < 0.1% | 30-day rolling |
| Security Scan | 100% pass | Every PR |

## Support & Documentation

- **General Docs**: `.repo/policies/README.md`
- **Branch Protection**: `.repo/policies/branch-protection.md`
- **Secret Scanning**: `.repo/policies/secret-scanning.md`
- **Observability**: `.repo/policies/observability-golden-signals.md`
- **Llama-Guard**: `.repo/policies/llama-guard-integration.md`

## References

- [NIST AI RMF 1.0](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-ai-rmf-10)
- [Google SAIF](https://saif.google/secure-ai-framework)
- [AWS Bedrock Guardrails](https://aws.amazon.com/bedrock/guardrails/)
- [Meta Purple Llama](https://ai.meta.com/llama/purple-llama/)
- [GitHub Security](https://docs.github.com/en/code-security)
