# Standard Operating Procedure - CURRENT VERSION

**Active Version:** SOP v25.1 (OPERATIONAL PROCEDURES)  
**Protocol Version:** SOP v25.0 (Unified Agent Protocol)  
**Effective Date:** 2025-11-07  
**Status:** ACTIVE

---

## Version Hierarchy

| Version | Type | Purpose | Status |
|---------|------|---------|--------|
| **SOP v25.1** | OPERATIONAL | Command-line procedures, scripts, workflows | ✅ ACTIVE |
| **SOP v25.0** | PROTOCOL | Unified Agent Protocol, HITL Architecture | ✅ ACTIVE |
| SOP v24.1 | AMENDMENTS | Post-Phase One amendments | ❌ DEPRECATED |
| SOP v24.0 | BASE | Subscription-First Architecture | ❌ DEPRECATED |

---

## Quick Reference

### For Operational Tasks
**Use:** `docs/sop/SOP_V25_1.md` (OPERATIONAL PROCEDURES)
- Command-line scripts
- Deployment procedures
- Agent management
- Emergency procedures

### For Protocol & Architecture
**Use:** `docs/sop/SOP_V25.md` (Unified Agent Protocol)
- HITL Architecture
- Team Bus coordination
- Task routing
- Quality gates

### For Historical Reference
- `docs/SOP_V24_1_AMENDMENTS.md` - Deprecated amendments
- `SOP_V24.md` - Deprecated base SOP

---

## Key Principles (SOP v25.0)

1. **Human-in-the-Loop (HITL)**: Core agents require human prompts
2. **Subscription-First Routing**: Maximize ROI from $490/mo subscriptions
3. **Team Bus Centralization**: All coordination through Issue #525
4. **Pointers, Not Payloads**: Bus messages contain pointers to artifacts

---

## Operational Checklist (SOP v25.1)

**Before Every Task:**
1. Read Team Bus (#525)
2. Ground claim (Google Ultra)
3. Select model (subscription-first)
4. Post ACK with correlation_id
5. Execute task
6. Post COMPLETE

**Golden Signals:**
- Latency P95: <300ms (target), >330ms (alert), >360ms (rollback)
- Error Rate: <1% (target), >2% (alert), >5% (rollback)
- CPU: <80% (target), >90% (alert), >95% (rollback)

---

**Last Updated:** 2025-11-08  
**Correlation ID:** `sop-current-update-20251108`

---

## Amendments v24.1 (Post–Phase One)

### 1. Required Tools (Updated)

**CRITICAL CLARIFICATION:**
- **Gemini API** (Python library `google-generativeai`) is **REQUIRED** for subscription-first execution ✅ VERIFIED
- **Jules CLI** status: UNVERIFIED (separate validation needed, do NOT assume it exists)

**Required Tool: Gemini API**
- Package: `google-generativeai` (version 0.8.5+)
- Installation: `pip install google-generativeai`
- Authentication: Requires `GEMINI_API_KEY` secret in GitHub Actions
- Features Verified: API authentication, code_execution tool
- Evidence: Phase One Validation Run 19090334903

**Validation Requirement:**
- If Gemini API is unavailable or not authenticated in the runner, **HALT execution** before any task begins
- Validation command: `python3 -c "import google.generativeai; print('OK')"`
- Authentication check: Verify `GEMINI_API_KEY` secret exists in workflow environment

**Metered API Fallback:**
- Only use metered, pay-per-token APIs when subscription-covered tools are unavailable
- Requires explicit budget approval (< $10/day hard ceiling)
- Log all metered API usage to Team Bus #525 for telemetry (NO local bus files)

---

### 2. Quality Gates (Clarified)

**Two-Gate Policy (Enforced in CI/CD):**

#### Performance Gate (Zero-Regression)
- **Purpose:** Block harmful changes that degrade system performance
- **Statistical Significance:** p < 0.01 (alpha threshold)
- **Effect Size:** ≥ 0.00 (no negative regression allowed)
- **Sample Size:** n ≥ 300 per arm (control vs treatment)
- **Test:** Mann-Whitney U test (non-parametric, robust)
- **Action on Failure:** BLOCK merge, require fixes

#### Quality Gate (Material Improvement)
- **Purpose:** Ensure changes add meaningful value
- **Statistical Significance:** p < 0.01 (alpha threshold)
- **Effect Size:** > 0.50 (Cohen's d, medium-to-large effect)
- **Sample Size:** n ≥ 300 per arm (control vs treatment)
- **Test:** Mann-Whitney U test (non-parametric, robust)
- **Action on Failure:** INTEGRATE with caution, document trade-offs

**Implementation:**
- Workflow: `.github/workflows/ave_autovalidation.yml`
- Script: `platform/validation/stat_gate.py`
- Configuration: Repository variables (`ALPHA_THRESHOLD`, `EXPERIMENT_MIN_SAMPLE`)

---

### 3. CONTEXT Framework for Repository-Wide Agent Guide

**Purpose:** Standardize agent behavior across all coordination interfaces

**CONTEXT Principles:**

#### C - Clear and Concise Instructions
- Keep global, always-on guidance only
- No implementation details in agent rules
- Focus on WHAT (outcomes) not HOW (code)

#### O - Operational Processes
- Define workflows and checks
- Do NOT prescribe code implementation
- Point to validated workflows as examples

#### N - Naming and Standards
- **No abbreviations** in agent names (Claude Code 1, not CC1)
- **No abbreviations** in bus messages (correlation_id, not corr_id)
- **Full words** in all documentation and coordination

#### T - Testing and Quality Gates
- Codify the two-gate policy (performance + quality)
- Reference validated workflows (phase-0-validation.yml)
- Require evidence for all claims

#### E - Examples and References
- Point to validated workflows: `docs/*RESULTS*.md`
- Use Phase Zero/One as reference implementations
- Evidence URLs for all patterns

#### X - Expectations and Boundaries
- Agent proposes changes via pull requests
- Human reviews and approves (H0M protocol)
- No autonomous merges without gate passage

#### T - Tools and Dependencies
- Prefer subscription-covered tools (Gemini API ✅ VERIFIED)
- Metered APIs require explicit budget and validation
- Log all tool usage to message bus for telemetry

---

### 4. Bus Compliance (Mandatory Message Structure)

**All messages MUST include:**
- `priority`: "P0", "P1", "P2", or "P3"
- `sop_version`: "v23.0" or "v24.1"
- `type`: "ACK", "STATUS", "DIRECTIVE", "COORDINATION", etc.
- `correlation_id`: Unique identifier for tracking
- `sop_compliance`: Verification block with framework compliance

**Verification Block Structure:**
```json
"sop_compliance": {
  "sop_version": "v24.1",
  "cpp_phase": "ACK|EXECUTE|STATUS",
  "anti_hallucination_check": "PASSED|FAILED",
  "framework_compliance": ["NNP", "F2S2", "H0M", "KASD"],
  "evidence_based": true,
  "exact_metrics": true
}
```

**Non-Compliant Message Handling:**
- Messages missing required fields are **IGNORED** by coordinators
- Logged to `bus/invalid_messages.jsonl` for debugging
- Agent warned to update message format

---

## Implementation Checklist

**Phase One Success Enablements:**

- [x] Gemini API verified in GitHub Actions
- [x] code_execution feature verified
- [x] Authentication pattern verified
- [ ] SOP v24.1 amendments active (this document)
- [ ] ave_autovalidation.yml workflow deployed
- [ ] Subscription-first routing enabled with verified patterns
- [ ] Jules CLI validation (separate effort, if applicable)

---

## Validation Evidence

**Phase One Validation Run:** 19090334903  
**Tests Passed:** 4/4 (100%)  
**Documentation:** docs/PHASE_ONE_RESULTS_COMPLETE.md  
**Verified Adapter:** orchestrator/adapters/gemini_code_execution.py

---

## Next Steps

1. **Merge this SOP amendment** to docs/
2. **Deploy ave_autovalidation.yml** workflow
3. **Update agent-executor.yml** with verified Gemini API patterns
4. **Enable subscription-first routing** in production

---

**Status:** ✅ READY FOR DEPLOYMENT  
**Evidence-Based:** All changes verified with Phase One validation  
**Zero-Regression:** Guardrails in place via quality gates

