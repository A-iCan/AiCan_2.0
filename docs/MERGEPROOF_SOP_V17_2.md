# MergeProof Protocol Integration (SOP v17.2)

> **📋 Referenced by SOP v22 (Canonical)**  
> This protocol remains **active and authoritative** for statistical validation and H0M gates.  
> See [SOP v22 Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md) for integration with AGENT_META and KIO/NNP scoring.

## Overview

MergeProof applies AiDSM (AI-Driven System Management) protocols to validate auto-merge reliability with statistical rigor.

## AiDSM Protocols Applied

- **H0M** (Holistic Overview Model): Experiment tracking and gate validation
- **KASD** (Knowledge Acquisition and Structured Dissection): Root cause analysis
- **RCA** (Root Cause Analysis): Systematic issue diagnosis
- **SVC** (Service-Value-Capability): Statistical success measurement
- **KIO/NNP** (Keep-Integrate-Omit / Weighted Decision): Strategic technology assessment

## AGENT_META Structure

PRs include `<!--AGENT_META-->` blocks with:

### Required Fields
```json
{
  "confidence": 0.95,
  "lines_changed": 42,
  "agent_id": "MergeProof",
  "model_version": "mergeproof-2025-10-26",
  "changed_paths": ["docs/privacy.md"],
  "ts": "2025-10-26T14:00:00Z"
}
```

### Optional H0M Fields
```json
{
  "h0m": {
    "experiment_id": "mp-privacy-20251026-001",
    "hypothesis": "Privacy template reduces CWS rejections",
    "gates": {
      "p0_security": true,
      "p1_performance": true,
      "p2_quality": true
    },
    "decision": "INTEGRATE"
  },
  "golden_signals": {
    "latency_p95_ms": null,
    "error_rate_pct": null,
    "throughput_per_hour": null,
    "saturation_cpu_pct": null
  }
}
```

## SVC Calculation (Statistical Rigor)

### Overall SVC
- Formula: `passed_count / evaluated_count`
- Includes: All open PRs
- Purpose: System-wide health metric

### Compliant Cohort SVC (Primary Metric)
- Formula: `compliant_passed / compliant_count`
- Includes ONLY:
  - Has `AGENT_META` block
  - Not WIP/draft
  - Created after cutoff date (default: 2024-10-01)
  - CI checks passing (if available)
- **Wilson 95% Confidence Interval** computed
- Purpose: True policy performance on modern PRs

### Example Output
```json
{
  "summary": {
    "evaluated_count": 17,
    "passed_count": 16,
    "svc_overall": 0.941,
    "compliant_count": 15,
    "compliant_passed": 15,
    "svc_compliant": 1.0,
    "svc_compliant_ci95": {
      "low": 0.7826,
      "high": 1.0
    }
  }
}
```

## Auto-Merge Dry-Run Workflow

**Workflow:** `.github/workflows/auto_merge_dry_run.yml`

**Script:** `scripts/auto_merge_dry_run.py`

**Output:** `auto-merge-results` artifact (JSON)

**Metrics:**
- Overall SVC
- Compliant cohort SVC with Wilson CI
- Per-PR evaluation details

## H0M Gate Validation (Optional)

For live merges, optionally call H0M gate:

```bash
export H0M_GATE_URL="https://devage-api.vercel.app/api/h0m_gate"
export H0M_EXPERIMENT_ID="mp-privacy-20251026-001"
python3 scripts/h0m_gate_client.py
```

**Response:**
```json
{
  "gate_open": true,
  "reason": "Experiment validated",
  "confidence": 0.97
}
```

If `gate_open=false`, skip auto-merge and annotate PR.

## Governance Thresholds (SOP v17.2)

### For Supervised Live Enablement
- **SVC_compliant ≥ 0.90** (90%)
- **n ≥ 30** PRs in compliant cohort
- **Cycles ≥ 10** independent validation runs
- **Wilson CI lower bound ≥ 0.85**

### Safety Gates
- P0 Security: No forbidden paths, no secrets exposure
- P1 Performance: Lines changed ≤ 500 (configurable)
- P2 Quality: Confidence ≥ 0.85, AGENT_META required

## Dataset Hygiene

**Compliant cohort excludes:**
- Legacy PRs (created before cutoff date)
- WIP/draft PRs
- PRs without AGENT_META
- PRs with failing CI checks

**Rationale:** Measuring policy performance on modern, conformant data only

## Definition of Done

**MergeProof validation complete when:**
1. ✅ SVC_compliant ≥ 90% with Wilson CI
2. ✅ n ≥ 30 across ≥ 10 cycles
3. ✅ Governance sign-off for supervised live enablement

**Live auto-merge activation:**
- Keep DRY_RUN=0 toggle
- Monitor for regressions
- Rollback protocol if SVC drops below 85%

---

**MergeProof + AiDSM:** Statistical rigor meets autonomous code delivery.

