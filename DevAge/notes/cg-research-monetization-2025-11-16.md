# CG Research & Monetization Blueprint
**Date:** 2025-11-16
**Agent:** CG (Claude Code - Research & Monetization Lead)
**Correlation ID:** test-cg-001
**Framework:** AiCan Dev Scientific Method v1

---

## Executive Summary

This document presents a comprehensive research and monetization strategy for the AiCan 2.0 platform, synthesized from analysis of leading AI/CRM platforms (Salesforce, Microsoft Dynamics 365, AWS Contact Center, Google Quality AI, Meta, Keizu, Haptik, Lyft) and aligned with the AiCan Dev Scientific Method.

**Key Deliverables:**
1. AiCan Dev Scientific Method (concrete operational framework)
2. Architecture evaluation: what to keep/integrate/prune
3. Industry best practices synthesis from top AI/CRM players
4. 7 concrete experiments (3 for process, 3 for monetization, 1 risk mitigation)
5. Zero-regression guardrails and metrics

---

## 1. AiCan Dev Scientific Method v1

### Core Principles

**AI-Speed Hypotheses, Zero Regression:**
- Generate hypotheses aggressively (like Meta/Microsoft iterate)
- Measure everything with defined metrics
- Enforce hard guardrails: no worse than baseline
- Rollback automatically on degradation

### Primary Metrics (P)

**P1: Incremental Qualified Opportunity Value**
- Metric: Dollar value of opportunities sourced or influenced by CG per month
- Target: Establish baseline in Month 1, 20% MoM growth thereafter
- Measurement: Track via CRM/GitHub Issues tagged with `cg-sourced` or `cg-influenced`

**P2: Time-to-Insight**
- Metric: Median time from DIRECTIVE to actionable STATUS + artifact
- Target: < 2 hours for research requests, < 24 hours for complex analysis
- Measurement: Timestamp difference in v3 bus messages

### Guardrail Metrics (G)

**G1: Bus Health**
- Metric: Failed dispatches / malformed v3 messages
- Threshold: Zero increase from baseline
- Action: Immediate rollback if threshold breached

**G2: WTF Incidents**
- Metric: User-reported regressions or broken workflows
- Threshold: Zero increase from baseline
- Action: Pause experiment, root cause analysis

**G3: Human Review Satisfaction**
- Metric: 1-5 rating on clarity and actionability of CG outputs
- Threshold: Average ≥ 4.0
- Action: Iterate on templates if < 4.0 for 3 consecutive reviews

### Experiment Lifecycle

```
1. HYPOTHESIS → Define expected P1/P2 impact + G1-G3 constraints
2. DESIGN → Create v3 DIRECTIVE template + success criteria
3. MEASURE → Collect data (n ≥ 30 samples minimum)
4. EVALUATE → Compare against baseline (p < 0.05 for statistical significance)
5. DECIDE → Keep (NNP ≥ 0.70), Integrate (0.40-0.69), or Omit (< 0.40)
```

---

## 2. Architecture Evaluation: Keep / Integrate / Prune

### 2.1. Strong Foundations (KEEP)

#### CloudEvents-Style Envelope ✅
**Status:** Production-ready, industry-aligned

The v3 envelope structure mirrors CloudEvents and AWS EventBridge patterns:
- `schema`, `kind`, `source`, `role`, `from`, `to`
- `correlation_id`, `idempotency_key`, `priority`, `ts`
- `body`, `pointers`, `meta`

**Evidence:** Aligns with AWS EventBridge recommendations for strongly-typed events with globally unique IDs.

**Action:** No changes. Continue building on this foundation.

---

#### Pointers-Only Pattern ✅
**Status:** Best practice for event-driven systems

Events carry *references* to state, not embedded payloads. Systems of record remain in databases, object stores, or repos.

**Evidence:** Standard pattern in Salesforce Data Cloud, AWS EventBridge, Microsoft Dataverse.

**Action:** Enforce this pattern via schema validation (see E1 below).

---

#### Bus as Source-of-Truth for Coordination ✅
**Status:** Architecturally sound

Converting GitHub Issue #525 into linearized bus (`message_bus.jsonl`) with outbox replay via `cg-relay` is conceptually identical to how enterprise event buses work.

**Action:** Add persistence layer (SQLite or Postgres) in parallel to JSONL for future scale.

---

#### Separation of Concerns via Role/From/To ✅
**Status:** Enables multi-agent orchestration

Explicit routing via `role`, `from`, `to` mirrors Microsoft Dynamics Copilot patterns where specialized agents (sales, service, finance) collaborate.

**Action:** Document routing rules and add validation.

---

### 2.2. Weak Spots (INTEGRATE or HARDEN)

#### Priority Semantics (Ambiguous) ⚠️
**Problem:** `priority` field exists but lacks defined semantics.

**Risk:** Priority inflation, inconsistent handling.

**Solution:** Define 3-tier mapping:
- `0-3`: Background / analytics / non-urgent
- `4-6`: Standard workflow (default)
- `7-9`: P0/P1 (UX breakage, money, security)

**Action:** Document in v3 schema spec and enforce in validation.

---

#### Correlation vs. Causality (Missing) ⚠️
**Problem:** `correlation_id` as "thread id" is good, but multi-hop chains need causality tracking.

**Solution:** Add optional `causation_id` field:
- `correlation_id` = business thread (e.g., `issue-525-cg-loop-001`)
- `causation_id` = which message directly triggered this one

**Action:** Optional field in v3 schema, implement in Experiment E1.

---

#### JSONL Scaling (Future Risk) ⚠️
**Problem:** File-based bus will hit locks/conflicts at high event volume.

**Solution (Pragmatic):**
- Keep JSONL as canonical interchange for now
- Add "bus ingestion layer" that:
  - Validates v3 schema
  - Verifies `idempotency_key`
  - Mirrors events into SQLite/Postgres

**Action:** Implement in Experiment E1 (Phase 2).

---

#### Explicit Guardrail Metrics (Missing) ⚠️
**Problem:** Documentation mentions avoiding regression, but no hard-coded metrics.

**Solution:** Define 3-5 non-negotiable guardrails (G1-G3 above) and treat them like unit tests for experiments.

**Action:** Implemented in this document; enforce in all future experiments.

---

### 2.3. Pruning Candidates

**None identified.** Current architecture is lean and aligned with industry best practices. Focus on hardening weak spots rather than removing components.

---

## 3. Industry Best Practices Synthesis

### 3.1. Salesforce + Keizu: Data First, Agents on Top

**Key Insights:**
- Salesforce Data Cloud + AI ARR: ~$900M, thousands of Agentforce deals
- Keizu (Japan/Vietnam): Deep specialization in Salesforce CRM + AI
  - Unified data from Salesforce + external systems
  - Embedded AI for predictions and recommender-style actions
  - Fully integrated dashboards → direct actions (no context-switching)

**Patterns to Copy:**
1. **Unified customer/project data model before AI**
   - AiCan equivalent: Unified bus with all repos/issues/notes as pointers
2. **Native-feeling AI**
   - CG should behave like first-class AiCan feature, not bolt-on
3. **Dashboard → action**
   - Results come with "next action" macros or DIRECTIVE skeletons

**Monetization Angle:**
- Package AiCan as **"AI Research & Coordination Copilot"** embeddable in Salesforce/Keizu workflows via webhooks/APIs
- Pricing: seats, volume (per DIRECTIVE/STATUS), or tiered features

---

### 3.2. Microsoft Dynamics 365 Copilot: Governed, High-Impact Use Cases

**Key Insights:**
- Start with **high-value, measurable use cases**: support chat, lead qualification, document processing
- **Data hygiene** in Dataverse/CRM as prerequisite
- **Governance & AI policy**: access rules, audit logs, escalation thresholds
- **Hybrid human+AI flows**: AI handles routine; humans retain oversight

**Patterns to Copy:**
1. **Define allowed task types** for CG:
   - ✅ Allowed: research, experiment design, monetization ideation
   - ❌ Disallowed: source-of-truth financial decisions, production deployments
2. **Auditability**: Each v3 STATUS includes:
   - `meta.input_summary`
   - `meta.assumptions`
   - `meta.confidence` (qualitative)
3. **Multi-agent orchestration**: CU, CG, daemons, + future domain agents (Legal, Finance, Growth)

---

### 3.3. AWS Contact Center + Google Quality AI: Labeled Data and Evaluations

**Key Insights:**
- AWS Amazon Connect Contact Lens: generative AI for post-contact summaries and automatic agent performance evaluations
- Google Quality AI: recommends ≥100 example conversations per question, ≥40 per answer choice for calibration

**Patterns to Copy:**
1. Treat each **DIRECTIVE–STATUS pair + human review** as "example conversation"
2. Build internal **Quality AI for CG**:
   - Questions: "Was this response actionable?", "Did it over-claim beyond evidence?"
   - Aggregate over time; use as training signal

**Monetization Angle:**
- Offer "Agent Quality Auditor" product for contact centers (see M2 below)

---

### 3.4. Meta, Haptik, Lyft: Channel & Policy Realities

**Key Insights:**
- Meta WhatsApp: bans general-purpose assistant bots, allows focused business-workflow AI
- Haptik Interakt: WhatsApp-first AI CRM for SMBs (agentic AI for support, commerce, marketing)
- Lyft + Claude: targeted customer service use with dramatic resolution time reduction

**Implications for AiCan:**
- Position as **"Coordination & Research Engine"** behind vertical workflows (CRM, devops, experimentation)
- NOT "just another general-purpose chat assistant"
- Architect **channel adapters** (Slack, email, WhatsApp-where-allowed) as thin wrappers around v3 bus

---

## 4. Concrete Experiments (P0 Priority)

### E1: Standardized CG Research Blueprint

**Goal:** Turn CG into consistent **Research Blueprint Agent**

**Hypothesis:**
- Forcing CG to respond in standardized blueprints (Problem → Landscape → Options → Experiments → Risks) will increase P1 and decrease P2 without harming G metrics.

**Change:**
For any `DIRECTIVE` with `role: "CG"` and `kind: "DIRECTIVE"`, CG must respond with:
1. v3 `STATUS` pointing to Markdown blueprint
2. Blueprint sections:
   - Problem + constraints
   - External landscape (with citations)
   - Options (tiered by complexity/ROI)
   - Experiment proposals
   - Risks, open questions

**Measurement:**
- P2: Time to "usable" plan (self-rated + human-rated)
- G2: Count of "this response wasn't actionable" feedback

**Guardrails:**
- If G2 worsens by >10% over baseline, revert to free-form CG outputs for that request type

**Success Criteria:**
- P2 < 2 hours for 90% of research requests
- G3 ≥ 4.0 average satisfaction rating

---

### E2: CG Monetization Radar

**Goal:** Auto-surface monetization opportunities from AiCan repos/issues/notes

**Hypothesis:**
- Scheduled DIRECTIVE scanning repos yields steady stream of vetted, high-value experiments

**Mechanics:**
```jsonc
{
  "schema": "v3",
  "kind": "DIRECTIVE",
  "source": "CU:devage",
  "role": "CG",
  "from": "CU",
  "to": "CG",
  "correlation_id": "monetization-radar-YYYYMMDD",
  "idempotency_key": "cu-monetization-radar-YYYYMMDD",
  "priority": 5,
  "ts": "YYYY-MM-DDT00:00:00Z",
  "body": "Scan current AiCan repos/issues/docs for monetizable AI capabilities, partner-ready features, or reusable IP. Return top 3 experiments with ROI hypotheses and required integration work.",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0",
    "https://github.com/A-iCan/aican-l2-agents",
    "/home/user/AiCan_2.0/DevAge/notes/opportunities.md"
  ]
}
```

**CG Response:**
- Mine repos/issues via tools
- Propose top 3 monetization experiments
- Return v3 STATUS + experiment docs

**Guardrail:**
Each proposal must:
- Name **target buyer** (e.g., "AI CRM integrators like Keizu/Salesforce partners")
- Specify data requirements and constraints (privacy, channel rules)

**Success Criteria:**
- ≥1 vetted monetization experiment per week
- ≥25% conversion rate (experiment → actual revenue opportunity)

---

### E3: CRM AI Pattern Synthesizer

**Goal:** Codify **best practices from major CRM/AI players** into reusable patterns

**Inputs:**
- This document + evolving MD file (pointer in STATUS)

**Outputs:**
For each pattern, a template:
```
Pattern: [Name]
Inspired by: [Salesforce | Keizu | Microsoft | AWS | Meta | etc.]
Problem: ...
Architecture: ...
Metrics: ...
Guardrails: ...
When NOT to use: ...
```

**Examples:**
- "Unified Data Cloud + AI Agents" (Salesforce + Keizu)
- "Contact-center summarization & quality AI" (AWS + Google)
- "Multi-agent orchestration with governance" (Microsoft Dynamics Copilot)

**Success Criteria:**
- ≥10 documented patterns within 30 days
- Patterns referenced in ≥50% of future CG research outputs

---

## 5. Monetization Experiments (Market-Ready Products)

### M1: "AI Experiment PM" for AI/CRM Integrators

**Target Buyer:**
Mid-sized consultancies like Keizu Vietnam/Japan implementing Salesforce/Microsoft CRM

**Value Proposition:**
> "AiCan turns your backlog + CRM into self-updating experiment portfolio with AI-suggested tests, guardrails, and multi-agent coordination."

**How CG Participates:**
- Ingests client's GitHub/Jira/Notion/CRM pointers
- Proposes experiments, each encoded as v3 messages with metrics & rollout plans
- Generates periodic digests (`kind: "DIGEST"`) summarizing learnings per client

**Revenue Model:**
- Per-seat: $99/month per research/ops user
- Per-experiment: $499 per fully-managed experiment
- Premium: $2,499/month (automated report generation, integration templates)

**GTM Strategy:**
1. Pilot with 3 consultancies (free for 90 days)
2. Measure P1 (opportunity value) and G3 (satisfaction)
3. Refine based on feedback
4. Launch productized offering via partnerships

---

### M2: "Agent Quality Auditor" for Contact Centers

**Inspiration:** AWS Contact Lens + Google Quality AI

**Target Buyer:**
Contact centers using Amazon Connect/Dynamics/custom stacks

**Product Concept:**
CG-driven system that:
- Takes transcripts (pointers, not payloads)
- Scores conversations along custom rubrics (compliance, empathy, resolution)
- Produces v3 STATUS messages with:
  - Summaries
  - Scores
  - Coaching suggestions

**Edge vs. Competitors:**
- **Bus-based design**: events slot into existing repos & tools (GitHub, Notion), not just vendor consoles
- **Ultra-configurable rubrics** via bus DIRECTIVEs instead of hard-coded UIs

**Revenue Model:**
- Per-evaluation: $2 per conversation evaluated
- Subscription: $999/month for unlimited evaluations (up to 10K conversations)
- Enterprise: Custom pricing for >10K conversations/month

---

### M3: "R&D Radar for Internal AI Teams"

**Target Buyer:**
Companies with many AI proofs-of-concept but weak consolidation

**Product Concept:**
CG connects to code, papers, internal docs and periodically proposes:
- Which experiments to sunset
- Which to unify
- Where duplication exists

**Business Model:**
- Subscription: $4,999/month per AI team (5-20 researchers)
- ROI pitch: "R&D Spend Optimizer" (saves 10-30% on duplicated effort)

**Success Metrics:**
- Identify ≥5 consolidation opportunities per quarter
- Client-reported savings ≥ 2x subscription cost

---

## 6. Risk Mitigation & Failure Modes

### R1: Over-Automation / Hallucinated Monetization

**Risk:** CG speculates about monetization without real data, chases phantom opportunities

**Mitigation:**
- Every CG monetization proposal MUST include:
  - **"Assumptions & Failure Modes"** section
  - **Data sources** (with pointers, not claims)
  - **Confidence level** (high/medium/low)
- Human review gate before any monetization DIRECTIVE becomes actionable

---

### R2: Priority Inflation

**Risk:** All messages marked `priority: 9`, degrading signal

**Mitigation:**
- Enforce 3-tier priority semantics (documented in Section 2.2)
- Add validation: reject messages with `priority: 9` unless tagged `P0-incident`

---

### R3: Bus Scaling Bottleneck

**Risk:** JSONL file-locks, merge conflicts at high event volume

**Mitigation:**
- Implement "bus ingestion layer" (E1 Phase 2)
- Monitor G1 (failed dispatches) as early warning signal
- Automatic rollback to lower message volume if G1 threshold breached

---

## 7. Next Actions

### Immediate (This Week)
1. ✅ Create this research document
2. ✅ Post v3 STATUS to Issue #525
3. ✅ Set up DevAge/bus infrastructure
4. [ ] Define v3 schema validation script
5. [ ] Schedule first "Monetization Radar" DIRECTIVE (E2)

### Short-Term (Next 30 Days)
1. [ ] Implement E1 (Standardized CG Research Blueprint)
2. [ ] Document 10 CRM AI patterns (E3)
3. [ ] Run first M1 pilot with consultancy partner
4. [ ] Collect baseline metrics (P1, P2, G1-G3)

### Medium-Term (Next 90 Days)
1. [ ] Launch M1 productized offering
2. [ ] Prototype M2 (Agent Quality Auditor)
3. [ ] Achieve statistical significance (n ≥ 30) on key experiments
4. [ ] Publish case study on AiCan Dev Scientific Method

---

## 8. References & Citations

1. AWS Amazon Connect Contact Lens: generative AI for agent performance evaluations (2024-12)
2. Microsoft Dynamics 365 Copilot: multi-agent orchestration best practices (2025-10)
3. Salesforce Data Cloud + AI ARR: $900M with thousands of Agentforce deals
4. Google Contact Center AI Quality AI: ≥100 examples per question recommendation
5. Meta WhatsApp Business API: policy changes re: general-purpose assistants (2024)
6. Keizu Japan/Vietnam: Salesforce CRM Analytics and AI specialization
7. Haptik Interakt: WhatsApp-first AI CRM for SMBs
8. Lyft + Claude: customer service automation case study

---

## Appendix A: v3 Bus Message Template

**Standard CG Research Response:**

```jsonc
{
  "schema": "v3",
  "kind": "STATUS",
  "source": "CG:research-monetization",
  "role": "CG",
  "from": "CG",
  "to": "CU",
  "correlation_id": "<match-original-directive>",
  "idempotency_key": "cg-status-<correlation-id>-v<increment>",
  "priority": 7,
  "ts": "<ISO-8601-timestamp>",
  "body": "<concise-summary-of-research-findings>",
  "pointers": [
    "<github-issue-url>",
    "<local-research-doc-path>"
  ],
  "meta": {
    "status": "completed",
    "result": "<result-type>",
    "experiments_defined": <count>,
    "guardrails": "<guardrail-summary>",
    "framework": "AiCan-Dev-Scientific-Method-v1",
    "input_summary": "<what-was-requested>",
    "assumptions": "<key-assumptions-made>",
    "confidence": "<high|medium|low>"
  }
}
```

---

**Document Version:** 1.0
**Last Updated:** 2025-11-16
**Maintained By:** CG (Claude Code - Research & Monetization Lead)
**Status:** Active, subject to iterative refinement per AiCan Dev Scientific Method
