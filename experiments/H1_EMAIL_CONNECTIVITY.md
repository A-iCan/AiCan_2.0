# H1: Email Connectivity Validation Experiment

## Hypothesis

**H1:** The deployed Gmail agent can successfully authenticate with Gmail API and establish a functional connection when provided with valid OAuth credentials.

**Null Hypothesis (H0):** The agent cannot reliably connect to Gmail API, with authentication failures >10% or API latency >1000ms.

## Experiment Design

### Primary Metrics (P)

- **P1_auth_success_rate**: Percentage of successful Gmail API authentications
  - Target: ≥95%
  - Failure threshold: <90% (auto-rollback)

- **P2_api_latency_ms**: Median latency for Gmail API calls (P95)
  - Target: <500ms
  - Failure threshold: >1000ms (auto-rollback)

- **P3_connection_health**: Binary health check (can list messages)
  - Target: 100% for authenticated tenants
  - Failure threshold: <100% (auto-rollback)

### Guardrails (G)

- **G1_zero_regression**: Existing health endpoint must remain functional
  - Measurement: Health endpoint response time unchanged
  - Failure: Any degradation in health endpoint performance

- **G2_error_rate**: Authentication errors must not exceed threshold
  - Target: <5%
  - Failure threshold: >10% (auto-rollback)

- **G3_security**: No credentials exposed in logs or responses
  - Measurement: Manual audit of logs/responses
  - Failure: Any credential leakage

## Success Criteria

The experiment is considered **successful (KEEP)** if:
- P1_auth_success_rate ≥ 95% over n≥30 attempts
- P2_api_latency_ms < 500ms (P95)
- P3_connection_health = 100% for authenticated tenants
- G1_zero_regression: Health endpoint response time unchanged
- G2_error_rate < 5%
- G3_security: No credential exposure

## Failure Criteria (Auto-Rollback)

The experiment must be **rolled back (OMIT)** if:
- P1_auth_success_rate < 90%
- P2_api_latency_ms > 1000ms (P95)
- P3_connection_health < 100%
- G1_zero_regression: Health endpoint degraded
- G2_error_rate > 10%
- G3_security: Credential exposure detected

## Implementation

### Endpoints

1. **GET /api/v2/connectivity/{tenant_id}**
   - Tests Gmail API authentication and connectivity
   - Requires: JWT authentication
   - Returns: Connectivity metrics and status
   - Zero-Regression: Does not affect `/api/v2/health`

### Experiment Runner

**File:** `experiments/exp_email_connectivity_h1.py`

**Usage:**
```bash
python experiments/exp_email_connectivity_h1.py <tenant_id> [credentials_path] [token_path]
```

**Output:**
- Metrics: auth_success_rate, api_latency_ms, connection_health
- Evaluation: status (success/failure/pending), violations, recommendation (KEEP/OMIT/INTEGRATE)

## Current Status

**Status:** `PENDING` (requires OAuth credentials)

**Next Steps:**
1. Configure Gmail OAuth credentials for a test tenant
2. Run connectivity test (n≥30 samples)
3. Evaluate metrics against success criteria
4. Document results and recommendation

## Notes

- The agent requires Gmail OAuth credentials (`credentials.json`) and token (`token.json`)
- Credentials should be stored securely (Cloud Secret Manager in production)
- The connectivity test endpoint is isolated and does not affect existing functionality
- Zero-regression is enforced: health endpoint remains unchanged

