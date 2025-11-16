# CG Research Blueprint Template (E1-v1)

**Purpose:** Standardized template for CG research outputs to improve actionability and reduce time-to-insight.

**Applies to:** CG directives with `intent='cg.research.*'` or substantial research requests (>100 words)

**Skip for:** Trivial tactical questions (<50 words)

---

## Template Structure

### 1. Executive Summary

**Purpose:** Provide immediate value - user should be able to act on this section alone.

```markdown
# CG Research Output: [Topic]

## Executive Summary
- **Key Finding:** [1-2 sentence actionable insight that directly answers the directive]
- **Confidence:** [High (>80%) | Medium (60-80%) | Low (<60%)]
- **Recommended Action:** [Specific next step with effort estimate]
- **Time to Value:** [Estimated hours/days to implement recommended action]
- **Risk Level:** [Low | Medium | High - key risks if recommendation is followed]
```

**Example:**
```markdown
## Executive Summary
- **Key Finding:** v3 bus schema is solid, but needs explicit event types and causation tracking for complex workflows.
- **Confidence:** High (90%) - based on industry standards (CloudEvents, CQRS patterns) and AiCan's current usage patterns.
- **Recommended Action:** Add `event_type`, `intent`, `causation_id` fields to v3.1 schema (effort: 2-4 hours).
- **Time to Value:** 4-6 hours (includes testing and migration guide).
- **Risk Level:** Low - backward compatible with v3; only new fields are optional.
```

---

### 2. Analysis (Detailed Findings)

**Purpose:** Provide depth for readers who need to understand the "why" behind recommendations.

```markdown
## Analysis

### Context
[What problem/question was researched? What's the current state?]

### Methodology
[How was research conducted? Sources consulted? Frameworks applied?]

### Findings
[Detailed research results, organized by theme/category]

1. **Finding 1:** [Description]
   - **Evidence:** [Data, references, quotes]
   - **Implications:** [What this means for AiCan]

2. **Finding 2:** [Description]
   - ...
```

---

### 3. Patterns Identified

**Purpose:** Extract reusable knowledge that applies beyond this specific task.

```markdown
## Patterns Identified

### Pattern 1: [Name]
- **Description:** [What is this pattern?]
- **Evidence:** [Where was this pattern observed? References?]
- **Applicability:** [When should this pattern be used?]
- **Risks/Limitations:** [Known drawbacks or failure modes]
- **Implementation Notes:** [Key considerations for applying this pattern]

### Pattern 2: [Name]
- ...
```

**Example:**
```markdown
### Pattern: Event-Driven Schema Versioning
- **Description:** Use explicit schema version fields + optional new fields for backward compatibility.
- **Evidence:** CloudEvents spec, AWS EventBridge, Google Cloud Pub/Sub all use this approach.
- **Applicability:** When evolving message schemas in production systems with multiple consumers.
- **Risks/Limitations:** Requires discipline to never break existing fields; optional fields can lead to "drift" if not validated.
- **Implementation Notes:** Use schema validators at bus ingestion; maintain migration guides; deprecate old versions explicitly.
```

---

### 4. Recommendations (Prioritized)

**Purpose:** Clear action items ranked by impact vs. effort.

```markdown
## Recommendations (Prioritized)

### Priority 1: [Must Have]
1. **[Action]** - [Rationale] - **Effort:** [S/M/L] - **Impact:** [Low/Med/High]
2. ...

### Priority 2: [Should Have]
1. **[Action]** - [Rationale] - **Effort:** [S/M/L] - **Impact:** [Low/Med/High]
2. ...

### Priority 3: [Nice to Have]
1. **[Action]** - [Rationale] - **Effort:** [S/M/L] - **Impact:** [Low/Med/High]
```

**Effort Scale:**
- **S (Small):** < 4 hours
- **M (Medium):** 4-16 hours (1-2 days)
- **L (Large):** > 16 hours (3+ days)

**Example:**
```markdown
### Priority 1: Must Have
1. **Add `event_type` field to v3.1 schema** - Enables machine-parseable event taxonomy - **Effort:** S - **Impact:** High
2. **Implement schema validator with v3.1 support** - Catches malformed messages at ingestion - **Effort:** M - **Impact:** High

### Priority 2: Should Have
1. **Add `causation_id` for fan-out scenarios** - Supports complex workflows - **Effort:** S - **Impact:** Medium
2. **Create migration guide (v3 → v3.1)** - Eases adoption - **Effort:** S - **Impact:** Medium
```

---

### 5. Experiments Suggested

**Purpose:** Turn hypotheses into testable experiments with clear success criteria.

```markdown
## Experiments Suggested

### Experiment: [Name]
- **Experiment ID:** [E-###]
- **Hypothesis:** [If X, then Y because Z]
- **Success Criteria:** [Measurable outcome with target]
- **Duration:** [Days/weeks]
- **Rollback Trigger:** [Conditions that trigger immediate rollback]
- **Owner:** [CG/CU/CC/USER]

```

**Example:**
```markdown
### Experiment: v3.1 Schema Rollout
- **Experiment ID:** E2-schema-v3.1-rollout
- **Hypothesis:** If we add `event_type` and `intent` fields to v3.1, then message routing clarity will improve (measured by reduction in "unknown intent" errors).
- **Success Criteria:**
  - Zero schema validation failures (G3) after 7 days
  - ≥80% of new messages use `event_type` field within 14 days
  - User reports "clearer message semantics" in feedback
- **Duration:** 14 days
- **Rollback Trigger:** >5 schema validation failures OR user requests rollback
- **Owner:** CC (schema changes), CG (monitoring)
```

---

### 6. References & Pointers

**Purpose:** Link to full artifacts and supporting materials.

```markdown
## References

### Primary Artifacts
- **Full Research Report:** [Pointer to detailed document]
- **Code/Schema Changes:** [PR links, file paths]
- **Related Experiments:** [Links to experiment tracking]

### External References
- [Source 1]: [URL/citation]
- [Source 2]: [URL/citation]

### Internal References
- [Related AiCan doc/pattern]: [Path]
```

---

## Usage Guidelines

### When to Use This Template

**✅ USE for:**
- Research directives with `intent='cg.research.*'`
- Substantial analysis requests (>100 words)
- Strategic decision support
- Pattern mining / best practices research
- Monetization ideation (M3 R&D Radar)

**❌ SKIP for:**
- Trivial tactical questions (<50 words)
  - Example: "What's the current schema version?" → Just answer directly
- Quick clarifications
  - Example: "Confirm priority semantics" → Brief response, no template
- Urgent P0/P1 issues (use concise format)

### Template Flexibility

**Core Sections (Required):**
1. Executive Summary (always)
2. Recommendations (always)

**Optional Sections (Use as needed):**
- Analysis (include if research was non-trivial)
- Patterns Identified (include if reusable patterns emerged)
- Experiments Suggested (include if hypotheses warrant testing)
- References (include if multiple sources consulted)

### Quality Checks

Before posting research output, verify:
- [ ] Executive Summary is standalone actionable (user could act on it alone)
- [ ] Confidence level is honest and evidence-based
- [ ] Recommendations are prioritized and effort-estimated
- [ ] At least one specific next action is clear
- [ ] Pointers link to all detailed artifacts

---

## Metrics & Success Tracking

**This template is part of Experiment E1-research-blueprint-v1.**

**Tracked Metrics:**
- **P2 (Time to Insight):** Hours from directive to actionable STATUS
- **G1 (Actionability):** % of outputs rated ≥4/5 by user
- **G3 (Malformed Messages):** Count of schema validation failures

**Success Criteria (14-day evaluation):**
- P2 improves ≥20% vs baseline (first 3 research tasks)
- G1 ≥85% actionable
- G3 = 0 malformed messages

**Measurement:**
- User rates each research output 1-5 after reviewing
- Time stamps tracked via bus messages (`directive.ts` → `status.ts`)
- Schema validator logs checked weekly

---

## Version History

- **v1 (2025-11-16):** Initial template based on adversarial review of bus schema design
- Future versions will incorporate learnings from E1 experiment

---

## Template Metadata

```json
{
  "template_id": "cg-research-blueprint-v1",
  "experiment_id": "E1-research-blueprint-v1",
  "owner": "CG",
  "status": "active",
  "created": "2025-11-16",
  "applies_to": ["intent='cg.research.*'", "substantial_directives"],
  "skip_for": ["trivial_questions", "urgent_p0_p1"]
}
```
