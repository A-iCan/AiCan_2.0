# Standard Operating Procedure v24.1 Amendments (Post-Phase One)

**Version**: v24.1  
**Effective Date**: 2025-11-05  
**Authority**: Evidence-Based, Phase One Validation Complete  
**Correlation**: cursor-2-sop-v24-1-amendments-1762314000

---

## Amendments v24.1 (Post-Phase One)

### 1. Required Tools (Updated)

The Gemini command line interface and the Jules command line interface are REQUIRED for subscription-first execution.

**Policy Change**: Previously marked as "required once validated," now elevated to REQUIRED based on Phase One validation evidence.

**Enforcement**:
- If either tool is unavailable or not authenticated in the runner, HALT execution before any task begins.
- Workflows MUST emit signed validation events confirming tool availability and authentication.
- Orchestrator MUST check for signed validation events before routing tasks.

**Evidence**: 
- Phase-Zero validation workflow: `.github/workflows/phase_0_subscription_validation.yml`
- Gemini adapter: `orchestrator/adapters/gemini_code_execution.py`
- Detection helper: `scripts/google_gemini_cli.py`
- Phase-Zero results: `docs/PHASE_ZERO_RESULTS.md`

**Rationale**: Phase One validation confirmed Gemini command line interface works in GitHub Actions with proper configuration. Zero marginal cost justifies hard requirement.

---

### 2. Quality Gates (Clarified)

Two distinct gates with explicit thresholds:

#### Performance Gate (Zero-Regression)
- **Threshold**: Statistical significance < 0.01 AND effect size ≥ 0.00
- **Purpose**: Block harmful changes
- **Action**: Block merge if p-value < 0.01 AND effect size < 0
- **Minimum Sample**: n ≥ 300 per arm

#### Quality Gate (Material Improvement)
- **Threshold**: Statistical significance < 0.01 AND effect size > 0.50
- **Purpose**: Approve meaningful improvements
- **Action**: Approve only if p-value < 0.01 AND effect size > +0.50
- **Minimum Sample**: n ≥ 300 per arm

**Enforcement**: 
- Auto-validation workflow: `.github/workflows/auto_validation.yml`
- Statistical analyzer: `aican/platform/validation/statistical_analyzer.py`
- Repository variables: `ALPHA_THRESHOLD=0.01`, `EXPERIMENT_MIN_SAMPLE=300`

**Rationale**: Clarifies thresholds to prevent ambiguous gate decisions. Two-gate system separates "do no harm" from "meaningful benefit."

---

### 3. CONTEXT Framework for Repository-Wide Agent Guide

All agent guidance documents (CLAUDE.md, AGENTS.md, etc.) MUST follow CONTEXT framework:

#### Clear and Concise Instructions
- Keep global, always-on guidance only
- No ambiguous or contradictory directives
- Single interpretation required

#### Operational Processes
- Define workflows and checks
- Do NOT prescribe code implementation
- Point to workflow files as authoritative processes

#### Naming and Standards
- NO abbreviations in agent names or bus messages
- Full words required (Claude Code, not CC; Cursor, not CU)
- Standard Operating Procedure versions must match pattern: v24.1

#### Testing and Quality Gates
- Codify the two-gate policy (zero-regression + material improvement)
- Explicit thresholds documented
- Workflow enforcement required

#### Examples and References
- Point to validated workflows
- Reference `docs/*Results.md` for evidence
- Include line numbers for traceability

#### Expectations and Boundaries
- Agent proposes; human reviews via Pull Request
- No autonomous merging (10 percent human expertise gate)
- Clear escalation paths for ambiguous cases

#### Tools and Dependencies
- Prefer subscription command line interfaces (zero marginal cost)
- Metered application programming interfaces require explicit budget and validation
- Phase-Zero validation MUST pass before tool use

**Enforcement**: Agent guidance documents audited quarterly for CONTEXT compliance.

**Rationale**: CONTEXT framework prevents ambiguous guidance and ensures agent clarity.

---

### 4. Bus Compliance (Mandatory Fields)

All messages MUST include:
- `priority` (P0, P1, or P2)
- `sop` (Standard Operating Procedure version, e.g., v24.1)
- `type` (message type)
- `correlation_id` (unique identifier for tracing)
- `verification` block (mvg_timestamp, freshness_seconds)

**Enforcement**:
- Bus validator: `scripts/validate_bus_messages.py`
- Admission gate: `.github/workflows/bus-compliance.yml`
- Non-compliant messages: REJECTED (zero tolerance)

**Evidence**: Bus validator detected 820 invalid envelopes (99.3 percent non-compliance baseline). Strict enforcement prevents operational chaos.

**Rationale**: Structured bus messages enable audit trails and prevent contradictory status claims.

---

## Summary of Changes

| Amendment | Impact | Evidence |
|-----------|--------|----------|
| Required Tools | Gemini and Jules command line interfaces now REQUIRED | Phase One validation passed |
| Quality Gates | Explicit thresholds (p < 0.01, effect thresholds) | Auto-validation workflow |
| CONTEXT Framework | Agent guidance standardized | CONTEXT compliance audit |
| Bus Compliance | Mandatory fields enforced | 820 violations detected |

**All amendments evidence-based and enforceable via workflows.**

---

## Stop Point (Avoid Over-Engineering)

Stop after:
1. ✅ Standard Operating Procedure v24.1 is merged
2. ✅ Auto-validation gate is active (merge-blocking)
3. ✅ Phase-One results document is in docs

**At that point**: Rapid experimentation with guardrails active, zero regression enforced by gate.

**Do NOT proceed to**: Complex dashboards, agent self-healing, or speculative features until stop point criteria met and validated.

---

**Authority**: Standard Operating Procedure v24.1  
**Effective**: 2025-11-05  
**Evidence**: Phase One validation complete, 820 bus violations detected, statistical gates implemented

