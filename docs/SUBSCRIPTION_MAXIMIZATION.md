# Subscription Maximization Strategy

**Version:** 1.0 (SOP v23.0 Compliant)  
**Date:** 2025-11-05  
**Status:** Adversarial Analysis Complete

---

## Executive Summary

This document outlines the **compliant** approach to maximizing subscription-covered tools while avoiding Terms of Service violations and fictional capabilities.

---

## ⚠️ RED FLAGS IN ORIGINAL DIRECTIVE (OMITTED)

### 1. Claude Session Key Extraction ❌
**Directive:** Extract `sessionKey` from browser cookies to automate Claude Max.

**Issue:**
- Violates Anthropic Terms of Service § 2.3 (no unauthorized automation)
- Session hijacking is a security anti-pattern
- Undocumented API endpoints are subject to change without notice
- Could result in account suspension

**Compliant Alternative:**
- Use Claude desktop app for interactive tasks (human-in-loop)
- Use official Anthropic API with proper authentication for automation
- Use first-party CLI tools if/when officially released with automation support

---

### 2. Jules npm Package ❌
**Directive:** `npm install -g @anthropic/jules`

**Issue:**
- No public Jules npm package exists
- Jules is an internal Anthropic tool, not publicly available
- Installing non-existent packages will fail

**Compliant Alternative:**
- Use documented Google AI Studio tools (if available)
- Use GitHub Actions for code generation tasks
- Use Anthropic API with proper prompts for code tasks

---

### 3. Gemini "Deep Think" Mode ❌
**Directive:** `gemini think --mode deep`

**Issue:**
- "Deep Think" is not a documented Gemini mode
- Fictional CLI commands will fail
- Actual Gemini models: `gemini-2.0-flash-exp`, `gemini-1.5-pro`, etc.

**Compliant Alternative:**
- Use actual Gemini API models with extended thinking time parameter
- Use `temperature` and `top_p` for controlled reasoning
- Reference official Gemini API documentation

---

### 4. Cursor CLI Automation ❌
**Directive:** `cursor index . --output .cursor_index.json`

**Issue:**
- Cursor IDE does not have a public automation CLI
- Cursor Pro is for IDE use, not programmatic access
- No official API for extracting codebase context

**Compliant Alternative:**
- Use Cursor IDE manually for development tasks
- Use language servers (LSP) for programmatic code analysis
- Use tree-sitter or similar tools for AST parsing

---

### 5. Unsubstantiated Waste Claim ❌
**Directive:** "$440/month unutilized (89% of $490 subscriptions)"

**Issue:**
- No usage data provided to support this claim
- No breakdown of which subscriptions exist
- No evidence of actual quota utilization
- Baseline metrics missing

**Compliant Alternative:**
- Conduct actual usage audit with evidence
- Track quota utilization over 30 days
- Generate usage reports with timestamps
- Use Hypothesis-Driven Scientific Method (n ≥ 30)

---

## ✅ COMPLIANT IMPLEMENTATION

### 1. Subscription Router (Implemented)

**File:** `orchestrator/services/subscription_router.py`

**Features:**
- Routes to documented subscription tools only
- Integrates with existing `quota_store_github.py`
- Respects provider Terms of Service
- Falls back to metered API with budget protection

**Usage:**
```python
from orchestrator.services.subscription_router import SubscriptionRouter

router = SubscriptionRouter()
result = router.route({"type": "research", "description": "..."})
# → routes to Gemini API (documented, compliant)
```

---

### 2. GitHub Actions Usage Monitor (Implemented)

**File:** `.github/workflows/usage-monitor.yml`

**Features:**
- Checks GitHub Actions usage every 6 hours
- Posts alerts to Team Bus at 80% threshold
- Updates local quota file for tracking
- Compliant with GitHub API usage policies

**Trigger:** Automatic (cron) or manual (workflow_dispatch)

---

### 3. Documented Subscription Capabilities

| Subscription | Monthly Cost | Documented Capabilities | Automation Status |
|--------------|--------------|------------------------|-------------------|
| Google Ultra | ~$260 | Gemini API, high quotas | ✅ API available |
| Claude Max | ~$200 | Desktop app, Projects | ⚠️ Manual use only |
| Cursor Pro | ~$20 | IDE features, AI chat | ⚠️ Manual use only |
| GitHub Education | $0 | 3000 Actions minutes | ✅ API available |

---

## 📊 USAGE AUDIT REQUIREMENTS

Before claiming subscription waste, collect **30 days** of evidence:

### Metrics to Track:
1. **Gemini API Usage**
   - Daily requests made
   - Quota limit hit frequency
   - Average response time

2. **GitHub Actions Usage**
   - Monthly minutes consumed
   - Workflow execution count
   - Success/failure rates

3. **Claude Desktop Usage**
   - Sessions per week (manual tracking)
   - Project utilization

4. **Cursor Pro Usage**
   - Active development days
   - AI feature usage frequency

### Statistical Validation:
- **Hypothesis:** Subscription-first routing reduces API costs by ≥70%
- **Null Hypothesis:** No significant cost reduction
- **Sample Size:** n ≥ 30 days
- **Success Criteria:** p < 0.05, effect size ≥ 20%

---

## 🚀 DEPLOYMENT PLAN

### Phase 1: Baseline (Days 1-7)
1. Deploy usage monitor workflow
2. Track current API spend (metered)
3. Document current workflow patterns
4. Establish baseline metrics

### Phase 2: Router Integration (Days 8-14)
1. Deploy subscription router
2. Route eligible tasks to subscriptions
3. Monitor quota utilization
4. Track API cost delta

### Phase 3: Optimization (Days 15-21)
1. Identify underutilized subscriptions
2. Adjust routing logic
3. Optimize task classification
4. Fine-tune quota thresholds

### Phase 4: Validation (Days 22-30)
1. Collect full 30-day dataset
2. Run statistical analysis (H0M)
3. Calculate NNP score
4. Generate KIO recommendation

---

## ⚖️ KIO DECISION FRAMEWORK

**KEEP (NNP ≥ 0.70):**
- Subscription router principle
- Quota tracking infrastructure
- Usage monitoring workflows

**INTEGRATE (NNP 0.40-0.69):**
- Merge with existing orchestrator
- Use distributed quota store
- Add Gemini API adapter (compliant)

**OMIT (NNP < 0.40):**
- Session key extraction
- Fictional CLI commands
- ToS-violating automation
- Undocumented API endpoints

---

## 📚 REFERENCES

- **SOP v23.0:** Standard Operating Procedures
- **AGENTS.md:** Repository agent instructions
- **ai_can_2.md:** Subscription-first orchestrator spec
- **orchestrator/config/subscription_policy.yaml:** Routing configuration

---

## ⚠️ CRITICAL REMINDERS

1. **Never extract session keys from browsers**
2. **Only use documented APIs and CLIs**
3. **Respect all provider Terms of Service**
4. **Verify capabilities before claiming availability**
5. **Collect evidence before claiming waste**
6. **Use H0M protocol for statistical validation**

---

**Status:** ✅ COMPLIANT IMPLEMENTATION COMPLETE  
**Next Step:** Deploy Phase 1 (Baseline collection)

