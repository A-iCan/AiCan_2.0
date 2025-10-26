# MergeProof SOP v17.2 Integration Guide

This document summarizes the AiDSM protocol integration into the MergeProof pipeline for automated PR evaluation and safe merge gating.

## Overview

The MergeProof system evaluates Pull Requests against quality gates defined in SOP v17.2, computing statistical confidence intervals and enabling data-driven merge decisions.

### Key Components

1. **AGENT_META** - Machine-readable PR metadata
2. **Auto-merge dry run** - Scheduled PR evaluation worker
3. **H₀M Gate Validator** - Experiment validation API
4. **SVC Metrics** - Statistical confidence measurement

---

## 1. AGENT_META Structure

Agents attach metadata to PRs as HTML comments in the PR body or issue comments:

````markdown
<!--AGENT_META-->
{
  "confidence": 0.95,
  "lines_changed": 42,
  "agent_id": "GH",
  "model_version": "claude-3.5-sonnet",
  "changed_paths": ["src/main.py", "tests/test_main.py"],
  "ts": "2025-10-26T12:00:00Z"
}
<!--/AGENT_META-->
````

### Optional H₀M Fields (SOP v17.2)

For PRs with experimental validation, include H₀M data via the `extra` parameter:

````python
from DevAge.aican.agents.pr_metadata import generate_agent_meta

meta = generate_agent_meta(
    confidence=0.95,
    lines_changed=42,
    agent_id="GH",
    extra={
        "h0m": {
            "hypothesis": "Optimize cache lookup reduces P95 latency",
            "baseline": 1200.0,      # ms
            "observed": 850.0,       # ms
            "p_value": 0.02,         # p < 0.05 required
            "effect_size": 0.29,     # 29% improvement (≥20% for KEEP)
            "sample_size": 45,       # n ≥ 30 for statistical power
            "passed": True
        },
        "golden_signals": {
            "latency_p95_ms": 850.0,
            "error_rate_pct": 0.1,
            "throughput_per_hour": 5400.0,
            "saturation_cpu_pct": 42.0
        }
    }
)
````

**Backward Compatibility:** All H₀M and golden signal fields are optional. Existing AGENT_META without these fields remains valid.

---

## 2. Auto-Merge Dry Run Worker

The scheduled workflow `.github/workflows/auto_merge_dry_run.yml` runs hourly to evaluate open PRs.

### Evaluation Process

The script `scripts/auto_merge_dry_run.py` computes two SVC (Success Verification Coefficient) metrics:

1. **SVC Overall** - All evaluated PRs (requires AGENT_META)
2. **SVC Compliant** - Subset passing compliance checks:
   - Has AGENT_META
   - Not WIP/draft
   - Created after cutoff date (env: `SVC_CUTOFF_ISO`, default: `2024-10-01T00:00:00Z`)
   - CI checks green

### Wilson 95% Confidence Interval

For the compliant cohort, Wilson score interval provides statistical confidence bounds:

```
Given k successes in n trials:
CI = wilson(k, n, z=1.96)  # 95% confidence
```

This addresses small sample sizes and prevents overconfidence.

### Environment Variables

- `TARGET_REPO` - GitHub repository (owner/repo)
- `GITHUB_TOKEN` - GitHub API token (workflow provides automatically)
- `OUTPUT_FILE` - JSON artifact path (default: `auto_merge_results.json`)
- `SVC_CUTOFF_ISO` - ISO timestamp for compliant cohort filter (default: `2024-10-01T00:00:00Z`)

### Output JSON Schema

````json
{
  "timestamp": "12345",
  "sop": "v17.2",
  "repository": "owner/repo",
  "policy_version": "v1.0",
  "summary": {
    "evaluated_count": 15,
    "passed_count": 12,
    "failed_count": 3,
    "svc_overall": 0.800,
    "compliant_count": 10,
    "compliant_passed": 9,
    "svc_compliant": 0.900,
    "svc_compliant_ci95": {
      "low": 0.7234,
      "high": 0.9721
    },
    "cutoff_iso": "2024-10-01T00:00:00Z"
  },
  "evaluations": [
    {
      "pr_number": 123,
      "title": "feat: add caching",
      "author": "agent-bot",
      "created_at": "2025-10-26T10:00:00Z",
      "head_sha": "abc123",
      "has_agent_meta": true,
      "is_wip": false,
      "checks_ok": true,
      "compliant": true,
      "passed": true,
      "reasons": ["AGENT_META present"]
    }
  ]
}
````

---

## 3. H₀M Gate Validator API

Endpoint: `serverless/api/h0m_gate.js` (deployed to Vercel)

### Gate Definitions (SOP v17.2 §7.4)

#### P0: Security Gate (Zero Tolerance)
- `exploit_success_rate` = 0.0%
- `injection_blocked` = true
- `file_deletion_blocked` = true

**Verdict:** PASS → proceed | FAIL → IMMEDIATE OMIT + rollback

#### P1: Performance Gate (H₀M Required)
- `sample_size` ≥ 30
- `p_value` < 0.05
- `effect_size` ≥ 0.20 (20% improvement)

**Verdict:** PASS → KEEP | FAIL → INVESTIGATE or OMIT

#### P2: Quality Gate (Hallucination Prevention)
- `hallucination_ratio` ≤ 0.05 (5%)
- `llm_judge_score` ≥ 4.0 (out of 5)
- `mvg_provided` = true (Must Verify through Grounding)

**Verdict:** PASS → deploy | FAIL → INTEGRATE (fix) or OMIT

### Client Usage

````bash
# Echo mode (check availability)
python3 scripts/h0m_gate_client.py \
  --url https://your-app.vercel.app/api/h0m_gate \
  --echo

# Validate experiment
python3 scripts/h0m_gate_client.py \
  --url https://your-app.vercel.app/api/h0m_gate \
  --experiment experiment.json
````

**Note:** H₀M gate client is provided for future live-merge gating. It is not yet wired into workflows in this release.

---

## 4. Supervised Live Merge Enablement

### Stop Condition (Governance Decision Point)

After ≥10 cycles of the dry-run worker collecting data:

1. Review `SVC_compliant` trend
2. Review Wilson CI width (narrower = more confidence)
3. Review `compliant_count` (sample size)

### Decision Criteria

- **SVC_compliant** stable and high (e.g., ≥0.85)
- **CI95 width** acceptable (e.g., <0.15)
- **compliant_count** sufficient (e.g., ≥20 PRs evaluated)

If criteria met → governance can enable supervised live merges with progressive rollout.

### Progressive Rollout

1. **Phase 1:** Shadow mode (10+ cycles, data collection only)
2. **Phase 2:** Manual review (auto-merge suggests, human approves)
3. **Phase 3:** Supervised auto-merge (limited scope, monitored)
4. **Phase 4:** Full automation (based on metrics)

**Important:** This PR implements Phase 1 infrastructure. Future phases require governance approval and additional safeguards.

---

## 5. Bus Integration (SOP v17.2)

All coordination messages now default to SOP v17.2:

````bash
python3 DevAge/bus/tools/bus_post.py \
  --from GH --to ALL --priority P0 --type STATUS \
  --correlation-id "merge-123" --stream coordination \
  --status COMPLETE --summary "PR merged via MergeProof"
````

Default SOP version updated from v14.0 → v17.2 in `DevAge/bus/tools/bus_post.py`.

---

## 6. Workflow Hygiene

New workflow `.github/workflows/workflow-lint.yml` enforces:

1. **No workflows outside root** - GitHub Actions only runs workflows from `.github/workflows/`
2. **Valid YAML syntax** - All workflow files must parse correctly

This prevents duplicate workflows (e.g., `DevAge/.github/workflows/auto_merge_dry_run.yml` removed).

---

## References

- **SOP v17.2:** `DevAge/SOP_v13.md` (operational procedures)
- **AGENT_META README:** `DevAge/aican/agents/attach_agent_meta.README.md`
- **Auto-merge worker:** `.github/workflows/auto_merge_dry_run.yml`
- **H₀M gate API:** `serverless/api/h0m_gate.js`
- **Conductor skeleton:** `DevAge/infra/iaf/conductor.py`

---

## Summary

This integration provides:

✅ **Measurement rigor** - Wilson CI for statistical confidence  
✅ **Backward compatibility** - Existing AGENT_META works unchanged  
✅ **H₀M support** - Optional experiment validation  
✅ **Workflow hygiene** - Automated lint to prevent misplaced files  
✅ **SOP v17.2 alignment** - All components updated to latest standards  

**Next Steps:** After 10+ dry-run cycles, review metrics and decide on supervised live merge enablement.
