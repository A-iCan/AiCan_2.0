# P0 Claims Hygiene — MergeProof-Specific Rules

**Date:** 2025-11-21  
**Authority:** SOP v25.2 - Anti-Hallucination Protocol  
**Status:** ✅ LOCKED (Canonical)

---

## 1. MergeProof Service Positioning (CANONICAL)

**Current Stage:** **Guided Pilot Service** (paid, limited-availability, human-operated)

**Delivery Mode:** **Human-guided sprint using MergeProof internal tools** (2-4 weeks per engagement)

**Positioning Statement:**
> "MergeProof CI Product Pilot is a **technical productized service** for teams with painful CI and unreliable tests who want a structured, experiment-ready pipeline. It is operated by our team for each customer repo, delivered as a 2-4 week guided sprint."

**Canonical Reference:** `DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION.md` (locked 2025-11-21)

---

## 2. Forbidden Phrases (BLOCKED)

These phrases are **FORBIDDEN** in all MergeProof marketing, sales, and documentation unless explicitly negated (e.g., "MergeProof does NOT...").

### 2.1 Automation Claims (FORBIDDEN)

- ❌ "fully automated CI autopilot"
- ❌ "set-and-forget MergeProof product"
- ❌ "fully autonomous SaaS"
- ❌ "one-click CI solution"
- ❌ "automated test fixing"
- ❌ "zero-touch deployment"

### 2.2 Product Positioning (FORBIDDEN)

- ❌ "self-serve MergeProof"
- ❌ "multi-tenant MergeProof"
- ❌ "general-purpose SaaS"
- ❌ "productized SaaS platform"
- ❌ "enterprise SaaS solution"

### 2.3 Guarantee Claims (FORBIDDEN)

- ❌ "guarantee of revenue uplift"
- ❌ "guarantee of test pass rate"
- ❌ "SLA-backed performance improvements"
- ❌ "100% uptime guarantee"
- ❌ "zero regressions guarantee"

### 2.4 Scope Claims (FORBIDDEN)

- ❌ "ongoing 24/7 support" (unless explicitly in scope)
- ❌ "multi-year maintenance" (unless explicitly in scope)
- ❌ "unlimited revisions"

---

## 3. Allowed Phrases (APPROVED)

These phrases are **APPROVED** for MergeProof positioning and marketing.

### 3.1 Service Type (ALLOWED)

- ✅ "guided pilot service"
- ✅ "human-guided sprint"
- ✅ "technical productized service"
- ✅ "done-with-you CI hardening"
- ✅ "test-hardening sprint"
- ✅ "experiment-readiness service"
- ✅ "operated by our team"

### 3.2 Delivery Mode (ALLOWED)

- ✅ "2-4 week engagement"
- ✅ "scoped sprint"
- ✅ "limited-availability pilot"
- ✅ "paid pilot service"
- ✅ "human-operated service"

### 3.3 Results (ALLOWED)

- ✅ "best-effort results"
- ✅ "bounded by repository's existing code quality"
- ✅ "structured experiment-ready pipeline"
- ✅ "before/after metrics report"
- ✅ "CI health improvements"

### 3.4 Scope Boundaries (ALLOWED)

- ✅ "per-repository engagement"
- ✅ "one-time sprint delivery"
- ✅ "limited to SOW scope"
- ✅ "not included: ongoing 24/7 support"
- ✅ "not included: multi-year maintenance"

---

## 4. Verification Rules (ENFORCED)

All MergeProof claims must pass `scripts/verify_claim.py` with MergeProof-specific checks:

### 4.1 Service Definition Check

**Rule:** `MERGEPROOF_SERVICE_DEFINITION.md` must exist and include:
- ✅ Explicit "Status" section with "Guided Pilot Service" positioning
- ✅ Explicit "What MergeProof Does NOT Claim" section
- ✅ Forbidden phrases appear ONLY in negated context

**Enforcement:** `verify_claim.py --mergeproof` (or strict mode)

### 4.2 Marketing Material Check

**Rule:** All public-facing MergeProof materials must:
- ✅ Use allowed phrases from Section 3
- ❌ Not contain forbidden phrases from Section 2 (unless negated)
- ✅ Reference canonical service definition

**Enforcement:** Manual review + `verify_claim.py` scan

### 4.3 Experiment Claims Check

**Rule:** All monetization experiment claims must:
- ✅ Reference experiments in `EXPERIMENTS_MERGEPROOF.yaml`
- ✅ Match experiment status (candidate vs. production)
- ✅ Include sample size disclaimers (n<30 = "pilot data", n≥30 = "validated")

**Enforcement:** `verify_claim.py` + Scientific Gate CI

---

## 5. Implementation Checklist

- [x] **Canonical service definition locked** (`MERGEPROOF_SERVICE_DEFINITION.md` updated 2025-11-21)
- [x] **verify_claim.py extended** with MergeProof-specific forbidden/allowed phrases
- [ ] **Marketing materials audited** (pending: landing page, sales copy, pricing doc)
- [ ] **Sales playbook updated** with approved phrases
- [ ] **CI enforcement wired** (Scientific Gate Guardrail 10/10b)

---

## 6. Change Control

**Authority:** CG (Research & Monetization Lead) + CU (Implementation & Ops)

**Updates:** This document can only be updated via:
1. Adversarial analysis identifying gaps
2. Evidence-based rationale (e.g., n≥30 validation data)
3. CG/CU approval
4. Update to `MERGEPROOF_SERVICE_DEFINITION.md` if positioning changes

---

**Status:** ✅ **LOCKED** — MergeProof claims hygiene rules established and enforced.

