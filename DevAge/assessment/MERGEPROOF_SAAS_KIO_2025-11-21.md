# MergeProof SaaS KIO Audit – 2025-11-21

**Status:** Internal beta – not GA self-serve SaaS

**Authority:** CG (Production Lead) + TAA validation

**Purpose:** Separate track for SaaS readiness (not conflated with pilot service readiness)

## Overview

This KIO audit tracks readiness for the hosted MergeProof CI analysis API (internal beta), separate from the pilot service (guided MergeProof CI Test-Hardening Sprint).

## KIO Scores (Initial - Honest, Adversarial)

### Infrastructure SaaS (infra_saas_nnp)

**Current:** ≈ 0.2

**Rationale:**
- API skeleton exists (`aican/mergeproof/saas/app.py`)
- Core library refactored (`aican/mergeproof/core/`)
- Basic auth implemented (API key)
- Health check endpoint exists
- **Missing:**
  - No deployment behind TLS
  - No load testing
  - No persistent storage (tenants, metrics)
  - No monitoring/alerting beyond health check
  - No CI/CD for SaaS deployment

**Upgrade Rules:**
- Raise to 0.4 when:
  - API deployed behind TLS
  - Has health checks, logging, and minimal auth (✅ done)
  - Basic CI/CD for SaaS deployment
- Raise to 0.6 when:
  - Multi-tenant storage (simple file-based OK for v0)
  - Basic monitoring/alerting
  - Load testing results documented
- Raise to 0.8+ when:
  - Production-ready deployment pipeline
  - Full observability (metrics, logs, traces)
  - Multi-region support (if needed)

### Execution SaaS (execution_saas_nnp)

**Current:** ≈ 0.0

**Rationale:**
- No external API users yet
- No recorded pre/post CI metrics
- No case studies

**Upgrade Rules:**
- Raise to 0.2 when:
  - 1 internal repo using hosted API
  - Basic metrics logged
- Raise to 0.4 when:
  - 2-3 real repos using hosted API
  - Recorded pre/post CI metrics
  - Evidence of value (test stability improvements)
- Raise to 0.6+ when:
  - 5+ paying beta customers
  - Documented case studies with metrics
  - Positive feedback loop (customers reporting value)

## Separation from Pilot Service

**Pilot Service (Guided Sprint):**
- KIO: `DevAge/assessment/MERGEPROOF_KIO_AUDIT_20251121.md`
- Status: Ready for revenue sprint (guided engagements)

**SaaS API (Internal Beta):**
- KIO: This document
- Status: Early development (infra 0.2, execution 0.0)

## Claims Hygiene

All SaaS claims must pass `scripts/verify_claim.py` with `MERGEPROOF_SAAS_CLAIMS_SPEC.yaml`.

**Current framing:**
- "hosted MergeProof CI analysis API (beta)"
- "internal SaaS harness"
- "used inside the MergeProof Test-Hardening Sprint"

**Not yet allowed:**
- "production SaaS"
- "self-serve MergeProof SaaS"
- "GA CI autopilot"

## Readiness Check

See: `DevAge/scripts/mergeproof_saas_readiness_check.py`

This check verifies:
- Core module imports work
- API app boots under `uvicorn` in test environment
- At least one end-to-end test (synthetic payload → "allow" response) passes

## Next Steps

1. Deploy API behind TLS (infra → 0.4)
2. Get 1 internal repo using it (execution → 0.2)
3. Document metrics and iterate (execution → 0.4)
4. Re-evaluate KIO after 2-3 real users

## Notes

- This is a **separate track** from pilot service readiness
- Do not conflate "pilot service readiness" vs "hosted API readiness"
- SaaS is an **extension** of the existing pilot loop, not a replacement
- Monetization: SaaS is an upsell from pilot sprint, not standalone

