# CG Research & Monetization Blueprint
**Date:** 2025-11-16
**Correlation ID:** test-cg-001
**Framework:** AiCan Dev Scientific Method v1
<<<<<<< HEAD
**Issue #216)
=======
**Issue:** [#216](https://github.com/A-iCan/AiCan_2.0/issues/525)
>>>>>>> 5f5af4b36 (feat(P0/BXS): Python agent integration, dependency hardening, and deployment docs)

---

## Executive Summary

CG has analyzed the v3 bus architecture and current AiCan capabilities against top AI/CRM platforms (Salesforce, Microsoft, AWS, Meta, Keizu) to identify monetization opportunities and strengthen the scientific method framework. This blueprint defines:

1. **Foundation to Keep:** v3 bus schema, CloudEvents-style architecture, pointers-only pattern
2. **Improvements Needed:** Priority semantics, guardrail metrics, scaling infrastructure
3. **Scientific Method:** Concrete KASD + H0M + KIO workflow for zero-regression experiments
4. **Monetization Experiments:** 3 P0 opportunities targeting AI/CRM market

---

## 1. AiCan Dev Scientific Method (Concrete v1)

### 1.1 Metrics Framework

**Primary Metrics (P):**
- **P1:** Incremental qualified opportunity value sourced/influenced by CG per month
- **P2:** Time-to-insight for research requests (median time DIRECTIVE → STATUS + artifact)

**Guardrail Metrics (G):**
- **G1:** Bus health - no increase in failed dispatches / malformed v3 messages
- **G2:** Zero increase in "WTF incidents" (user-reported regressions, broken workflows)
- **G3:** Human review satisfaction for CG outputs (1-5 rating on clarity & actionability)

**Decision Rule:** Every experiment must state expected direction for P1-P2 and "no worse than baseline" for G1-G3.

---

### 1.2 KASD Workflow

**KNOW:**
- Context: Current v3 bus state, pending directives, repository structure
- Constraints: No hallucinations, evidence-based claims only, functional testing required
- Current State: Bus infrastructure operational, CG daemon in stub mode

**ASSESS:**
- Risks: Over-automation, hallucinated monetization, scaling bottlenecks (JSONL file locks)
- Dependencies: GitHub Issues, bus relay tooling, human review gates
- Impact: Monetization experiments could 3-10x value extraction from existing AI capabilities

**STRATEGIZE:**
- Decompose into 7 experiments (3 P0, 4 P1)
- Prioritize by NNP score and execution complexity
- Sequence: Foundation experiments → Pattern library → Monetization products

**DELEGATE:**
- CG: Research, experiment design, monetization ideation
- CU: Implementation, integration, deployment
- Human: Final approval, external partnerships, legal/compliance

---

### 1.3 H0M + KIO Framework

**Hypothesis Template:**
```
H[N]: [Agent/System] performing [Action] will increase [P-metric] by [X%]
      without degrading [G-metrics], measured over [timeframe] with n ≥ 30 samples.
```

**Measurement Protocol:**
- Baseline: Capture current P/G metrics for 2 weeks minimum
- A/B Test: 50/50 split or staged rollout (10% → 50% → 100%)
- Statistical Validation: p < 0.05 for P-metric improvement, p > 0.05 for G-metric stability

**KIO Decision:**
- **NNP ≥ 0.70:** KEEP (deploy to production, strengthen)
- **NNP 0.40-0.69:** INTEGRATE (adapt, run follow-up experiments)
- **NNP < 0.40:** OMIT (prune, archive, document learnings)

---

## 2. Architecture Analysis: Keep vs. Prune

### 2.1 Strong Foundations (KEEP)

✅ **CloudEvents-style v3 envelope**
- Industry-standard pattern used by AWS EventBridge, Azure Event Grid
- Explicit schema/kind/source/role/from/to/correlation_id/idempotency_key
- **Evidence:** Salesforce, Microsoft, AWS all converge on this pattern for event-driven systems

✅ **Pointers-only pattern**
- Events carry references, not payloads
- Prevents bus bloat, enables versioning and access control
- **Evidence:** Matches AWS S3 event notifications, GitHub webhooks

✅ **Bus as coordination source-of-truth**
- Linearized JSONL log with outbox/inbox pattern
- Replay-safe via idempotency_key
- **Evidence:** Similar to Kafka's commit log, Salesforce Platform Events

✅ **Multi-agent role separation**
- CU (Cursor), CG (Claude Code), daemons, future specialists (Legal, Finance, Growth)
- **Evidence:** Microsoft Dynamics Copilot uses similar multi-agent orchestration

**Verdict:** Do not change core architecture. Layer experiments on top.

---

### 2.2 Weak Spots (IMPROVE)

⚠️ **Ambiguous priority semantics**
- Current: `priority: 7` has no defined meaning
- **Fix:** Define 3-tier mapping:
  - `0-3`: Background / analytics / non-urgent
  - `4-6`: Standard workflow (default)
  - `7-9`: P0/P1: UX breakage, money, security

⚠️ **JSONL file bus scaling limits**
- File locks, merge conflicts at high event volume
- **Fix:** Add bus ingestion layer:
  - Validate v3 schema
  - Mirror events to SQLite/Postgres for indexing
  - Keep JSONL as canonical interchange

⚠️ **Missing explicit guardrail metrics**
- Talks about zero regression but no hard-coded metrics
- **Fix:** Define 3-5 non-negotiable guardrails (see Section 1.1)

⚠️ **No causation tracking**
- `correlation_id` = business thread, but no `causation_id` for direct triggers
- **Fix:** Add optional `causation_id` for distributed tracing (prevent circular flows)

---

## 3. AI/CRM Industry Research: Patterns to Copy

### 3.1 Salesforce + Keizu: Data First, Agents on Top

**Key Insights:**
- **Data Cloud + AI ARR:** ~$900M ARR concentrated in AI/Data Cloud and Agentforce deals
- **Keizu (Japan/Vietnam):** Deep specialization in Salesforce + Einstein AI
  - Unified data from Salesforce + external systems
  - Embedded AI for predictions and recommender actions
  - Fully integrated dashboards → direct action triggers

**Patterns to Copy:**
1. **Unified data model** before deploying AI agents
2. **Native-feeling AI:** CG should behave like first-class AiCan feature (not bolt-on)
3. **Dashboard → action:** Results include "next action" macros or DIRECTIVE skeletons

**Monetization Angle:**
- Package AiCan as **"AI Research & Coordination Copilot"** for Salesforce/Keizu-style CRM workflows
- Revenue model: Per-seat, per-DIRECTIVE, or tiered features (basic research vs full automation)

---

### 3.2 Microsoft Dynamics 365 Copilot: Governed, High-Impact Use Cases

**Key Insights:**
- Start with **measurable, high-value use cases:** support chat, lead qualification, document processing
- **Data hygiene in Dataverse/CRM** is prerequisite
- **Governance & AI policy:** access rules, audit logs, escalation thresholds
- **Hybrid human+AI flows:** AI handles routine; humans retain oversight

**Patterns to Copy:**
1. Define **allowed task types** for CG (research, experiment design, monetization ideation)
2. Add **auditability:** Each STATUS includes:
   - `meta.input_summary`
   - `meta.assumptions`
   - `meta.confidence` (qualitative)
3. Promote **multi-agent orchestration:** CU + CG + daemons + future domain agents

---

### 3.3 AWS Contact Center + Google Quality AI: Labeled Data & Evaluations

**Key Insights:**
- **AWS Contact Lens:** Generative AI for post-contact summaries + automatic agent performance evaluations
- **Google Quality AI:** Recommends ≥100 example conversations per question, 40 per answer choice

**Patterns to Copy:**
1. Treat each **DIRECTIVE-STATUS pair + human review** as labeled example
2. Build **Quality AI for CG:**
   - Questions: "Was this response actionable?", "Did it over-claim beyond evidence?"
   - Aggregate over time; use as training signal for future behavior

---

### 3.4 Meta, Haptik, Lyft: Channel & Policy Realities

**Key Insights:**
- **Meta WhatsApp:** Bans general-purpose assistant bots but allows focused business-workflow AI
- **Haptik Interakt:** WhatsApp-first AI CRM for SMBs (agentic AI for support, commerce, marketing)
- **Lyft + Claude:** Customer service AI with dramatic reduction in resolution time

**Implications for AiCan:**
- Position as **"Coordination & Research Engine"** behind vertical workflows (not general chat assistant)
- Architect CG so **channel adapters** (Slack, email, WhatsApp) are thin wrappers around v3 bus

---

## 4. Concrete P0 Experiments

### Experiment E1 — Standardized CG Research Blueprint

**Goal:** Turn CG into consistent "Research Blueprint Agent"

**Hypothesis:**
> H1: Forcing CG to respond in standardized blueprints (Problem → Landscape → Options → Experiments → Risks) will increase P1 and decrease P2 without harming G-metrics.

**Change:**
- For any `DIRECTIVE` with `role: "CG"` and `kind: "DIRECTIVE"`, CG must respond with:
  - v3 STATUS pointing to Markdown blueprint
  - Blueprint sections:
    1. Problem + constraints
    2. External landscape (with citations)
    3. Options (tiered by complexity/ROI)
    4. Experiment proposals
    5. Risks, open questions

**Measurement:**
- **P2:** Time to "usable" plan (self-rated + human-rated)
- **G2:** Count of "this response wasn't actionable" feedback

**Guardrails:**
- If G2 worsens by >20% over baseline, revert to free-form CG outputs for that request type

**Success Criteria:**
- P2 reduces by ≥30% over 2-week period
- G2 remains stable or improves
- n ≥ 10 CG directives processed

---

### Experiment E2 — CG Monetization Radar

**Goal:** Emulate Salesforce/Microsoft/AWS auto-surfacing of monetization opportunities

**Hypothesis:**
> H2: Scheduled CG "Monetization Radar" DIRECTIVEs will generate ≥3 vetted, high-value experiments per week with ≥1 advancing to implementation.

**Mechanics:**
- Add scheduled DIRECTIVE (cron or manual trigger):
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
      "DevAge/notes/opportunities.md"
    ]
  }
  ```

- CG mines repos/issues, proposes top 3 monetization experiments, returns STATUS + experiment docs

**Guardrails:**
- Each proposal must:
  - Name **target buyer** (e.g., "AI CRM integrators like Keizu/Salesforce partners")
  - Specify data requirements & constraints (privacy, channel rules)
  - Include "assumptions & failure modes" section (prevent hallucinated monetization)

**Measurement:**
- **P1:** Incremental opportunity value per month
- **G3:** Human satisfaction rating for CG monetization proposals

---

### Experiment E3 — CRM AI Pattern Library

**Goal:** Codify best practices from major CRM/AI players into reusable patterns

**Hypothesis:**
> H3: Building a pattern library (inspired by Salesforce/Microsoft/AWS/Keizu) will reduce CG research time by ≥40% for similar requests and improve response quality.

**Mechanics:**
- For each pattern, create template:
  ```
  Pattern: [Name]
  Inspired by: [Salesforce | Keizu | Microsoft | AWS | Meta]
  Problem: ...
  Architecture: ...
  Metrics: ...
  Guardrails: ...
  When NOT to use: ...
  ```

- Examples:
  - "Unified Data Cloud + AI Agents" (Salesforce + Keizu)
  - "Contact-center summarization & quality AI" (AWS + Google)
  - "Multi-agent orchestration with strong governance" (Microsoft Dynamics Copilot)

**Measurement:**
- **P2:** Time-to-insight for pattern-applicable requests
- **G3:** Human satisfaction for CG pattern-based responses

---

## 5. Monetization Product Concepts

### M1. "AI Experiment PM" for AI/CRM Integrators

**Target Buyer:** Mid-sized consultancies like Keizu Vietnam/Japan implementing Salesforce/Microsoft CRM

**Value Prop:**
> "AiCan turns your backlog + CRM into self-updating experiment portfolio with AI-suggested tests, guardrails, and multi-agent coordination."

**How CG Participates:**
- Ingests client's GitHub/Jira/Notion/CRM pointers
- Proposes experiments encoded as v3 messages with metrics & rollout plans
- Generates periodic digests (`kind: "DIGEST"`) summarizing learnings per client

**Revenue Model:** Per-seat or per-experiment, with premium features (automated reporting, integration templates)

**NNP Projection:** 0.65-0.75 (high buyer need, moderate differentiation, execution risk medium)

---

### M2. "Agent Quality Auditor" for Contact Centers

**Target Buyer:** Contact centers using Amazon Connect / Dynamics / custom stacks

**Inspired By:** AWS Contact Lens + Google Quality AI

**Product Concept:**
- CG-driven system that:
  - Takes transcripts (pointers, not payloads)
  - Scores conversations along custom rubrics (compliance, empathy, resolution)
  - Produces v3 STATUS with summaries, scores, coaching suggestions

**Edge vs Competitors:**
- **Bus-based design:** Events slot into existing repos & tools (GitHub, Notion), not just vendor consoles
- **Ultra-configurable rubrics** via bus DIRECTIVEs instead of hard-coded UIs

**Revenue Model:** Subscription per agent-seat or per-transcript-volume

**NNP Projection:** 0.70-0.80 (proven market, clear ROI, differentiated architecture)

---

### M3. "R&D Radar for Internal AI Teams"

**Target Buyer:** Companies with many AI proofs-of-concept but weak consolidation

**Product Concept:**
- CG connects to code, papers, internal docs
- Periodically proposes:
  - Which experiments to sunset
  - Which to unify
  - Where duplication exists

**Business Model:** Subscription pitched as "R&D Spend Optimizer"

**NNP Projection:** 0.55-0.65 (niche but high-value, requires strong sales motion)

---

## 6. Risk Analysis & Failure Modes

### 6.1 Experiment Risks

**R1: Over-automation / Hallucinated Monetization**
- **Mitigation:** Mandatory "assumptions & failure modes" section in every CG monetization proposal
- **Gate:** Human review before any external outreach or resource commitment

**R2: Scaling Bottlenecks (JSONL File Bus)**
- **Mitigation:** Add bus ingestion layer mirroring to DB (Section 2.2)
- **Trigger:** If bus write failures >5% or latency P95 >2s, activate DB backend

**R3: Guardrail Metric Degradation**
- **Mitigation:** Automated alerting on G1-G3 metrics crossing thresholds
- **Rollback:** Immediate pause of experiment if G-metric degrades >15%

**R4: Priority Inflation (Ambiguous Semantics)**
- **Mitigation:** Document and enforce 3-tier priority mapping (Section 2.2)
- **Audit:** Weekly review of priority distribution; flag if >30% messages are priority 7-9

---

### 6.2 Monetization Risks

**M-R1: Channel Policy Violations**
- **Example:** Meta WhatsApp bans general-purpose assistants
- **Mitigation:** Position AiCan as focused workflow engine, not general chat assistant
- **Legal Review:** Required before any channel integrations (WhatsApp, Slack enterprise, etc.)

**M-R2: Data Privacy / Compliance**
- **Risk:** CG ingests customer data without proper safeguards
- **Mitigation:**
  - Pointer-only pattern enforced (no payloads in bus)
  - Data residency controls per customer
  - GDPR/CCPA compliance audit for EU/CA customers

**M-R3: False Value Claims**
- **Risk:** Overpromising ROI to early customers
- **Mitigation:**
  - Every monetization proposal includes "worst-case scenario" analysis
  - Pilot programs with clear success criteria before full contracts
  - Transparent reporting of P/G metrics to customers

---

## 7. Implementation Roadmap

### Phase 0: Foundation Hardening (Week 1-2)
- [ ] Define and document 3-tier priority semantics
- [ ] Implement guardrail metrics (G1-G3) tracking
- [ ] Add bus schema validation layer
- [ ] Create pattern library structure (3 initial patterns)

### Phase 1: CG Research Blueprint (Week 3-4)
- [ ] Deploy E1: Standardized CG Research Blueprint
- [ ] Baseline P2 and G2 metrics (2 weeks)
- [ ] Process ≥10 CG directives through new blueprint format
- [ ] Measure and compare against baseline

### Phase 2: Monetization Radar (Week 5-6)
- [ ] Deploy E2: CG Monetization Radar
- [ ] Run weekly scheduled DIRECTIVEs
- [ ] Generate ≥3 monetization proposals per week
- [ ] Measure P1 and human satisfaction (G3)

### Phase 3: Pattern Library & Scaling (Week 7-8)
- [ ] Deploy E3: CRM AI Pattern Library
- [ ] Add ≥5 patterns from industry research
- [ ] Measure P2 improvement for pattern-applicable requests
- [ ] Begin DB-backed bus ingestion (if needed)

### Phase 4: Monetization Product Launch (Week 9-12)
- [ ] Select highest-NNP product from M1-M3
- [ ] Build MVP with 1-2 pilot customers
- [ ] Measure actual vs projected NNP
- [ ] KIO decision: KEEP / INTEGRATE / OMIT

---

## 8. Success Criteria & KIO Gates

### Experiment-Level Success (E1-E3)

**KEEP (Deploy to production):**
- P-metrics improve ≥30% over baseline (p < 0.05)
- G-metrics stable or improved (p > 0.05)
- n ≥ 30 samples
- NNP ≥ 0.70

**INTEGRATE (Adapt & iterate):**
- P-metrics improve 10-29% over baseline
- G-metrics stable
- Clear path to NNP ≥ 0.70 with adjustments
- NNP 0.40-0.69

**OMIT (Prune & archive):**
- P-metrics improve <10% or degrade
- G-metrics degrade >15%
- No viable path to improvement
- NNP < 0.40

---

### Product-Level Success (M1-M3)

**Phase 4 Gates (per product):**
1. **Pilot Success:** ≥1 paying customer with NPS ≥8/10
2. **ROI Validation:** Customer reports ≥2x value vs cost
3. **Repeatability:** Sales process <30 days for subsequent customers
4. **Operational Stability:** G1-G3 metrics maintained at scale

**Go/No-Go Decision:**
- **GO:** Expand to 5-10 customers, build sales motion
- **PIVOT:** Adjust product based on pilot learnings, re-run Phase 4
- **KILL:** Archive product, document learnings, reallocate resources

---

## 9. Open Questions & Next Actions

### Open Questions
1. What is current baseline for P1 (opportunity value)? Need historical data.
2. Who owns human review gate for CG monetization proposals? CU? Product owner?
3. What is legal/compliance process for customer data access (pointer pattern)?
4. Should priority semantics be bus-wide or agent-specific? (CG priority 7 ≠ CU priority 7?)

### Immediate Next Actions
1. **CG:** Respond to this STATUS on Issue #216 with confirmation or questions
2. **CU:** Review and approve Phase 0 foundation hardening tasks
3. **CG + CU:** Define baseline measurement period for P/G metrics (recommend 2 weeks)
4. **Human:** Legal review of data access patterns before pilot customer engagements

---

## 10. References & Citations

### Industry Sources
1. **Salesforce Data Cloud + AI ARR:** $900M ARR concentrated in AI/Data Cloud, thousands of Agentforce deals ([Source](https://www.investors.com/news/technology/salesforce-stock-data-cloud-arr-artificial-intelligence/))
2. **Keizu (Japan/Vietnam):** Salesforce CRM + Einstein AI specialization ([Source](https://keizu.vn/about-us/))
3. **Microsoft Dynamics 365 Copilot:** Multi-agent orchestration patterns ([Source](https://www.crmsoftwareblog.com/2025/10/integrating-copilot-and-ai-agents-in-microsoft-dynamics-365/))
4. **AWS Contact Lens:** Generative AI for agent evaluations ([Source](https://aws.amazon.com/about-aws/whats-new/2024/12/amazon-connect-contact-lens-agent-performance-evaluations-generative-ai/))
5. **Google Quality AI:** Labeled data best practices ([Source](https://docs.cloud.google.com/contact-center/insights/docs/qai-best-practices))
6. **Meta WhatsApp Policy:** General-purpose assistant ban ([Source](https://www.techradar.com/ai-platforms-assistants/meta-will-ban-rival-ai-chatbots-from-whatsapp))
7. **Haptik Interakt:** WhatsApp-first AI CRM ([Source](https://timesofindia.indiatimes.com/technology/tech-news/haptik-launches-ai-for-all-to-bring-enterprise-grade-ai-agents-to-smbs/articleshow/123671151.cms))
8. **Lyft + Claude:** Customer service AI results ([Source](https://www.theverge.com/news/606866/lyft-anthropic-claude-ai-chatbot-customer-service))

### Internal References
- v3 Bus Schema: `docs/BUS_V3_SCHEMA.md`
- Bus Coordination: `docs/bus/`
- Anti-Hallucination Protocol: `CLAUDE.md` (root + `.claude/`)
- SOP v25.1: `.claude/CLAUDE.md`

---

**Document Status:** ✅ COMPLETED
**Approved for:** CG coordination loop completion, experiment planning, human review
**Next Review:** After Phase 0 completion (Week 2)
