# Standard Operating Procedure v24.0 Amendments (Surgical Deltas)

**Authority**: Evidence-Based Adversarial Assessment  
**Purpose**: Harmonize enforcement with policy  
**Correlation**: cursor-2-sop-v24-amendments-1762313900

---

## New Section 1.4 — Source-of-Truth Hierarchy

The orchestrator must treat the following as the strictly ordered sources of truth for operational state:

1. **A signed validation event emitted by a workflow** that directly measures the state in question,
2. **The enterprise dashboard metric** that corroborates the state,
3. **Any agent self-report** (non-authoritative and never sufficient on its own).

**Rationale**: Self-reported agent status is insufficient and leads to operational chaos. Only workflow-measured, signed validation events are authoritative.

**Enforcement**: Orchestrator admission layer MUST check for signed validation events before routing tasks.

---

## Amended Section 2.3 — Zero-Regression Performance Gate

Block the change if the two-arm test with at least three hundred samples per arm yields a p-value below zero point zero one AND the measured effect size is negative or zero.

**Previous**: Unclear threshold or effect size requirement  
**Corrected**: Minimum sample size (n ≥ 300 per arm), alpha = 0.01, block only if effect ≤ 0

**Enforcement**: Auto-validation workflow (`auto_validation.yml`) enforces this gate.

---

## Amended Section 2.4 — Improvement Gate

Approve the change only if the two-arm test with at least three hundred samples per arm yields a p-value below zero point zero one AND the measured effect size exceeds plus zero point five zero.

**Previous**: Unclear minimum effect size  
**Corrected**: Minimum sample size (n ≥ 300 per arm), alpha = 0.01, effect size > +0.50

**Enforcement**: Auto-validation workflow (`auto_validation.yml`) enforces this gate with `--improvement_gate enable` flag.

---

## Amended Section 5 — Tooling Classification

Subscription command line interfaces are **required once validated**. An orchestrator may only route work to a subscription command line interface after the Phase-Zero subscription tooling validation workflow emits a signed green event for that tool. If validation has not yet passed, the orchestrator must either halt or route to a metered application programming interface only when an explicit cost budget token is available and recorded.

**Previous**: Subscription tools marked as "REQUIRED" without validation prerequisite  
**Corrected**: Subscription tools are "required once validated" with explicit Phase-Zero validation gate

**Validation Workflow**: `.github/workflows/phase_0_subscription_validation.yml`

**Signed Event Format**:
```json
{
  "event": "subscription_tooling_validated",
  "gemini_cli": "ok",
  "jules_cli": "ok_or_fail",
  "timestamp": "2025-11-05T03:40:00Z"
}
```

**Routing Logic**:
1. Check for signed validation event for target tool
2. If present and green: Route to subscription command line interface
3. If absent or failed:
   a. Check for cost budget token
   b. If present: Route to metered application programming interface with telemetry
   c. If absent: Halt with clear error message

**Enforcement**: Orchestrator admission layer (`orchestrator/services/subscription_router.py`) enforces this logic.

---

## Summary of Changes

| Section | Change | Impact |
|---------|--------|--------|
| 1.4 (NEW) | Source-of-Truth Hierarchy | Eliminates self-reported agent status |
| 2.3 (AMENDED) | Zero-Regression Gate | Clarifies thresholds (n ≥ 300, α = 0.01, effect ≤ 0) |
| 2.4 (AMENDED) | Improvement Gate | Clarifies thresholds (n ≥ 300, α = 0.01, effect > +0.50) |
| 5 (AMENDED) | Tooling Classification | Adds Phase-Zero validation prerequisite |

**All amendments evidence-based and enforced by workflows.**

---

## Integration Points

### 1. Bus Validator
**File**: `scripts/validate_bus_messages.py`  
**Enforces**: Section 1.4 (no self-reported status without verification field)

### 2. Phase-Zero Validation
**File**: `.github/workflows/phase_0_subscription_validation.yml`  
**Enforces**: Section 5 (subscription tools validated before use)

### 3. Auto-Validation
**File**: `.github/workflows/auto_validation.yml`  
**Enforces**: Sections 2.3 and 2.4 (statistical gates)

### 4. Merge Safety
**File**: `docs/MERGE_SAFETY_PROTOCOL.md`  
**Enforces**: Section 1.4 (evidence-first conflict resolution)

---

## Stop Point

**When to apply these amendments system-wide**:
- Bus compliance exceeds 80 percent (currently 0 percent baseline)
- Phase-Zero validation shows ≥ 90 percent success over 10 consecutive runs
- Auto-validation gate produces pass decisions on baseline branches

**Then**: Graduate to subscription-first routing with signed validation events as authoritative source of truth.

---

**Authority**: Standard Operating Procedure v24.0  
**Evidence**: 820 envelope violations detected in current bus  
**Status**: Amendments ready for integration
