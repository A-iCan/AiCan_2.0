# Read: First-Class AiCan 2.0 Project Specification

**Status:** Canonical specification (2025-11-15)
**Location:** Implemented under `apps/read/` (gitignored), orchestrated via `DevAge/projects/read/`
**Purpose:** Define Read's integration with AiCan 2.0 platform

---

## Executive Summary

**Read** is an AI-powered content analysis and storybook generation system. It is **not a standalone app** but a **first-class AiCan 2.0 project** that uses:

- **Bus v3** for all agent coordination
- **DevAge** for orchestration agents
- **Guardrails** for validation
- **Monetization** framework for product tiers and revenue tracking
- **Scientific Method** (H-experiments) for measurable validation

This document specifies:
1. What Read is (product definition)
2. How it uses AiCan 2.0 platform (technical architecture)
3. Integration roadmap (6 phases, Phases 2-6 planned)
4. Success criteria (metrics, H-experiments)

---

## 1. Product Definition: What is Read?

### Core Product

**Read** generates high-quality storybooks using AI.

**User input:**
- Prompt (e.g., "A brave bunny on Halloween")
- Pages (2-20)
- Voice (multiple options)
- Reading level (K-12)

**Output:**
- Full storybook (Gemini-planned, Imagen-illustrated, TTS-narrated)
- Multiple formats (web viewer, PDF, MP3 audio)
- Metadata (reading level, engagement signals, quality metrics)

### Target Customers

1. **Educators:** Create classroom storybooks quickly
2. **Content creators:** Generate content at scale for YouTube/TikTok
3. **Publishing studios:** Automate children's book generation
4. **Language learners:** Generate multilingual stories

### Product Tiers (Monetization)

**Read Starter** ($9/month)
- 10 stories/month
- 2 pages/story max
- Community support

**Read Creator** ($29/month)
- 50 stories/month
- 20 pages/story max
- API access
- Email support

**Read Studio** ($99/month)
- Unlimited stories
- White-label option
- Dedicated support

---

## 2. Architecture: How Read Uses AiCan 2.0

### 2.1 Bus v3 Coordination

All Read operations flow through Bus v3 messages:

```
User Request
  ↓
apps/read/api/ → Generates DIRECTIVE (Bus v3)
  ↓
DevAge/projects/read/agents/orchestrator.yaml → Receives DIRECTIVE
  ├─ Validates request
  ├─ Posts ACK
  └─ Routes to appropriate agent
      ↓
  Specialized agent (generator, analyzer, etc.)
  ├─ Executes task
  └─ Posts STATUS with results
      ↓
apps/read/api/ → Receives STATUS
  ↓
UI → Displays result to user
```

**Key Bus v3 Fields:**
- `schema`: "v3"
- `correlation_id`: Unique ID for tracking
- `idempotency_key`: Prevents duplicate execution
- `pointers`: GitHub issues or URLs citing sources
- `priority`: P0-P3 (default P2 for Read)

### 2.2 DevAge Agent Layer

Read uses specialized agents under `DevAge/projects/read/agents/`:

**Orchestrator Agent**
- Receives DIRECTIVE from read-api
- Validates preconditions (repo, branch, schema)
- Routes to appropriate agent
- Posts ACK and final STATUS

**Storybook Generator Agent**
- Takes story prompt + parameters
- Calls Gemini for planning (Structured Output)
- Parallelizes: Imagen 3 (images) + Gemini TTS (audio)
- Returns complete storybook

**Analyzer Agent**
- Measures: readability, safety, engagement
- Compares against gold standards
- Returns quality metrics

**Safety Validator Agent**
- Content safety checks
- Appropriateness for reading level
- Blocks unsafe content

**Evaluator Agent**
- Calculates H-experiment metrics
- Measures quality vs. baselines
- Reports NNP scores

### 2.3 Guardrails Enforcement

Before any Read operation, validate:

```bash
✅ Repository origin = A-iCan/AiCan_2.0
   (prevents external execution)

✅ Working directory contains AiCan_2.0
   (prevents assumption-based failures)

✅ Bus v3 schema valid
   (all required fields present and valid)

✅ Evidence requirement
   (results cite sources, no unsupported claims)
```

Guardrails defined in: `docs/PRECONDITION_GUARDS.md`
Enforced by: `DevAge/projects/read/agents/orchestrator.yaml`

### 2.4 Monetization Integration

Read is sold as a product via `monetization/projects/read.yaml`:

**Configuration:**
```yaml
read:
  sku_starter: "READ-STARTER"
    price_monthly: 9
    features: [10_stories, 2_pages_max, community_support]

  sku_creator: "READ-CREATOR"
    price_monthly: 29
    features: [50_stories, 20_pages_max, api, email_support]

  sku_studio: "READ-STUDIO"
    price_monthly: 99
    features: [unlimited_stories, white_label, dedicated_support]
```

**Monetization Agent Integration:**
- Reads monetization/projects/read.yaml
- Generates outreach copy for customer archetypes
- Measures conversion rates, CAC, LTV per tier
- Calculates NNP scores per experiment

### 2.5 Scientific Method: H-Experiments

Read's assumptions are validated via H-style experiments:

**H20: Story Quality Metrics**
- Hypothesis: "Read stories achieve 0.85+ BLEU score vs. gold standard"
- Duration: 30 days
- Success: 0.85+ BLEU, 95%+ safety checks pass
- Measured in: `DevAge/projects/read/experiments/H20_quality.md`

**H21: User Adoption**
- Hypothesis: "Read will achieve 10% conversion (free → paid)"
- Duration: 60 days
- Success: 10% conversion, <5% monthly churn
- Measured in: `DevAge/projects/read/experiments/H21_adoption.md`

**H22: Monetization Fit**
- Hypothesis: "Creator tier will convert at 8%, LTV:CAC > 3:1"
- Duration: 30 days
- Success: 8% conversion, LTV:CAC > 3:1
- Measured in: `DevAge/projects/read/experiments/H22_monetization.md`

---

## 3. Integration Roadmap

### Phase 1: Specification (COMPLETE)
- ✅ This document (READ_PROJECT_SPECIFICATION.md)
- ✅ Platform components identified
- ✅ Architecture documented
- ✅ Success criteria defined

### Phase 2: DevAge Layer (PLANNED)
**Deliverables:**
- [ ] Create `DevAge/projects/read/README.md` (agent architecture)
- [ ] Create `DevAge/projects/read/agents.yaml` (agent definitions)
- [ ] Create `DevAge/projects/read/flows.md` (how agents coordinate)
- [ ] Create agents: orchestrator, generator, analyzer, validator, evaluator
- [ ] Create `DevAge/projects/read/guardrails.md` (Read-specific validation)

**Success:** All agents can receive DIRECTIVE and post STATUS

### Phase 3: Bus v3 Integration (PLANNED)
**Deliverables:**
- [ ] Wire `apps/read/api/generate` → DIRECTIVE
- [ ] Wire `apps/read/api/list` → DIRECTIVE
- [ ] Handle ACK messages in UI
- [ ] Display STATUS results in UI
- [ ] Store correlation_id for audit trail
- [ ] Post sample messages to GitHub Issue #525

**Success:** Real messages flow end-to-end, posted to #525

### Phase 4: Monetization (PLANNED)
**Deliverables:**
- [ ] Create `monetization/projects/read.yaml` (SKU definitions)
- [ ] Create `monetization/projects/read-offers.md` (marketing positioning)
- [ ] Wire monetization-agent to generate Read outreach
- [ ] Define customer archetypes (educator, creator, studio)
- [ ] Configure pricing tiers with success metrics

**Success:** Monetization agent can generate Read sales briefs

### Phase 5: Guardrails Enforcement (PLANNED)
**Deliverables:**
- [ ] Wire precondition checks before each operation
- [ ] Validate repository identity (git remote)
- [ ] Validate working directory (pwd)
- [ ] Validate Bus v3 schema
- [ ] Require evidence pointers in STATUS messages

**Success:** 100% of operations pass guardrails, 0 hallucinations

### Phase 6: Experimentation (PLANNED)
**Deliverables:**
- [ ] Run H20 (story quality metrics)
- [ ] Run H21 (user adoption)
- [ ] Run H22 (monetization fit)
- [ ] Calculate NNP scores
- [ ] Make KEEP/INTEGRATE/OMIT decisions
- [ ] Report findings to GitHub Issue #525

**Success:** Measurable results validate or refute hypotheses, guide next iteration

---

## 4. Example: End-to-End User Flow

### Scenario: Educator creates story for classroom

**Step 1: User submits request**
```
UI Form:
  Prompt: "A curious cat explores the library"
  Pages: 6
  Voice: "Natural"
  Reading level: "3"
  Tier: "Creator"
```

**Step 2: API generates Bus v3 DIRECTIVE**
```json
{
  "schema": "v3",
  "from": "read-api",
  "to": ["orchestrator-agent"],
  "kind": "DIRECTIVE",
  "priority": "P2",
  "timestamp": "2025-11-15T15:00:00Z",
  "correlation_id": "read-story-create-20251115-001",
  "idempotency_key": "story-curious-cat-library",
  "summary": "Create storybook: Curious Cat Explores the Library",
  "pointers": ["https://github.com/A-iCan/AiCan_2.0/issues/525"],
  "details": {
    "action": "create_storybook",
    "prompt": "A curious cat explores the library",
    "pages": 6,
    "voice": "natural",
    "reading_level": "3",
    "customer_tier": "creator"
  }
}
```

**Step 3: Orchestrator Agent validates + routes**
```
Checks:
  ✅ Repository = A-iCan/AiCan_2.0
  ✅ Working directory correct
  ✅ Bus v3 schema valid
  ✅ Idempotency key unique

Posts ACK:
  "Story creation in progress. ETA: 30 seconds."

Routes to: storybook-generator-agent
```

**Step 4: Generator Agent executes**
```
1. Call Gemini (Structured Output)
   → Story plan: title, 6 pages with descriptions

2. Parallelize asset generation
   → Imagen 3: 6 images
   → Gemini TTS: 6 audio files

3. Combine into manifest

4. Post STATUS with complete storybook
```

**Step 5: Analyzer Agent measures quality**
```
Metrics:
  - BLEU score: 0.88 (vs. gold standard)
  - Safety score: 0.99
  - Readability: Grade 3 ✅
  - Duration: 4 minutes 15 seconds

H20 experiment tracking:
  - Sample #47 of 100
  - Running average BLEU: 0.87
```

**Step 6: UI displays result**
```
✅ Story created!
   "Curious Cat Explores the Library"
   6 pages • 4:15 • Grade 3

   [View] [Download] [Share] [Save to Library]
```

**Step 7: Monetization Agent tracks**
```
Customer: educator@school.edu
Tier: Creator ($29/month)
Stories created this month: 1/50
Forecast: $29 MRR from this customer

H22 experiment:
  - Free → Creator conversion: +1
  - Running total: 8 conversions of 100 targets (8%)
  - Target: 8% ✅ On track
```

---

## 5. Success Criteria

### Product Metrics
- H20: Story quality = 0.85+ BLEU score
- H21: User adoption = 10% free → paid conversion
- H22: Monetization = 8% conversion to Creator tier, LTV:CAC > 3:1

### Platform Integration Metrics
- 100% of Read operations use Bus v3 (currently 0%)
- 100% of operations pass guardrails (currently 0%)
- 100% of agents are in DevAge/projects/read/ (currently 0%)
- 0 hallucinations or assumption-based failures (tracked per hallucination checklist)

### Engineering Metrics
- 90%+ test coverage (unit + integration)
- P95 latency < 30 seconds (story generation)
- 99.5%+ uptime (SLA per Read Studio tier)

---

## 6. Current Gaps (What Needs Building)

| Component | Current | Target | Phase |
|-----------|---------|--------|-------|
| Bus v3 messages | ❌ None | ✅ All operations | 3 |
| DevAge agents | ❌ None | ✅ 5 agents | 2 |
| H-experiments | ⚠️ Ad-hoc | ✅ H20, H21, H22 | 6 |
| Monetization SKU | ❌ None | ✅ 3 tiers | 4 |
| Guardrails enforcement | ❌ None | ✅ 100% | 5 |
| Audit trail (Bus messages on #525) | ❌ None | ✅ All operations | 3 |

---

## 7. Historical Context

This document supersedes:
- `DevAge/archive/analysis_20251027/AICAN_READ_PROJECT_DEEP_REVIEW.md` (archived, reference only)
- Fragmented Read references in devlab/ (consolidated under AiCan_2.0)

Read's existing implementation in `apps/read/`:
- **README.md:** Product-level documentation (Gemini Storybook v4)
- **ARCHITECTURE.md:** Detailed platform integration roadmap
- **Actual code:** In gitignored `apps/` (deployed separately, not version-controlled in this repo)

---

## 8. References

- **Platform Model:** `docs/PLATFORM_MODEL.md`
- **Bus v3 Schema:** `docs/BUS_SCHEMA_V3_GUIDE.md`
- **Guardrails:** `docs/PRECONDITION_GUARDS.md`
- **Scientific Method:** `docs/AGENTS_SOP.md`
- **Monetization:** `monetization/README.md`
- **Read Detailed Architecture:** `apps/read/ARCHITECTURE.md` (platform integration details)
- **Read Product Docs:** `apps/read/README.md` (storybook generation features)

---

## 9. Next Steps

**Immediately (before Phase 2):**
1. Review this specification
2. Validate architecture approach
3. Confirm success criteria

**Phase 2 (DevAge Layer):**
1. Create `DevAge/projects/read/agents.yaml`
2. Implement orchestrator agent (route DIRECTIVEs)
3. Implement generator agent (storybook creation)
4. Post sample messages to GitHub Issue #525

**Then Phases 3-6 in sequence**

---

**Read: Building a First-Class AiCan 2.0 Product**

This specification defines the boundary between:
- **Infrastructure** (AiCan 2.0 platform = the lab)
- **Product** (Read = the organism being built in the lab)

Read is no longer:
- A research artifact in a separate repo ❌
- A scattered collection of tools ❌
- A standalone app disconnected from platform ❌

Read is now:
- A first-class project using AiCan 2.0 platform ✅
- Coordinated via Bus v3 ✅
- Validated via H-experiments ✅
- Monetizable product ✅
