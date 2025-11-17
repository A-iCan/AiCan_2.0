# AiCan CG Architecture Decisions – v3 Adversarial Review

**Date:** 2025-11-16
**Status:** PROPOSED
**Reviewers:** CC (Claude Code), User

---

## Executive Summary

This document captures the refined bus schema and experimentation framework after adversarial review. Key changes focus on making the "Scientific Method" framework **mechanically enforceable** rather than philosophical, and scoping experiments to what's immediately actionable.

---

## 1. Bus & Schema Refinements

### 1.1 KEEP: Core v3 Envelope

The following fields remain as-is:
- `schema`: Version identifier (e.g., "v3")
- `kind`: Message type (DIRECTIVE, STATUS, ACK, ERROR, QUERY, RESPONSE)
- `source`: Originating system/agent
- `role`: Agent role (CU, CG, daemon, etc.)
- `from`: Sender identifier
- `to`: Recipient(s)
- `correlation_id`: Workflow/session identifier
- `idempotency_key`: Unique message identifier
- `priority`: 0-9 (with refined semantics below)
- `ts`: ISO 8601 timestamp
- `pointers`: Array of file/URL references
- `meta`: Extensible metadata

### 1.2 INTEGRATE: New Fields

**1.2.1 event_type (REQUIRED)**
```jsonc
{
  "event_type": "cg.status.research_blueprint",
  // Format: <agent>.<kind>.<subtype>
  // Examples:
  // - "cg.status.research_blueprint"
  // - "cu.directive.monetization_radar"
  // - "daemon.error.validation_failed"
}
```

**Rationale:** Provides machine-parseable event taxonomy beyond free-form `kind`.

**1.2.2 intent (OPTIONAL)**
```jsonc
{
  "intent": "cg.research.monetization",
  // Semantic routing hint
  // Examples:
  // - "cg.research.monetization"
  // - "cu.code.review"
  // - "daemon.monitor.guardrails"
}
```

**Rationale:** Enables capability-based routing without encoding logic in `to` field strings.

**1.2.3 causation_id (OPTIONAL)**
```jsonc
{
  "correlation_id": "workflow-abc-123",  // Logical workflow/session
  "causation_id": "msg-xyz-456"          // Specific parent message that caused this
}
```

**Rationale:** Supports fan-out scenarios where one DIRECTIVE spawns multiple children.

**1.2.4 data (OPTIONAL)**
```jsonc
{
  "data": {
    "summary": "Quick actionable insight",
    "metrics": {"G1_actionability": 0.85},
    "key_finding": "..."
  },
  "pointers": [
    {"type": "full_report", "url": "file://..."}
  ]
}
```

**Rationale:** Small structured payloads (<2-4KB) improve observability; keep `pointers` for large artifacts.

### 1.3 Updated v3 Schema (Complete Example)

```jsonc
{
  "schema": "v3.1",
  "event_type": "cg.status.research_blueprint",
  "kind": "STATUS",
  "source": "aican.orchestrator.cg",
  "role": "CG",
  "from": "cg-instance-1",
  "to": ["CU", "USER"],
  "correlation_id": "workflow-2025-11-16-001",
  "causation_id": "directive-msg-456",
  "idempotency_key": "cg-status-20251116-181500-abc",
  "priority": 5,
  "intent": "cg.research.monetization",
  "ts": "2025-11-16T18:15:00Z",
  "body": "Research completed: 3 high-confidence patterns identified",
  "data": {
    "summary": "Found 3 monetization opportunities with >70% confidence",
    "metrics": {
      "P2_time_to_insight_hours": 2.5,
      "G1_actionability_score": 0.87
    }
  },
  "pointers": [
    {
      "type": "research_report",
      "path": "/research/outputs/monetization-analysis-20251116.md",
      "format": "markdown",
      "size_kb": 45
    }
  ],
  "meta": {
    "experiment_id": "E1-research-blueprint-v1",
    "model_used": "claude-sonnet-4-5",
    "cost_usd": 0.12
  }
}
```

---

## 2. Priority Semantics (3-Tier System)

### 2.1 Codified Mapping

| Range | Tier | SLO (P95) | Use Cases | Preemption |
|-------|------|-----------|-----------|------------|
| 0-3 | Background/Batch | < 1 hour | Research, pattern mining, analytics | Cannot preempt |
| 4-6 | Normal/Interactive | < 5s | Standard directives, status updates | Can preempt 0-3 |
| 7-9 | P0/P1 Critical | < 1s | Production incidents, security alerts | Can preempt all; requires justification |

### 2.2 Enforcement Rules

1. **Default priority:** 5 (normal/interactive)
2. **Priority 7-9 requires:**
   - `meta.escalation_reason` field
   - Approval in `meta.approved_by` (for automated systems)
3. **Rate limiting:**
   - P0/P1 (7-9): Max 5% of total messages/day
   - If exceeded, auto-downgrade to 6 with warning

### 2.3 Implementation

```python
# aican/bus/priority.py
from enum import IntEnum

class PriorityTier(IntEnum):
    BACKGROUND_MIN = 0
    BACKGROUND_MAX = 3
    NORMAL_MIN = 4
    NORMAL_MAX = 6
    CRITICAL_MIN = 7
    CRITICAL_MAX = 9

PRIORITY_SLO_MS = {
    PriorityTier.BACKGROUND_MAX: 3600000,  # 1 hour
    PriorityTier.NORMAL_MAX: 5000,         # 5s
    PriorityTier.CRITICAL_MAX: 1000        # 1s
}

def validate_priority(priority: int, meta: dict) -> tuple[bool, str]:
    """Validate priority and check for required escalation metadata."""
    if priority >= 7 and "escalation_reason" not in meta:
        return False, "Priority 7-9 requires meta.escalation_reason"
    return True, ""
```

---

## 3. Guardrails & Baseline Metrics

### 3.1 Guardrail KPIs (G1-G3)

**G1: CG Response Actionability**
- **Metric:** % of CG responses rated "actionable" (1-5 scale, ≥4 is actionable)
- **Baseline:** To be established (track first 30 responses)
- **Threshold:** No worse than -15% vs baseline
- **Measurement:** User rating after each substantial CG output

**G2: Rollback Events**
- **Metric:** # of "WTF moments" or manual rollbacks per week
- **Baseline:** 0 (clean slate)
- **Threshold:** ≤2 per week
- **Measurement:** Count of `kind=ERROR` with `meta.rollback_required=true`

**G3: Malformed Messages**
- **Metric:** # of schema validation failures per week
- **Baseline:** 0
- **Threshold:** 0 (strict)
- **Measurement:** Schema validator failures in bus ingestion

### 3.2 Performance Metrics (P1-P3)

**P1: CG Response Latency**
- **Metric:** P95 end-to-end time from DIRECTIVE to STATUS
- **Target:** ≤5s for normal priority, ≤1s for critical
- **Measurement:** `(status.ts - directive.ts)` at P95

**P2: Time to Insight**
- **Metric:** Hours from research directive to actionable recommendation
- **Baseline:** To be measured (first 10 research tasks)
- **Target:** ≥20% improvement vs baseline after E1 implementation

**P3: Experiment Cycle Time**
- **Metric:** Days from experiment proposed to shipped/rolled back
- **Target:** ≤7 days for small experiments, ≤14 days for medium

---

## 4. Experiment Object Schema

### 4.1 First-Class Experiment Definition

```jsonc
{
  "experiment_id": "E1-research-blueprint-v1",
  "name": "CG Research Blueprint Template",
  "owner": "CG",
  "status": "proposed",  // proposed | running | paused | completed | rolled_back
  "hypothesis": "Standardized blueprints improve actionability and reduce time-to-insight for substantial research directives.",
  "metrics": {
    "primary": ["P2_time_to_insight"],
    "guardrails": ["G1_actionability", "G3_malformed_messages"]
  },
  "success_criteria": {
    "P2_time_to_insight": {
      "target": ">= 20% improvement vs baseline",
      "baseline_value": null,  // To be measured
      "current_value": null,
      "sample_size": 10
    },
    "G1_actionability": {
      "target": "no worse than -10% vs baseline",
      "baseline_value": null,
      "current_value": null,
      "sample_size": 30
    }
  },
  "start_ts": null,
  "end_ts": null,
  "decision_ts": null,
  "decision": null,  // keep | integrate | omit
  "nnp_score": null,  // Net New Positive: (pos_evidence - neg_evidence) / total
  "metadata": {
    "scope": "CG directives with intent='cg.research.*'",
    "rollback_trigger": "G1_actionability < -15% OR G2_rollbacks > 2/week",
    "duration_days": 14
  }
}
```

### 4.2 Experiment Lifecycle

```
proposed → running → [paused] → completed → {keep | integrate | omit}
                    ↓
                 rolled_back → omit
```

**State transitions:**
1. **proposed → running:** Baseline measured, start_ts set
2. **running → paused:** Temporary halt (e.g., blocking issue)
3. **running → completed:** End criteria met (duration or sample size)
4. **running → rolled_back:** Guardrail threshold violated
5. **completed → decision:** Evaluate NNP score, decide keep/integrate/omit

---

## 5. Approved Experiments

### 5.1 E1: CG Research Blueprint (KEEP & IMPLEMENT NOW)

**Status:** Approved for immediate implementation
**Scope:** All CG directives with `intent` matching `cg.research.*`

**Template Structure:**
```markdown
# CG Research Output: [Topic]

## Executive Summary
- **Key Finding:** [1-2 sentence actionable insight]
- **Confidence:** [High/Medium/Low]
- **Recommended Action:** [Specific next step]
- **Time to Value:** [Estimated hours/days to implement]

## Analysis
[Detailed research findings]

## Patterns Identified
1. **Pattern Name:** [Description]
   - **Evidence:** [Supporting data/references]
   - **Applicability:** [When to use]
   - **Risks:** [Known limitations]

## Recommendations (Prioritized)
1. **[Action]** - [Rationale] - [Effort: S/M/L]
2. ...

## Experiments Suggested
- **Experiment ID:** [E-XXX]
- **Hypothesis:** [If X, then Y]
- **Success Criteria:** [Measurable outcome]

## References
- [Pointers to full reports, docs, code]
```

**Experiment Spec:**
```jsonc
{
  "experiment_id": "E1-research-blueprint-v1",
  "name": "CG Research Blueprint Template",
  "owner": "CG",
  "status": "running",
  "hypothesis": "Standardized blueprints improve actionability (G1) and reduce time-to-insight (P2) for research directives.",
  "metrics": {
    "primary": ["P2_time_to_insight"],
    "guardrails": ["G1_actionability", "G3_malformed_messages"]
  },
  "success_criteria": {
    "P2_time_to_insight": {
      "target": ">= 20% improvement vs baseline",
      "baseline_value": null,
      "sample_size": 10
    },
    "G1_actionability": {
      "target": ">= 85% rated actionable (score ≥4/5)",
      "baseline_value": null,
      "sample_size": 30
    }
  },
  "metadata": {
    "scope": "intent='cg.research.*' OR substantial directives (>100 words)",
    "skip_for": "Trivial tactical questions (<50 words)",
    "rollback_trigger": "G1 < 70% OR G3 > 0",
    "duration_days": 14
  }
}
```

### 5.2 E3: Pattern Library (KEEP - SCOPE DOWN)

**Status:** Approved with constraints
**Scope:** 3-5 core patterns only, expand incrementally

**Initial Patterns (Phase 1):**
1. **Research Blueprint Agent** (E1)
2. **Monetization Ideation for CRM-like Products** (M3)
3. **Experiment Definition & Guardrails** (this doc)

**Growth Rule:** Add new pattern only after ≥3 repeated uses of similar logic.

**Storage:** `/patterns/ai-crm-patterns.md` (existing, to be refined)

---

## 6. Monetization Experiments

### 6.1 M3: R&D Radar (FIRST WEDGE - DOGFOOD)

**Status:** Approved as first monetization experiment
**Approach:** Dogfooding on AiCan itself before external customers

**Value Proposition:**
- Automated scanning of repos/issues/notes for high-ROI opportunities
- Weekly digest of "what's working, what's not, what's next"
- Pattern recognition across experiments

**Phase 1 (Internal):**
```jsonc
{
  "experiment_id": "M3-rnd-radar-internal-v1",
  "name": "R&D Radar - AiCan Dogfooding",
  "owner": "CG",
  "status": "proposed",
  "hypothesis": "Automated R&D scanning surfaces 2-3 high-value insights per week that would otherwise be missed.",
  "metrics": {
    "primary": ["insights_surfaced_per_week", "insights_acted_on_per_month"],
    "guardrails": ["false_positive_rate"]
  },
  "success_criteria": {
    "insights_surfaced_per_week": {
      "target": ">= 2 rated 'valuable' by user",
      "sample_size": 4  // 4 weeks
    },
    "insights_acted_on_per_month": {
      "target": ">= 3 converted to experiments or features",
      "sample_size": 2  // 2 months
    },
    "false_positive_rate": {
      "target": "< 30%",
      "definition": "Insights rated 'noise' or 'already known'"
    }
  },
  "metadata": {
    "scope": "AiCan_2.0 repo, GitHub issues, /DevAge/notes",
    "frequency": "Weekly digest",
    "rollback_trigger": "false_positive_rate > 50% OR user requests stop",
    "duration_days": 60
  }
}
```

**Phase 2 (External):** Only after internal validation succeeds (NNP ≥ 0.70)

### 6.2 M1 & M2: DEFER

**M1 (AI Experiment PM):** North Star, not near-term product. Revisit after AiCan dogfooding succeeds.

**M2 (Agent Quality Auditor):** Defer until concrete contact-center partner with data + integration path emerges.

---

## 7. Implementation Roadmap

### Phase 1: Schema & Guardrails (Week 1)
- [ ] Update bus schema to v3.1 (add `event_type`, `intent`, `causation_id`, `data`)
- [ ] Implement schema validator with v3.1 support
- [ ] Create priority validation logic (`aican/bus/priority.py`)
- [ ] Define baseline measurement plan for G1-G3, P1-P3
- [ ] Create experiment tracking structure (`/experiments/active/`, `/experiments/completed/`)

### Phase 2: E1 Implementation (Week 1-2)
- [ ] Implement CG Research Blueprint template in orchestrator
- [ ] Add `intent`-based routing for `cg.research.*`
- [ ] Create first 3 research tasks to establish baseline
- [ ] Collect G1 actionability ratings (1-5 scale)
- [ ] Measure P2 time-to-insight

### Phase 3: Pattern Library (Week 2-3)
- [ ] Refine `/patterns/ai-crm-patterns.md` with 3 core patterns
- [ ] Add pattern references to E1 blueprint outputs
- [ ] Track pattern reuse frequency

### Phase 4: M3 Internal (Week 3-4+)
- [ ] Build R&D Radar scanner for AiCan repo
- [ ] Generate first weekly digest
- [ ] Collect user feedback on insights
- [ ] Measure false positive rate
- [ ] Iterate based on feedback

---

## 8. Decision Criteria (KIO Framework)

After 14-30 days of running experiments:

**KEEP (NNP ≥ 0.70):**
- Deploy to production
- Strengthen & document
- Add to standard operating procedures

**INTEGRATE (NNP 0.40-0.69):**
- Adapt based on learnings
- Run extended test (another 14 days)
- Conditional use (e.g., only for certain intents)

**OMIT (NNP < 0.40):**
- Rollback changes
- Archive experiment
- Document learnings in `/experiments/completed/[id]-omitted.md`

**NNP Calculation:**
```
NNP = (Positive Evidence Count - Negative Evidence Count) / Total Evidence Count

Positive Evidence:
- G1 actionability score ≥4/5
- P2 improvement vs baseline
- User voluntary praise/adoption

Negative Evidence:
- G2 rollback events
- G3 schema failures
- User complaints or manual overrides
```

---

## 9. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| E1 blueprint too rigid, slows trivial queries | Medium | Medium | Scope to `intent=cg.research.*` only; skip for <50 word queries |
| Schema changes break existing parsers | Low | High | Version schema as v3.1; support v3 fallback for 30 days |
| M3 generates noise without value | Medium | Medium | Start internal-only; measure false positive rate; kill if >50% |
| Priority inflation (all messages → 9) | High | Medium | Enforce `escalation_reason` requirement; rate limit P0/P1 to 5% |

---

## 10. Success Indicators (30-day checkpoint)

**Minimum Viable Success:**
1. E1 blueprint used for ≥10 research directives
2. G1 actionability ≥75% (vs hypothetical baseline ~60%)
3. G2 rollbacks ≤2 total
4. G3 malformed messages = 0
5. P2 time-to-insight measurably tracked (even if not improved yet)

**Stretch Goals:**
1. E1 blueprint improves P2 by ≥20%
2. M3 R&D Radar surfaces ≥2 valuable insights/week
3. Pattern library referenced in ≥50% of E1 outputs

---

## Appendices

### A. v3 → v3.1 Migration Guide
```python
# Old v3 message
old_msg = {
    "schema": "v3",
    "kind": "STATUS",
    "from": "cg-1",
    "body": "Research complete",
    "pointers": [{"path": "/research/output.md"}]
}

# New v3.1 message
new_msg = {
    "schema": "v3.1",
    "event_type": "cg.status.research_blueprint",  # NEW
    "kind": "STATUS",
    "from": "cg-1",
    "intent": "cg.research.monetization",  # NEW (optional)
    "body": "Research complete: 3 patterns identified",
    "data": {  # NEW (optional)
        "summary": "Found 3 high-confidence monetization opportunities",
        "metrics": {"P2_time_to_insight_hours": 2.5}
    },
    "pointers": [{"path": "/research/output.md", "type": "research_report"}]
}
```

### B. Experiment Template
See `Experiment Object Schema` (§4.1) for complete template.

### C. References
- Team Bus Protocol: `.claude/commands/bus.md`
- SOP v25.1: `.claude/UNIFIED_SOP_V25_1.md`
- Original analysis: (this adversarial review document)
