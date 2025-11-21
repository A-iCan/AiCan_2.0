# MergeProof Experiment Schema v2 - Microsoft ExP + Salesforce Einstein Alignment
**Date:** 2025-11-20  
**Authority:** SOP v25.2 § Scientific Method Framework  
**Correlation ID:** `cc-exp-einstein-alignment-20251120`

---

## Executive Summary

This document defines the v2 experiment schema for MergeProof monetization, aligned with Microsoft ExP (experimentation platform) and Salesforce Einstein (AI-CRM) patterns. All MergeProof offers, prices, and channels must be defined as experiments with hypotheses, metrics, and status lifecycle.

---

## Core Principles (Microsoft ExP)

1. **Everything is an experiment** - Features, UI, pricing, channels are all controlled experiments
2. **Overall Evaluation Criterion (OEC)** - Primary business metrics (revenue, engagement)
3. **Guardrail metrics** - Must not deteriorate beyond thresholds (latency, error rate, refunds)
4. **Trustworthiness** - Automated anomaly detection, false positive prevention
5. **Data-driven decisions** - "Listen to your customers, not the HiPPO"

---

## Core Principles (Salesforce Einstein)

1. **Tight revenue integration** - Lead scoring, opportunity scoring, churn prediction
2. **Actionable AI** - "Next best action" recommendations, automated outreach
3. **Data quality guardrails** - Data cleaning, unified architecture, clear governance
4. **Experimentation in revenue loop** - Subject line tests, campaign comparisons, lead routing

---

## Schema Structure

### Required Fields

```yaml
- id: unique_experiment_identifier
  hypothesis: "Clear, testable hypothesis with specific targets"
  product: mergeproof_ci | mergeproof_audit
  segment:
    role: ["CTO", "VP Engineering", "Head of Engineering"]
    company_size_engineers:
      min: 20
      max: 200
    tech_stack: ["react", "nextjs", "typescript"]
    verticals: ["B2B SaaS", "Fintech-lite"]  # Optional
  offer:
    type: one_off_audit | subscription
    name: "Human-readable offer name"
    price_usd: 4000  # For one-off
    price_usd_per_repo_per_month: 499  # For subscription
    scope:
      max_repos: 1
      max_loc: 100000
      includes: [...]
      exclusions: [...]  # Explicit "We do NOT" list
    sla_days: 7
  channel:
    type: outbound_email | linkedin_outbound | warm_intro
    sequence_template: "path/to/template.md"
    multichannel: ["linkedin_dm", "email"]  # Optional
    touches: 4
    followup_cadence_days: [2, 5, 10]  # Optional
  metrics:
    primary_oec:
      - name: revenue_per_eng_hour  # For audits
        definition: "Total closed revenue / internal hours spent"
      - name: mrr  # For subscriptions
        definition: "Monthly recurring revenue"
    primary:
      - name: close_rate
        target_min: 0.01
        min_samples: 30
      - name: reply_rate
        target_min: 0.05
        min_samples: 30
    guardrails:
      - name: avg_delivery_overrun_days
        max: 2
      - name: refund_rate
        max: 0.05
      - name: client_nps
        min: 8
  logging:
    sink: "DevAge/monetization/validation_reports/"
    format: "yaml" | "json" | "jsonl"
    evaluator_script: "scripts/monetization_sprint.py"
  status: idea | running | candidate | production | pruned
  owner: "mergeproof-core"
  created: "2025-11-20"
  updated: "2025-11-20"  # Auto-updated by lifecycle manager
  notes: "Optional notes about experiment design or learnings"
```

---

## Status Lifecycle

1. **idea** - Defined but not yet executed (waiting for resources)
2. **running** - Currently executing, collecting data
3. **candidate** - Early results promising, needs more data (n < min_samples)
4. **production** - Validated (n ≥ min_samples, all targets met), appears in pricing docs
5. **pruned** - Failed validation (NNP < 0.40), removed from active experiments

**Promotion Rules:**
- `idea` → `running`: When first validation report is logged
- `running` → `candidate`: When n < min_samples but metrics are promising
- `candidate` → `production`: When n ≥ min_samples AND all primary targets met AND guardrails pass
- `*` → `pruned`: When NNP < 0.40 OR guardrail violations persist

---

## Validation Report Format

### YAML Format (Recommended)

```yaml
# DevAge/monetization/validation_reports/VALIDATION_REPORT_mp_pilot_4k_email_cto_2025-11-19.yaml

experiment_id: mp_pilot_4k_email_cto
period:
  start: 2025-11-01
  end: 2025-11-19
execution:
  outbound_sent: 40
  replies: 6
  meetings_booked: 3
  proposals_sent: 2
  deals_closed: 1
  revenue_closed_usd: 4000
  internal_hours_spent: 9.5
derived_metrics:
  reply_rate: 0.15
  meeting_rate: 0.075
  close_rate: 0.025
  revenue_per_eng_hour: 421.05
  refund_rate: 0.0
  avg_delivery_overrun_days: 1
  client_nps: 9
status_evaluation:
  meets_primary_targets: true
  meets_guardrails: true
  recommendation: "promote_to_production"
notes: >
  Strong signals. Promote to 'production' offer. Consider testing $5k
  variant with added CI integration to compare revenue_per_eng_hour.
```

### JSONL Format (Alternative)

```json
{"experiment_id": "mp_pilot_4k_email_cto", "timestamp": "2025-11-19T12:00:00Z", "metrics": {"reply_rate": 0.15, "close_rate": 0.025}, "samples": {"contacted": 40, "responded": 6, "deals": 1}}
```

---

## Example Experiments

### Example 1: Pilot Hardening Audit

```yaml
- id: mp_pilot_4k_email_cto
  hypothesis: >
    A $4,000 "Pilot Hardening Audit" positioned as risk reduction
    before a major launch will achieve >= 5% reply rate and >= 1%
    close rate from warm CTO introductions at 20–200 engineer orgs.
  product: mergeproof_audit
  segment:
    role: ["CTO", "VP Engineering", "Head of Engineering"]
    company_size_engineers:
      min: 20
      max: 200
    tech_stack: ["react", "nextjs", "typescript"]
  offer:
    type: one_off_audit
    name: "Pilot Hardening Audit"
    price_usd: 4000
    scope:
      max_repos: 1
      max_loc: 100000
      includes:
        - performance_audit
        - accessibility_audit
        - design_system_consistency_review
        - technical_privacy_posture_review
        - 1_merge_candidate_pr
        - 1_video_walkthrough
    sla_days: 7
    exclusions:
      - legal_compliance_certification
      - 24h_full_scope_delivery
      - guaranteed_merge_without_internal_review
  channel:
    type: outbound_email
    sequence_template: "DevAge/monetization/email_sequence_v1.md"
    multichannel: ["linkedin_dm", "email"]
    followup_cadence_days: [2, 5, 10]
  metrics:
    primary_oec:
      - name: revenue_per_eng_hour
        definition: "Total closed revenue / internal hours spent"
    primary:
      - name: close_rate
        target_min: 0.01
        min_samples: 30
      - name: reply_rate
        target_min: 0.05
        min_samples: 30
    guardrails:
      - name: avg_delivery_overrun_days
        max: 2
      - name: refund_rate
        max: 0.05
      - name: client_nps
        min: 8
  logging:
    sink: "DevAge/monetization/validation_reports/"
    format: "yaml"
    evaluator_script: "scripts/monetization_sprint.py"
  status: candidate
  owner: "mergeproof-core"
  created: "2025-11-20"
  notes: >
    Initial hypothesis for premium positioning. Start with warm intros
    and time-box to 10 attempts before first pruning decision.
```

### Example 2: CI Bot Subscription

```yaml
- id: mp_ci_bot_499_repo
  hypothesis: >
    A $499/repo/month MergeProof CI Bot that comments on PRs with
    performance, accessibility, and DX regressions will achieve >= 2%
    close rate for teams already running GitHub Actions or similar.
  product: mergeproof_ci
  segment:
    role: ["VP Engineering", "DevEx Lead", "Staff Engineer"]
    company_size_engineers:
      min: 10
      max: 1000
  offer:
    type: subscription
    name: "MergeProof Continuous"
    price_usd_per_repo_per_month: 499
    includes:
      - pr_comment_bot
      - regression_detection
      - weekly_report_email
      - monthly_strategy_call: false
  channel:
    type: outbound_email
    sequence_template: "DevAge/monetization/email_sequence_ci_bot_v1.md"
  metrics:
    primary_oec:
      - name: mrr
        definition: "Monthly recurring revenue for MergeProof CI Bot"
    primary:
      - name: close_rate
        target_min: 0.02
        min_samples: 30
    guardrails:
      - name: avg_setup_time_hours
        max: 2
  logging:
    sink: "DevAge/monetization/validation_reports/"
    format: "yaml"
    evaluator_script: "scripts/monetization_sprint.py"
  status: candidate
  owner: "mergeproof-core"
  created: "2025-11-20"
  notes: >
    Long-term scalable product. Experiments here should be prioritized
    over manual audits once unit economics are proven.
```

---

## Integration with Scientific Gate & Pruner

### scientific_pruner.py Behavior

**Input:**
- `EXPERIMENTS_MERGEPROOF.yaml` (or v2)
- All validation reports in `DevAge/monetization/validation_reports/`

**Logic:**
1. For each experiment:
   - Aggregate metrics across all validation reports
   - Compare against `metrics.primary` targets
   - Check `metrics.guardrails` for violations
2. Calculate NNP (Net New Positive) score
3. Update `status`:
   - `production` if: n ≥ min_samples AND all primary targets met AND guardrails pass AND NNP ≥ 0.70
   - `pruned` if: NNP < 0.40 OR guardrail violations persist
   - `candidate` otherwise

**Output:**
- Updated YAML with new statuses
- `EXPERIMENTS_MERGEPROOF_STATUS.md` report

### verify_claim.py Behavior

**Trigger:** PRs touching:
- `DevAge/monetization/**`
- `DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION.md`
- Marketing/docs containing "MergeProof"

**Logic:**
1. Parse diff for problematic claims:
   - "24 hours" (SLA too aggressive)
   - "GDPR/CCPA compliant" (legal guarantee)
   - "ready-to-merge" (PR guarantee)
2. Extract price points from diff
3. Check if:
   - Prices match `production` experiments
   - Claims are backed by `production` experiments
   - Pruned patterns are not reintroduced
4. Block or warn if:
   - Claim not backed by `production` experiment
   - Known pruned pattern reintroduced

**Output:**
- CI failure if unverified claims detected
- Detailed error messages with experiment IDs

---

## Migration from v1 to v2

### Current State (v2.1 - Already Implemented)

The current `EXPERIMENTS_MERGEPROOF.yaml` already implements most v2 patterns:
- Structured fields (product, offer, segment, channel, metrics, logging)
- Status lifecycle (idea, running, candidate, production, pruned)
- Industry-aligned pricing ($399/$899)

### Recommended Migration Path

1. **Keep existing v2.1 schema** (already aligned with ExP/Einstein patterns)
2. **Add OEC metrics** to existing experiments:
   - `revenue_per_eng_hour` for audits
   - `mrr` for subscriptions
3. **Enhance guardrails** with:
   - `avg_delivery_overrun_days`
   - `refund_rate`
   - `client_nps`
4. **Add explicit exclusions** to offer definitions:
   - `legal_compliance_certification`
   - `24h_full_scope_delivery`
   - `guaranteed_merge_without_internal_review`

---

## Keep / Integrate / Omit Summary

### KEEP
- MergeProof concept (design system hardening + performance + privacy)
- Video walkthroughs (high value, low cost)
- Scientific Method framing (experiments as first-class)
- Scientific Gate / Pruner infrastructure

### INTEGRATE
- Experiment-first monetization (EXPERIMENTS_MERGEPROOF.yaml as SSOT)
- OEC metrics (revenue_per_eng_hour, MRR)
- Guardrail metrics (delivery overrun, refund rate, NPS)
- Status-driven copy (only `production` experiments in pricing docs)
- High-EV CI Bot as core product

### OMIT
- $1.5k/$2.5k comprehensive audits with 24h rush
- "GDPR/CCPA compliant" guarantees
- "Ready-to-merge PRs" without qualifiers
- Non-experiment-backed claims in public docs

---

## Next Steps

1. **Enhance existing experiments** with OEC and guardrail metrics
2. **Create validation report examples** for each experiment
3. **Run lifecycle manager** periodically to update statuses
4. **Execute experiments** and collect n≥30 data points
5. **Promote to production** when targets are met

---

**Status:** Schema Defined  
**Implementation:** Already in place (v2.1)  
**Next:** Enhance with OEC metrics and guardrails

