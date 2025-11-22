# MergeProof SaaS – GitHub Actions Integration (Internal Beta)

> Status: **internal / pilot only** – not GA self-serve SaaS.

## Overview

This integration snippet allows pilot customers to use the hosted MergeProof CI analysis API from their GitHub Actions workflows.

## Prerequisites

1. API credentials from MergeProof team (API key + base URL)
2. Tests that generate JUnit XML output (e.g., pytest with `--junitxml`)
3. Script to collect CI metrics (see `scripts/collect_ci_metrics_for_mergeproof.py`)

## Workflow Snippet

```yaml
jobs:
  mergeproof-ci-gate:
    name: MergeProof CI Gate
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Run tests with JUnit output
        run: |
          pip install -e .
          pytest --junitxml=pytest-report.xml

      - name: Collect CI metrics for MergeProof
        run: |
          python scripts/collect_ci_metrics_for_mergeproof.py \
            --junit pytest-report.xml \
            --out ci_metrics.json

      - name: Call MergeProof SaaS
        env:
          MERGEPROOF_SAAS_URL: ${{ secrets.MERGEPROOF_SAAS_URL }}
          MERGEPROOF_SAAS_API_KEY: ${{ secrets.MERGEPROOF_SAAS_API_KEY }}
        run: |
          curl -sS -X POST "${MERGEPROOF_SAAS_URL}/v1/mergeproof/evaluate-ci" \
            -H "Content-Type: application/json" \
            -H "X-API-Key: ${MERGEPROOF_SAAS_API_KEY}" \
            -d @ci_metrics.json \
            > mergeproof_decision.json

      - name: Enforce MergeProof decision
        run: |
          python scripts/enforce_mergeproof_decision.py mergeproof_decision.json
```

## Expected Behavior

- If MergeProof returns `allow: true`, the job continues.
- If MergeProof returns `allow: false`, the job fails with a clear reason.

## API Response Format

The MergeProof API returns a JSON object with:

```json
{
  "allow": true,
  "reason": "Allow: tests passing and risk within bounds.",
  "risk_score": 0.15,
  "summary_metrics": {
    "total_tests": 120.0,
    "failed_tests": 0.0,
    "failure_rate": 0.0,
    "flake_rate": 0.02,
    "avg_duration_seconds": 1.5
  },
  "recommendations": []
}
```

## Notes

> NOTE: `collect_ci_metrics_for_mergeproof.py` can initially be a very simple parser that:
>
> - reads JUnit XML,
> - counts total vs failing tests,
> - sets `avg_duration_seconds`,
> - writes a `CiRunInputPayload` JSON compatible with the SaaS endpoint.

## Support

For questions or issues, contact the MergeProof team. This is an internal beta service.

