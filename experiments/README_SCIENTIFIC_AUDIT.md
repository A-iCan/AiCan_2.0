# AiCan 2.0 Scientific Audit - Quick Start

**Date:** 2025-11-17
**Purpose:** Scientific KEEP/INTEGRATE/OMIT analysis with industry best practices emulation

## Files Created

1. **`SCIENTIFIC_AUDIT_REPORT.md`** - Comprehensive audit report
   - Agent categorization matrix
   - KEEP/INTEGRATE/OMIT recommendations
   - Industry best practices analysis
   - Next steps timeline

2. **`exp_inbox_brain_h_integration.py`** - Inbox Brain experiment
   - Hypothesis: Unified email agent increases useful actions by ≥20%
   - Tests EmailAgent + GmailProductAgent consolidation

3. **`exp_presence_brain_h_integration.py`** - Presence Brain experiment
   - Hypothesis: Unified social agent increases engagement by ≥15%
   - Tests FacebookAgent + InstagramAgent consolidation

4. **`exp_sales_brain_h_integration.py`** - Sales Brain experiment
   - Hypothesis: Unified sales agent increases conversions by ≥25%
   - Tests ProductAgent + SalesAgent + CostMonitoring consolidation

## Quick Start

### 1. Read the Audit Report

```bash
cat experiments/SCIENTIFIC_AUDIT_REPORT.md
```

**Key Findings:**
- ✅ Dev Scientific Method framework fully implemented (world-class)
- ⚠️ 21 agents to consolidate or archive (high redundancy)
- ⚠️ 22.6% test coverage (target: 60%+)
- ✅ Strong industry alignment (Salesforce, Google, AWS patterns)

### 2. Run Demonstration Experiments

Each experiment uses stub data for demonstration. In production, you must collect real metrics first.

```bash
# Inbox Brain (EmailAgent + GmailProductAgent)
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 experiments/exp_inbox_brain_h_integration.py

# Presence Brain (FacebookAgent + InstagramAgent)
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 experiments/exp_presence_brain_h_integration.py

# Sales Brain (ProductAgent + SalesAgent + CostMonitoring)
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 experiments/exp_sales_brain_h_integration.py
```

**Expected Output:**
- Loads metrics (stub data if files not found)
- Computes observations
- Runs guardrail tests (will fail if test files don't exist)
- Evaluates using Dev Scientific Method
- Makes KEEP/INTEGRATE/OMIT decision
- Saves results to `experiments/*_brain_results.json`

### 3. Production Workflow

To run these experiments properly:

#### Step 1: Collect Baseline Metrics

```bash
# Example for Inbox Brain (you need to implement these collectors)
# Collect metrics from current EmailAgent + GmailProductAgent
python experiments/collect_inbox_metrics.py --mode=baseline --output=baseline_inbox.json

# Collect for 30+ data points (statistical validity)
# Expected format:
# {
#   "useful_action_rate": [0.30, 0.32, 0.28, ...],
#   "mis_action_rate": [0.01, 0.01, 0.02, ...],
#   "security_incident_rate": [0.0, 0.0, 0.0, ...],
#   "processing_latency_ms": [450, 480, 520, ...]
# }
```

#### Step 2: Implement Consolidation

```bash
# Create unified brain module
# Example: aican/brains/inbox_brain.py

# Merge agent logic from:
# - aican/agents/email_agent.py
# - aican/agents/gmail_product_agent.py

# Keep EmailMaintenanceEngine as separate daemon
```

#### Step 3: Write Tests

```bash
# Create test file with guardrail tests
# Example: tests/test_inbox_brain.py

# Must include tests specified in hypothesis.guardrail_tests:
# - test_email_classification
# - test_gmail_api_integration
# - test_security_scanning
# - test_style_learning
```

#### Step 4: Collect Variant Metrics

```bash
# Run new InboxBrain implementation
# Collect metrics (30+ data points)
python experiments/collect_inbox_metrics.py --mode=variant --output=variant_inbox.json
```

#### Step 5: Run Experiment

```bash
# This will now use real metrics instead of stub data
PYTHONPATH=/home/user/AiCan_2.0:$PYTHONPATH python3 experiments/exp_inbox_brain_h_integration.py

# Decision logic:
# - If NNP ≥ 0.70 AND guardrails pass → KEEP (deploy to production)
# - If NNP 0.40-0.69 → INTEGRATE (conditional use, more testing)
# - If NNP < 0.40 → OMIT (rollback, archive learnings)
```

## Recommendations Summary

### KEEP (13 agents)

**Core Platform:**
- Orchestrator, Agent Registry, Metrics Collector, Command Center, Trust Layer, Dev Scientific Method

**Production Agents:**
- EmailMaintenanceEngine (daemon)
- FacebookAgent, InstagramAgent (aican/agents/social/)
- ProductAgent (H59), SalesAgent, CostMonitoringAgent, NotionIntegrationAgent

### INTEGRATE (3 agents)

**Inbox Brain:**
- EmailAgent → merge into InboxBrain
- GmailProductAgent → merge into InboxBrain

**Sales Brain:**
- LeadScoringAgent → merge into SalesAgent (if separate)

### OMIT (5 agents)

**Duplicates & Legacy:**
- `gmail_mvp_agent.py` (legacy MVP)
- `gmail_product_agent_v2.py` (duplicate)
- `agents/social/facebook_agent.py` (duplicate)
- `agents/social/instagram_agent.py` (duplicate)
- `fb_ig_agent.py` (legacy)

## Timeline

**Week 1:** Collect baseline metrics
**Week 2-3:** Implement consolidations with experiments
**Week 4:** Validate experiments, make KEEP/INTEGRATE/OMIT decisions
**Week 5:** Archive deprecated agents, update documentation

## Industry Best Practices Applied

### Emulated Patterns

1. **Google (Vertex AI / Workspace)**
   - Event-driven Gmail/Calendar integration
   - Multi-model routing

2. **Meta (Business Messaging)**
   - WhatsApp/IG/FB orchestration
   - AI-assisted replies

3. **xAI (Grok)**
   - Fewer specialized agents, stronger reasoning
   - LLM for high-level decisions only

4. **AWS (Bedrock Agents)**
   - Declarative agent configs
   - A/B testing framework (implemented via Dev Scientific Method)

5. **Microsoft (Copilot)**
   - Permissions via Graph API pattern
   - Explainability (reason field for all actions)

6. **Salesforce (Agentforce)**
   - CRM-native agents
   - Trust layer between LLM and customer data
   - Pre-built skills

### Gaps Identified

1. ⚠️ **Event Bus:** Need explicit event bus (recommend Redis Pub/Sub or AWS EventBridge pattern)
2. ⚠️ **Multi-tenancy:** Need row-level security for multi-tenant isolation
3. ⚠️ **SLO Definitions:** Need explicit SLOs (recommend P95 latency ≤5s, error rate ≤0.5%)
4. ⚠️ **Agent Configs:** Consider YAML/JSON declarative configs (AWS Bedrock pattern)

## Dev Scientific Method Framework

Already fully implemented in `aican/science/`:

- **`dev_method.py`** - Core evaluation primitives (MetricSpec, Hypothesis, evaluate_experiment)
- **`scientific_method.py`** - H0M + KIO decision framework with NNP scoring
- **Statistical validation** - Built-in (n ≥ 30, p < 0.05)
- **Experiment registry** - Automated tracking in `experiments/registry.json`

**Competitive Advantage:** This framework exceeds industry standards (Meta Gatekeeper / AWS SageMaker level).

## Questions?

See the full audit report for detailed analysis:
```bash
cat experiments/SCIENTIFIC_AUDIT_REPORT.md
```

---

**Framework Version:** AiCan Dev Scientific Method v1.0
**Compliance:** SOP v25.1, H0M + KIO, F²S²
