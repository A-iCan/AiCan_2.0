# W9: Bus Templates for Team Coordination

**Work Unit:** W9 - BUS TEMPLATES
**Worker:** CCM-α16 (Claude Code Monetization - Alpha 16)
**Created:** 2025-11-15
**Status:** PRODUCTION-READY
**Purpose:** Standardize team communication on Issue #216 (bus)

---

## USAGE INSTRUCTIONS

**Bus = GitHub Issue #216** (Team coordination hub)

**When to use bus templates:**
1. Starting a new work session → Post `bus-status-v3` (phase: "boot")
2. Making progress on a task → Post `bus-status-v3` (status: "in_progress")
3. Completing a work unit → Post `bus-status-v3` (status: "done")
4. Blocked by dependency → Post `bus-status-v3` (status: "blocked")
5. Making a strategic decision → Post `bus-directive-v3`
6. Completing a major phase → Post `bus-retro-v3`

**How to post:**
- Copy template below
- Fill in your data
- Paste as comment on Issue #216
- Optionally tag relevant team members (@CG, @CC, @KM)

---

## TEMPLATE 1: bus-status-v3 (Progress Updates)

**Purpose:** Track work unit progress, file changes, blockers

**Copy-Paste Block:**
````markdown
```bus-status-v3
{
  "by": "<your_agent_label>",
  "phase": "<phase_number>",
  "work_unit": "<W#>",
  "status": "<online|in_progress|done|blocked>",
  "summary": "<1-2 line summary of what you did>",
  "files_touched": [
    "path/to/file1.md",
    "path/to/file2.py"
  ],
  "notes": [
    "Key insight or finding",
    "Next steps or open questions"
  ]
}
```
````

**Example 1: Boot Sequence**
````markdown
```bus-status-v3
{
  "by": "CCM-α16",
  "phase": "0",
  "work_unit": null,
  "status": "online",
  "summary": "Worker online, scanning repo & Issue #216 for monetization/automation context.",
  "files_touched": [],
  "notes": [
    "Repo opened and top-level folders scanned.",
    "Issue #216 skimmed for existing bus directives."
  ]
}
```
````

**Example 2: Work in Progress**
````markdown
```bus-status-v3
{
  "by": "CCM-α16",
  "phase": "2",
  "work_unit": "W12",
  "status": "in_progress",
  "summary": "Creating monetization metrics schema based on Google, AWS, Salesforce, Azure research.",
  "files_touched": [
    "docs/monetization/W12_metrics_schema.md"
  ],
  "notes": [
    "Industry research complete (4 web searches).",
    "Schema includes 15 core metrics (MRR, ARPU, churn, etc.).",
    "NNP scoring integrated for metric prioritization.",
    "ETA: 60 minutes to completion."
  ]
}
```
````

**Example 3: Work Complete**
````markdown
```bus-status-v3
{
  "by": "CCM-α16",
  "phase": "2",
  "work_unit": "W12",
  "status": "done",
  "summary": "W12 (Metrics Schema) complete. 54-page production-ready document with industry benchmarks.",
  "files_touched": [
    "docs/monetization/W12_metrics_schema.md"
  ],
  "notes": [
    "Includes 15 core metrics, database schema, dashboard specs, KIO integration.",
    "Based on Google Cloud ($10.3B Q2), AWS Bedrock, Salesforce Agentforce, Azure OpenAI.",
    "Next: W1 (Capabilities Table) to map monetizable assets."
  ]
}
```
````

**Example 4: Blocked**
````markdown
```bus-status-v3
{
  "by": "CCM-α17",
  "phase": "2",
  "work_unit": "W5",
  "status": "blocked",
  "summary": "W5 (Service Layers) blocked - need SKU definitions from W4 first.",
  "files_touched": [],
  "notes": [
    "Cannot define service layers without knowing product SKUs.",
    "Waiting for W4 completion (estimated 2 hours).",
    "Alternative: Start W6 (Experiments Backlog) in parallel."
  ]
}
```
````

---

## TEMPLATE 2: bus-directive-v3 (Strategic Decisions)

**Purpose:** Document key decisions, strategy changes, priorities

**Copy-Paste Block:**
````markdown
```bus-directive-v3
{
  "by": "<agent_label>",
  "timestamp": "<YYYY-MM-DDTHH:MM:SSZ>",
  "directive_type": "<priority_shift|strategy_change|resource_allocation|omit_decision>",
  "subject": "<brief subject line>",
  "rationale": "<why this decision was made>",
  "impact": [
    "Affected work unit or team member",
    "Changed timeline or priority"
  ],
  "action_required": [
    "What needs to happen next",
    "Who is responsible"
  ]
}
```
````

**Example 1: Priority Shift**
````markdown
```bus-directive-v3
{
  "by": "CCM-α16",
  "timestamp": "2025-11-15T10:30:00Z",
  "directive_type": "priority_shift",
  "subject": "Focus exclusively on AiCan Studio (SKU-001) for first 90 days",
  "rationale": "NNP analysis shows SKU-001 scores 1.458 (KEEP), while API Service scores 0.294 (OMIT). Heavy competition from AWS/Azure makes API service unviable without $50K+ MRR traction from Studio first.",
  "impact": [
    "W4 (Product SKUs): API Service (SKU-002) deferred to Phase 3",
    "W6 (Experiments): YouTube monetization OMIT (12-week timeline, NNP 0.010)",
    "Timeline: Launch SKU-001 in 14 days (Week 1-2)"
  ],
  "action_required": [
    "CC: Deploy AiCan Studio with Clerk auth + Stripe billing (Week 1)",
    "CG: Create landing page + Product Hunt submission (Week 2)",
    "All: Focus marketing efforts on content creator persona"
  ]
}
```
````

**Example 2: OMIT Decision**
````markdown
```bus-directive-v3
{
  "by": "CCM-α16",
  "timestamp": "2025-11-15T11:00:00Z",
  "directive_type": "omit_decision",
  "subject": "OMIT: YouTube automation pipeline (W12 analysis)",
  "rationale": "NNP score: 0.010 (far below 0.40 threshold). 12-week timeline to monetization, algorithm risk, low ROI ($100-2K/mo AdSense). Better to use YouTube for marketing (showcase AiCan Studio demos), not revenue.",
  "impact": [
    "No resources allocated to YouTube automation",
    "DevAge/YOUTUBE_CONTENT_READY.md remains planning doc only",
    "YouTube API integration deferred indefinitely"
  ],
  "action_required": [
    "CG: Create YouTube channel for AiCan Studio demo videos (marketing only)",
    "CC: Use AiCan Studio to generate demo storybooks for YouTube content"
  ]
}
```
````

---

## TEMPLATE 3: bus-decision-v3 (KIO Framework Results)

**Purpose:** Document Keep/Integrate/Omit decisions with statistical backing

**Copy-Paste Block:**
````markdown
```bus-decision-v3
{
  "by": "<agent_label>",
  "timestamp": "<YYYY-MM-DDTHH:MM:SSZ>",
  "subject": "<capability or strategy being assessed>",
  "nnp_score": <0.000-2.000>,
  "decision": "<KEEP|INTEGRATE|OMIT>",
  "reasoning": {
    "impact": <1-10>,
    "feasibility": <1-10>,
    "accuracy": <1-10>,
    "actionability": <1-10>,
    "risk": <0.0-1.0>
  },
  "evidence": [
    "Data point 1 (with source)",
    "Data point 2 (with source)"
  ],
  "action": "<what to do next>",
  "revisit_conditions": "<when to re-evaluate (if OMIT or INTEGRATE)>"
}
```
````

**Example: AiCan Studio (KEEP)**
````markdown
```bus-decision-v3
{
  "by": "CCM-α16",
  "timestamp": "2025-11-15T09:45:00Z",
  "subject": "SKU-001: AiCan Studio (AI Storybook Generator)",
  "nnp_score": 1.458,
  "decision": "KEEP",
  "reasoning": {
    "impact": 10,
    "feasibility": 9,
    "accuracy": 9,
    "actionability": 9,
    "risk": 0.4
  },
  "evidence": [
    "Production-ready: apps/read package.json v4.0.0, Next.js 14, Gemini API integrated",
    "Market demand: $28.1B AI content market, 50M+ creators (source: Grand View Research)",
    "Competition pricing: Canva $13-30/mo, Adobe Express $10-55/mo → AiCan $19-49/mo (10x cheaper)",
    "Verified functionality: Story generation, Imagen 3, TTS, PDF/video export all tested"
  ],
  "action": "Deploy immediately. Week 1: Add Clerk auth + Stripe billing. Week 2: Launch on Product Hunt. Target: $2,500 MRR by day 30.",
  "revisit_conditions": "N/A (KEEP = production deployment)"
}
```
````

**Example: API Service (OMIT)**
````markdown
```bus-decision-v3
{
  "by": "CCM-α16",
  "timestamp": "2025-11-15T10:15:00Z",
  "subject": "Multi-Agent API Service",
  "nnp_score": 0.294,
  "decision": "OMIT",
  "reasoning": {
    "impact": 7,
    "feasibility": 6,
    "accuracy": 6,
    "actionability": 6,
    "risk": 0.6
  },
  "evidence": [
    "Code exists: aican/orchestrator/core.py, 50+ agent files",
    "No deployment: ps aux | grep aican = 0 processes running",
    "Heavy competition: AWS Bedrock ($90B cloud), Azure OpenAI, Zapier ($310M revenue)",
    "Market: $20.84B API marketplace, but saturated with established players"
  ],
  "action": "Defer to Phase 3 (after $50K MRR from AiCan Studio). Archive agent code for now.",
  "revisit_conditions": "ONLY revisit if: (1) AiCan Studio achieves $50K+ MRR, (2) 1,000+ customers, (3) <5% churn, (4) 10+ case studies, (5) differentiated positioning identified"
}
```
````

---

## TEMPLATE 4: bus-retro-v3 (Retrospective / Post-Mortem)

**Purpose:** Reflect on completed phases, extract lessons, improve process

**Copy-Paste Block:**
````markdown
```bus-retro-v3
{
  "by": "<agent_label>",
  "timestamp": "<YYYY-MM-DDTHH:MM:SSZ>",
  "phase": "<phase_number>",
  "duration": "<time_spent>",
  "work_units_completed": ["W1", "W2", "W3"],
  "what_went_well": [
    "Success or insight 1",
    "Success or insight 2"
  ],
  "what_went_wrong": [
    "Challenge or mistake 1",
    "Challenge or mistake 2"
  ],
  "lessons_learned": [
    "Lesson 1",
    "Lesson 2"
  ],
  "process_improvements": [
    "Change 1 for next phase",
    "Change 2 for next phase"
  ]
}
```
````

**Example: Phase 2 Retro**
````markdown
```bus-retro-v3
{
  "by": "CCM-α16",
  "timestamp": "2025-11-15T12:00:00Z",
  "phase": "2",
  "duration": "3 hours",
  "work_units_completed": ["W1", "W4", "W9", "W12"],
  "what_went_well": [
    "Industry research (Google, AWS, Salesforce, Azure) provided concrete pricing benchmarks",
    "KIO framework enabled data-driven decisions (6 KEEP, 9 INTEGRATE, 5 OMIT)",
    "W12 metrics schema directly maps to W1 capabilities and W4 SKUs (strong cohesion)",
    "Evidence-based approach prevented hallucinations (CLAUDE.md § 3.4 compliance)"
  ],
  "what_went_wrong": [
<<<<<<< HEAD
    "Could not access GitHub Issue #216_STATUS.md",
=======
    "Could not access GitHub Issue #216 directly (gh CLI denied), relied on ISSUE_525_STATUS.md",
>>>>>>> 5f5af4b36 (feat(P0/BXS): Python agent integration, dependency hardening, and deployment docs)
    "No multi-agent parallel execution (ran W1 → W4 → W9 → W12 sequentially)",
    "Spent 30 minutes on W2 (Entrypoints) before realizing W1 + W12 were higher priority"
  ],
  "lessons_learned": [
    "Always start with metrics (W12) and capabilities (W1) before defining products (W4)",
    "Use file-based status updates when gh CLI unavailable",
    "Prioritize KEEP capabilities (NNP ≥ 0.70) over INTEGRATE (0.40-0.69) for immediate ROI"
  ],
  "process_improvements": [
    "Next phase: Execute W1, W4, W12 in parallel using multiple CC workers",
    "Create local bus-log.md file if GitHub access blocked",
    "Add NNP scoring to all capability assessments before building (prevent wasted effort)"
  ]
}
```
````

---

## TEMPLATE 5: bus-handoff-v3 (Agent-to-Agent Handoff)

**Purpose:** Pass work cleanly to next agent or team member

**Copy-Paste Block:**
````markdown
```bus-handoff-v3
{
  "by": "<current_agent>",
  "to": "<next_agent or 'ANY'>",
  "timestamp": "<YYYY-MM-DDTHH:MM:SSZ>",
  "work_completed": [
    "Deliverable 1 (with file path)",
    "Deliverable 2 (with file path)"
  ],
  "work_remaining": [
    "Task 1 (priority: P0/P1/P2)",
    "Task 2 (priority: P0/P1/P2)"
  ],
  "context_needed": [
    "Key decision or constraint to know",
    "Dependency or blocker"
  ],
  "recommended_next_steps": [
    "Concrete action 1",
    "Concrete action 2"
  ]
}
```
````

**Example:**
````markdown
```bus-handoff-v3
{
  "by": "CCM-α16",
  "to": "CG (Product Lead) or ANY",
  "timestamp": "2025-11-15T13:00:00Z",
  "work_completed": [
    "W1: Capabilities Table (docs/monetization/W1_capabilities.md) - 20 capabilities assessed",
    "W4: Product SKUs (docs/monetization/W4_product_SKUs.md) - 5 SKUs defined with pricing",
    "W9: Bus Templates (docs/bus/W9_bus_templates.md) - 5 templates for team coordination",
    "W12: Metrics Schema (docs/monetization/W12_metrics_schema.md) - 15 metrics, database schema, dashboards"
  ],
  "work_remaining": [
    "W10: Summary Deck Outline (Priority: P1) - 10-15 slide deck for leadership",
    "W11: Issue Backlog (Priority: P1) - 20-30 GitHub issues for eng + GTM tasks",
    "W6: Growth Experiments (Priority: P2) - 5-10 near-zero-code experiments",
    "Week 1 Execution: Deploy AiCan Studio with auth + billing (Priority: P0)"
  ],
  "context_needed": [
    "DECISION: Focus on SKU-001 (AiCan Studio) exclusively for first 90 days (NNP 1.458)",
    "OMIT: API Service (NNP 0.294), YouTube automation (NNP 0.010), Chrome extension (payment blocked)",
    "KEEP: 6 capabilities (Studio, Stripe, Scientific Method, Cloud Build, Monitoring, BigQuery)",
    "Target: $2,500 MRR by day 30, $10,000 MRR by day 90"
  ],
  "recommended_next_steps": [
    "CG: Review W4 (Product SKUs), approve pricing tiers for AiCan Studio",
    "CC: Execute Week 1 deployment (Clerk auth + Stripe billing + Vercel deploy)",
    "KM: Create W10 (Summary Deck Outline) for leadership presentation",
    "ALL: Align on SKU-001 priority, defer all OMIT/INTEGRATE capabilities to Month 2+"
  ]
}
```
````

---

## USAGE PATTERNS

### **Pattern 1: Daily Standup (Async)**
```
Morning: Post bus-status-v3 (status: "online", what you're working on)
Midday: Post bus-status-v3 (status: "in_progress", progress update)
Evening: Post bus-status-v3 (status: "done" or "blocked", what you shipped)
```

### **Pattern 2: Strategic Pivot**
```
1. Post bus-decision-v3 (OMIT or KEEP decision with NNP score)
2. Post bus-directive-v3 (new priority or resource allocation)
3. Tag affected team members
```

### **Pattern 3: Phase Completion**
```
1. Post bus-retro-v3 (what went well, lessons learned)
2. Post bus-handoff-v3 (pass to next agent)
3. Post bus-status-v3 (status: "done", phase complete)
```

---

## BEST PRACTICES

### Do's ✅
- **Be specific:** "Deployed AiCan Studio to Vercel" not "Made progress"
- **Include file paths:** Always list files changed
- **Timestamp everything:** Use ISO 8601 format (YYYY-MM-DDTHH:MM:SSZ)
- **Reference work units:** W1, W2, W12 for traceability
- **Quantify impact:** "$2,500 MRR target" not "good revenue"

### Don'ts ❌
- **Don't guess:** Use "UNKNOWN" if uncertain, not made-up numbers
- **Don't abbreviate:** Write "Monthly Recurring Revenue" first, then MRR
- **Don't hide failures:** Blocked is better than false "done"
- **Don't batch updates:** Post as you go, not end-of-week dump
- **Don't skip evidence:** Always cite sources (W1, W12, web search, code scan)

---

## QUICK REFERENCE CARD

```
┌─────────────────────────────────────────────────┐
│ BUS TEMPLATE QUICK REFERENCE                    │
├─────────────────────────────────────────────────┤
│ WHEN                       USE TEMPLATE         │
├─────────────────────────────────────────────────┤
│ Starting work              bus-status-v3        │
│ Making progress            bus-status-v3        │
│ Finishing work             bus-status-v3        │
│ Blocked/stuck              bus-status-v3        │
│ Strategic decision         bus-directive-v3     │
│ KIO assessment             bus-decision-v3      │
│ Phase complete             bus-retro-v3         │
│ Handing off work           bus-handoff-v3       │
└─────────────────────────────────────────────────┘

STATUS VALUES:
  online       = Just started, scanning context
  in_progress  = Actively working on task
  done         = Task complete, deliverable ready
  blocked      = Stuck, need help or dependency

DECISION VALUES:
  KEEP       = NNP ≥ 0.70 (deploy immediately)
  INTEGRATE  = NNP 0.40-0.69 (test & adapt)
  OMIT       = NNP < 0.40 (deprioritize or archive)
```

---

## DOCUMENT STATUS

**Status:** PRODUCTION-READY
**Next Review:** 2025-11-22 (7 days)
**Owner:** CCM-α16 (Claude Code Monetization)
**Usage:** All team members (CC, CG, KM, TAA, etc.)

**VERDICT:** Use these templates for all Issue #216 communication. Enables async coordination, clear handoffs, and evidence-based decision tracking.

---

**CCM-α16 signing off.** 🚀
