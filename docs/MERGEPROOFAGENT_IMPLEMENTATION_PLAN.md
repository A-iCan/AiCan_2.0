# MergeProofAgent Implementation Plan

**Authority:** SOP v25.2 § IFF Protocol
**Phase:** Phase 3 (Post Phase 1 API Service Completion)
**Timeline:** Weeks 4-6 (after CU4 Phase 1 completes)
**NNP Target:** 0.75+ (from current 0.30)

---

## Executive Summary

MergeProofAgent is an autonomous agent that orchestrates the MergeProof monetization engine. It will:

1. **Execute revenue campaigns** autonomously (email, LinkedIn, ads)
2. **Manage lead scoring** and qualification
3. **Handle sales outreach** following warm email sequence
4. **Track experiment metrics** and update science notebooks
5. **Escalate to human** when manual intervention needed

This plan is prepared in parallel with Phase 1 (API service) to enable rapid Phase 3 launch.

---

## Phase Dependencies

```
Phase 1 (CU4): Build MergeProof API service
├── Create REST API endpoints for:
│   ├── GET /api/mergeproof/health
│   ├── POST /api/mergeproof/experiments
│   ├── POST /api/mergeproof/leads/score
│   └── POST /api/mergeproof/campaigns/execute
└── Timeline: 2-3 weeks

Phase 2 (CU1): Build Python SDK
├── Wrap Phase 1 API endpoints
├── Add local caching + offline mode
└── Timeline: Weeks 1-3 (parallel with Phase 1)

Phase 3 (CC2): Build MergeProofAgent
├── Integrate Phase 2 SDK
├── Implement autonomous orchestration
├── Timeline: Weeks 4-6 (after Phase 1 API ready)
└── BLOCKED UNTIL: Phase 1 API endpoints available
```

---

## Architecture

### Agent Hierarchy

```
MergeProofAgent (Supervisor)
├── CampaignOrchestrator
│   ├── EmailCampaignAgent
│   ├── LinkedInOutreachAgent
│   ├── HackerNewsPostAgent
│   └── RedditPostAgent
├── LeadScoringAgent
│   ├── BANTScoringAgent
│   ├── CompanyResearchAgent
│   └── PainPointAnalyzer
├── ExperimentTracker
│   ├── MetricsCollector
│   ├── ScienceNotebookUpdater
│   └── NNPCalculator
└── SalesEscalation
    ├── HumanReviewQueue
    └── SlackNotifier
```

### State Machine

```
START
  ↓
[1] LOAD_EXPERIMENTS
  ↓
[2] SCORE_LEADS (Thompson Sampling)
  ↓
[3] SELECT_CAMPAIGN (Multi-armed bandit)
  ↓
[4] EXECUTE_CAMPAIGN
  ├─ SUCCESS → [5] LOG_METRICS → LOOP
  ├─ ERROR → [6] ESCALATE → HUMAN_REVIEW
  └─ TIMEOUT → [6] ESCALATE → HUMAN_REVIEW
  ↓
[7] UPDATE_SCIENCE_NOTEBOOK
  ↓
[8] CALCULATE_NNP
  ↓
REPEAT (every 6 hours)
```

---

## Implementation Checklist

### Phase 3 Week 1: Foundation

- [ ] Create `aican/agents/mergeproof_agent.py` (main agent class)
- [ ] Create `aican/agents/campaign_orchestrator.py` (campaign execution)
- [ ] Create `aican/agents/lead_scoring_agent.py` (BANT scoring)
- [ ] Create `aican/agents/experiment_tracker.py` (metrics + science notebook)
- [ ] Implement SDK integration tests
- [ ] Test with mock API responses

**Success Criteria:**
- All 4 agent classes instantiate without errors
- Mock campaign execution completes successfully
- Science notebook receives test log entries

### Phase 3 Week 2: Campaign Execution

- [ ] Implement email campaign execution (via Phase 2 SDK)
- [ ] Implement LinkedIn outreach orchestration
- [ ] Implement HackerNews post creation
- [ ] Implement Reddit post creation
- [ ] Add rate limiting and throttling
- [ ] Add error handling and retries

**Success Criteria:**
- Execute 5 test campaigns (1 per channel)
- Measure delivery/engagement for each
- Log metrics to science notebook

### Phase 3 Week 3: Intelligence & Autonomy

- [ ] Implement Thompson Sampling for lead selection
- [ ] Implement multi-armed bandit for campaign selection
- [ ] Implement autonomous decision-making
- [ ] Implement human escalation for edge cases
- [ ] Add monitoring and alerting

**Success Criteria:**
- Agent makes autonomous decisions without human input
- Escalations work correctly for edge cases
- Monitoring dashboard shows real-time metrics

---

## Integration Points

### Phase 1 API Endpoints (Required)

```python
# Health check
GET /api/mergeproof/health

# Experiment management
GET /api/mergeproof/experiments/list
POST /api/mergeproof/experiments/{exp_id}/log_event
POST /api/mergeproof/experiments/{exp_id}/update_metrics

# Lead scoring
POST /api/mergeproof/leads/score
  input: {lead_id, company, email, title, company_size, tech_stack}
  output: {score, confidence, recommendation}

# Campaign execution
POST /api/mergeproof/campaigns/execute
  input: {campaign_type, lead_ids, template, schedule}
  output: {job_id, status, scheduled_time}

# Results tracking
GET /api/mergeproof/campaigns/{job_id}/status
GET /api/mergeproof/campaigns/{job_id}/results
```

### Phase 2 SDK (Required)

```python
from aican_sdk import MergeProofClient

client = MergeProofClient(api_url="https://api.mergeproof.dev", auth_token="...")

# Experiment management
experiments = client.experiments.list()
client.experiments.log_event(exp_id, event_type, data)

# Lead scoring
scores = client.leads.score_batch(leads)

# Campaign execution
campaign = client.campaigns.execute(
    campaign_type="email",
    leads=leads,
    template="warm_email_sequence",
)

# Track results
status = client.campaigns.get_status(campaign.job_id)
results = client.campaigns.get_results(campaign.job_id)
```

---

## Autonomous Decision Framework

### Thompson Sampling (Lead Selection)

```python
# For each lead, estimate conversion probability
# Using Bayesian posterior based on observed conversions

lead_scores = [
    {"lead_id": "L1", "p_convert": 0.15, "confidence": 0.8},
    {"lead_id": "L2", "p_convert": 0.08, "confidence": 0.6},
    {"lead_id": "L3", "p_convert": 0.20, "confidence": 0.5},
]

# Sample from posterior distribution
# Contact highest-expected-value leads first
selected_leads = sample_thompson(lead_scores, n=10)
```

### Multi-Armed Bandit (Campaign Selection)

```python
# For each campaign channel, track effectiveness

campaign_metrics = {
    "email": {"conversions": 45, "trials": 500, "ucb": 0.12},
    "linkedin": {"conversions": 12, "trials": 200, "ucb": 0.09},
    "hn_post": {"conversions": 8, "trials": 100, "ucb": 0.14},
    "reddit": {"conversions": 5, "trials": 150, "ucb": 0.08},
}

# Select campaign with highest Upper Confidence Bound
best_campaign = max(campaign_metrics, key=lambda x: x["ucb"])
# Likely: "hn_post" (0.14)
```

---

## Monitoring & Observability

### Key Metrics

```
Per-Lead:
├── lead_score (0-100)
├── contact_attempt_count
├── last_contact_date
├── conversion_probability
└── contact_value (estimated)

Per-Campaign:
├── total_leads_contacted
├── response_rate (%)
├── conversion_rate (%)
├── revenue_generated ($)
├── cost_per_acquisition ($)
└── roi (%)

System:
├── campaigns_active
├── autonomous_decisions_made
├── escalations_triggered
├── error_rate (%)
└── last_successful_execution_time
```

### Science Notebook Entries

```json
{
  "timestamp": "2025-11-20T06:00:00Z",
  "experiment_id": "P3-001-mergeproof-agent",
  "event_type": "CAMPAIGN_EXECUTED",
  "campaign_type": "email",
  "metrics": {
    "leads_contacted": 50,
    "open_rate": 0.24,
    "click_rate": 0.08,
    "reply_rate": 0.04,
    "scheduled_calls": 2,
    "revenue_impact": "$500"
  },
  "decision_context": {
    "thompson_sampling_applied": true,
    "bandit_selection": "email",
    "confidence_score": 0.88
  },
  "next_action": "wait_24h_then_followup"
}
```

---

## Success Metrics (NNP Target: 0.75)

### Gate Progression

```
Gate 1 (Code exists):
  ✓ MergeProofAgent class created
  ✓ All sub-agents implemented
  ✓ SDK integration wired
  → NNP: 0.50

Gate 2 (Code imports):
  ✓ All modules import without errors
  ✓ Dependencies resolved
  → NNP: 0.60

Gate 3 (Configuration):
  ✓ API endpoints configured
  ✓ Auth tokens set
  ✓ Science notebook connected
  → NNP: 0.65

Gate 4 (Unit Test):
  ✓ Send 10 test campaigns
  ✓ Measure delivery/engagement
  ✓ Autonomous decisions work
  → NNP: 0.72

Gate 5 (Integration):
  ✓ Execute 100 real leads
  ✓ Track revenue impact
  ✓ Verify NNP > 0.70
  → NNP: 0.80
```

### Business Metrics

Target for Week 6:
- **50 leads contacted** (autonomous outreach)
- **10% response rate** (5 responses)
- **20% call booking rate** (1 demo scheduled)
- **$5,000 ARR pipeline** (from metric-driven selection)
- **NNP ≥ 0.75** (exceeds KEEP threshold)

---

## Risk Assessment

### High Risk

1. **Phase 1 API delays** → Blocks all Phase 3 work
   - Mitigation: Work in parallel with mock API

2. **SDK bugs** → Agent can't execute campaigns
   - Mitigation: Comprehensive SDK testing

3. **Lead scoring inaccuracy** → Wasted outreach on poor fits
   - Mitigation: Thompson Sampling reduces this

### Medium Risk

1. **Campaign execution failures** → No revenue
   - Mitigation: Robust error handling + escalation

2. **Science notebook corruption** → Can't track progress
   - Mitigation: Append-only logging + backups

### Low Risk

1. **Autonomous decisions suboptimal** → Less revenue than manual
   - Mitigation: Iterative refinement, real data feedback

---

## Timeline

```
Week 0: Preparation (Now)
  - Prepare this plan
  - Design architecture
  - Coordinate with CU4 Phase 1 schedule

Week 1-2: CU4 Phase 1 (API Service)
  - Build REST API endpoints
  - CC2 prepares foundation in parallel

Week 3: CU1 Phase 2 (Python SDK)
  - Build SDK wrapper
  - CC2 builds MergeProofAgent foundation

Week 4-5: CC2 Phase 3 (Agent + Campaign Execution)
  - Build campaign orchestrator
  - Implement autonomous decision-making
  - Test with real leads

Week 6: Refinement & Scale
  - Measure NNP progress
  - Refine lead scoring
  - Scale to 100+ leads
  - Calculate final NNP

Target Completion: Dec 1, 2025
Target NNP: 0.75+
```

---

## Next Steps (Awaiting Approval)

1. **GG:** Approve Phase 1/2/3 timeline
2. **CU4:** Begin Phase 1 API service (Week 1)
3. **CU1:** Queue Phase 2 SDK (Week 3)
4. **CC2:** Begin Phase 3 foundation work (Week 1)

---

**Document Created:** 2025-11-20T05:15:00Z
**Status:** Ready for Implementation
**NNP Projection:** 0.75+ (exceeds 0.70 KEEP threshold)

🤖 **CC2 - Phase 3 Planning Complete**
