# [A]iCan Dev Scientific Method - GCP Deployment Framework

**Created:** 2025-11-17
**Author:** Claude Code (CC1)
**Framework:** H0M + KIO + Statistical Validation
**Compliance:** SOP v25.1, F²S² principles, NIST/CISA standards

---

## Executive Summary

This framework implements the **[A]iCan Dev Scientific Method** for GCP deployments, enabling:
- **AI-speed iteration**: Deploy rapidly with confidence
- **Zero regression**: Statistical validation ensures no performance degradation
- **Automated decision-making**: Keep/Integrate/Omit based on evidence (NNP score)
- **Auto-rollback**: Automatically revert deployments that regress performance

### Key Metrics

| Metric | Target | Framework |
|--------|--------|-----------|
| **NNP Score** | ≥ 0.70 to KEEP | Keep/Integrate/Omit (KIO) |
| **P95 Latency** | ≤ 5000ms | F²S² (Fast principle) |
| **Statistical Significance** | p < 0.05 | Welch's t-test |
| **Service Availability** | ≥ 95% | H0M success criteria |
| **Sample Size** | n = 30 | Statistical validity |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Scientific Deployment Loop                    │
│                  (H0M + KIO + Statistical Validation)            │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 0: HYPOTHESIS DEFINITION (H0M Framework)                   │
│ ─────────────────────────────────────────────────────────────── │
│ Hypothesis: "Deployment will maintain/improve performance"       │
│ Success Criteria: P95 < 5s, Error < 1%, NNP ≥ 0.70              │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 1: BASELINE CAPTURE (Pre-Deploy Metrics)                   │
│ ─────────────────────────────────────────────────────────────── │
│ • Fetch current production URL                                   │
│ • Execute n=30 requests to /health                               │
│ • Capture: P50, P95, P99 latency, error rate                     │
│ • Calculate: mean, stddev (for t-test)                           │
│ • Store: .gcp-deployment-metrics-baseline.json                   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 2: PRE-DEPLOY GUARDRAILS (Tests & Quality Gates)          │
│ ─────────────────────────────────────────────────────────────── │
│ • Run pytest (unit tests)                                        │
│ • Run ruff (linting)                                             │
│ • Run bandit (security scan)                                     │
│ • HARD FAIL on any test failure (no bypass)                      │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 3: BUILD & DEPLOY (Cloud Build + Cloud Run)               │
│ ─────────────────────────────────────────────────────────────── │
│ • gcloud builds submit --config cloudbuild.yaml                  │
│ • Wait for build completion (timeout: 40m)                       │
│ • Verify build status = SUCCESS                                  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 4: POST-DEPLOY METRICS CAPTURE (n=30 samples)             │
│ ─────────────────────────────────────────────────────────────── │
│ • Fetch new service URL                                          │
│ • Wait 30s for service stabilization                             │
│ • Execute n=30 requests to /health                               │
│ • Capture: P50, P95, P99 latency, error rate                     │
│ • Calculate: mean, stddev (for t-test)                           │
│ • Store: .gcp-deployment-metrics-new.json                        │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 5: STATISTICAL VALIDATION (Welch's t-test)                │
│ ─────────────────────────────────────────────────────────────── │
│ • Compare baseline vs new latency distribution                   │
│ • Calculate t-statistic (two-sample, unequal variance)           │
│ • Calculate p-value (two-tailed)                                 │
│ • Determine significance: p < 0.05                               │
│ • Calculate latency change % and absolute difference             │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 6: NNP CALCULATION (Keep/Integrate/Omit)                  │
│ ─────────────────────────────────────────────────────────────── │
│ Evidence Scoring:                                                │
│ 1. P95 latency: improved (+1), stable (0), regressed >10% (-1)  │
│ 2. Error rate: improved (+1), stable (0), regressed >50% (-1)   │
│ 3. Statistical significance: if improvement & p<0.05 (+1)        │
│ 4. Service availability: both ≥95% (+1), dropped >10% (-1)      │
│                                                                  │
│ NNP = (Positive Evidence - Negative Evidence) / Total Evidence  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 7: DECISION (Automated Keep/Integrate/Omit)               │
│ ─────────────────────────────────────────────────────────────── │
│ • NNP ≥ 0.70 → KEEP (✅ deploy accepted, new baseline)          │
│ • NNP 0.40-0.69 → INTEGRATE (⚠️ manual review required)          │
│ • NNP < 0.40 → OMIT (❌ auto-rollback to previous revision)      │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 8: AUTO-ROLLBACK (if NNP < 0.40)                          │
│ ─────────────────────────────────────────────────────────────── │
│ • Fetch previous Cloud Run revision                             │
│ • Update traffic: previous revision = 100%                       │
│ • Verify rollback success                                        │
│ • Exit with failure code                                         │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│ PHASE 9: DEPLOYMENT COMPLETE                                     │
│ ─────────────────────────────────────────────────────────────── │
│ • Append deployment record to .gcp-deployment-history.jsonl      │
│ • Display summary: build ID, NNP score, decision, URLs           │
│ • Exit 0 (KEEP/INTEGRATE) or Exit 1 (OMIT)                       │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

```bash
# Required tools
- gcloud CLI (authenticated)
- jq (JSON processor)
- python3 with scipy (for t-test)
- pytest, ruff (for tests/linting)

# Install dependencies
pip3 install scipy numpy pytest ruff

# Authenticate to GCP
gcloud auth login
gcloud config set project gen-lang-client-0749691400
```

### Basic Usage

```bash
# From repository root
./scripts/deploy_scientific_gcp.sh

# The script will:
# 1. Prompt you to review the hypothesis
# 2. Capture baseline metrics from production
# 3. Run pre-deployment tests
# 4. Deploy via Cloud Build
# 5. Capture post-deployment metrics
# 6. Perform statistical validation
# 7. Calculate NNP score
# 8. Make decision (KEEP/INTEGRATE/OMIT)
# 9. Auto-rollback if NNP < 0.40
```

### Custom Configuration

```bash
# Override defaults via environment variables
export GCP_PROJECT="your-project-id"
export GCP_REGION="us-central1"
export SERVICE_NAME="your-service"
export SAMPLE_SIZE=50  # default: 30
export NNP_KEEP_THRESHOLD=0.80  # default: 0.70
export NNP_OMIT_THRESHOLD=0.50  # default: 0.40

./scripts/deploy_scientific_gcp.sh
```

---

## Decision Framework (KIO)

### Keep (NNP ≥ 0.70)

**Interpretation:** Strong positive evidence that deployment improves or maintains system quality.

**Action:**
- ✅ Deployment accepted
- New metrics become the baseline
- Record saved to deployment history
- Exit code: 0 (success)

**Example NNP = 0.75:**
```
Evidence:
  ✅ P95 latency improved (2000ms → 1800ms)
  ✅ Error rate stable (0.001 → 0.001)
  ✅ Latency improvement statistically significant (p=0.03)
  ✅ Service availability ≥95%

NNP = (4 - 0) / 4 = 1.00 → KEEP
```

### Integrate (NNP 0.40-0.69)

**Interpretation:** Mixed evidence - some improvements, some regressions or neutral changes.

**Action:**
- ⚠️ Deployment remains active (not rolled back)
- Manual review recommended
- May need optimization
- Exit code: 0 (success with warning)

**Example NNP = 0.50:**
```
Evidence:
  ✅ P95 latency improved (2500ms → 2300ms)
  ⚪ Error rate stable (0.002 → 0.002)
  ⚪ Improvement not statistically significant (p=0.12)
  ✅ Service availability ≥95%

NNP = (2 - 0) / 4 = 0.50 → INTEGRATE
```

### Omit (NNP < 0.40)

**Interpretation:** Strong negative evidence - deployment has regressed performance.

**Action:**
- ❌ Deployment rejected
- Automatic rollback to previous revision
- Traffic shifted back to previous version
- Exit code: 1 (failure)

**Example NNP = 0.25:**
```
Evidence:
  ❌ P95 latency regressed >10% (2000ms → 2500ms)
  ❌ Error rate regressed >50% (0.001 → 0.002)
  ❌ Regression statistically significant (p=0.01)
  ✅ Service availability ≥95%

NNP = (1 - 3) / 4 = -0.50 → OMIT (auto-rollback)
```

---

## Statistical Validation

### Welch's t-test (Two-Sample, Unequal Variance)

**Why Welch's t-test?**
- Assumes **unequal variance** between baseline and new deployment
- More robust than standard t-test for real-world scenarios
- Industry standard for A/B testing (Google, Meta, Netflix)

**Formula:**

```
t = (mean_new - mean_baseline) / sqrt(s1²/n1 + s2²/n2)

Where:
  mean_new = mean latency of new deployment
  mean_baseline = mean latency of baseline
  s1 = standard deviation of baseline
  s2 = standard deviation of new deployment
  n1 = sample size of baseline (default: 30)
  n2 = sample size of new deployment (default: 30)
```

**Degrees of freedom (Welch-Satterthwaite equation):**

```
df = (s1²/n1 + s2²/n2)² / [(s1²/n1)²/(n1-1) + (s2²/n2)²/(n2-1)]
```

**p-value:**
- Two-tailed test
- Reject null hypothesis if p < 0.05 (95% confidence)
- Null hypothesis: "No significant difference between deployments"

### Sample Size (n=30)

**Why n=30?**
- Central Limit Theorem: n≥30 ensures normal distribution approximation
- Sufficient statistical power to detect 10% performance changes
- Industry standard for web performance A/B testing

**Power Analysis:**
```
Effect size: 10% latency change
Alpha: 0.05 (95% confidence)
Power: 0.80 (80% chance to detect real effect)
Required n: ~30 per group
```

---

## Metrics Captured

### Latency Distribution

| Metric | Description | Target |
|--------|-------------|--------|
| **P50 (Median)** | 50th percentile - typical user experience | Informational |
| **P95** | 95th percentile - captures most users | ≤ 5000ms (F²S²) |
| **P99** | 99th percentile - worst-case (excluding outliers) | ≤ 10000ms |
| **Mean** | Average latency (for t-test) | Used in stats |
| **Stddev** | Standard deviation (for t-test) | Used in stats |

### Error Rate

```
Error Rate = errors / (successes + errors)

Where:
  errors = HTTP status ≠ 200
  successes = HTTP status = 200
```

**Thresholds:**
- **Target:** < 1% (0.01)
- **Regression:** > 50% increase from baseline

### Service Availability

```
Availability = successes / total_requests

Where:
  total_requests = sample_size (default: 30)
```

**Thresholds:**
- **Target:** ≥ 95% (0.95)
- **Regression:** > 10% drop from baseline

---

## Deployment History

All deployments are recorded in `.gcp-deployment-history.jsonl` (JSON Lines format).

### Example Record

```json
{
  "timestamp": "2025-11-17T12:00:00Z",
  "build_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "service": "aican-api",
  "decision": "KEEP",
  "nnp_score": 0.75,
  "baseline_metrics": {
    "timestamp": "2025-11-17T11:45:00Z",
    "service_url": "https://aican-api-12345-uc.a.run.app",
    "sample_size": 30,
    "successes": 30,
    "errors": 0,
    "error_rate": 0.0,
    "latency_ms": {
      "p50": 1500,
      "p95": 2000,
      "p99": 2200,
      "mean": 1550,
      "stddev": 200.5
    }
  },
  "new_metrics": {
    "timestamp": "2025-11-17T12:00:00Z",
    "service_url": "https://aican-api-12345-uc.a.run.app",
    "sample_size": 30,
    "successes": 30,
    "errors": 0,
    "error_rate": 0.0,
    "latency_ms": {
      "p50": 1400,
      "p95": 1800,
      "p99": 2000,
      "mean": 1450,
      "stddev": 180.3
    }
  }
}
```

### Querying History

```bash
# View all deployments
cat .gcp-deployment-history.jsonl | jq .

# View only KEEP decisions
cat .gcp-deployment-history.jsonl | jq 'select(.decision == "KEEP")'

# View NNP scores over time
cat .gcp-deployment-history.jsonl | jq -r '[.timestamp, .nnp_score, .decision] | @tsv'

# Calculate average NNP score
cat .gcp-deployment-history.jsonl | jq -s 'map(.nnp_score) | add / length'

# View last 5 deployments
tail -n 5 .gcp-deployment-history.jsonl | jq .
```

---

## Integration with CI/CD

### GitHub Actions Integration

Add to `.github/workflows/gcp-cd-deploy.yml`:

```yaml
- name: Scientific Deployment with H0M + KIO
  run: |
    chmod +x scripts/deploy_scientific_gcp.sh
    ./scripts/deploy_scientific_gcp.sh
  env:
    GCP_PROJECT: ${{ env.PROJECT_ID }}
    GCP_REGION: ${{ env.REGION }}
    SERVICE_NAME: ${{ env.SERVICE_NAME }}
```

### Manual Deployment (Local)

```bash
# From repository root
./scripts/deploy_scientific_gcp.sh

# With custom configuration
GCP_PROJECT="my-project" \
GCP_REGION="us-west1" \
SERVICE_NAME="my-service" \
SAMPLE_SIZE=50 \
./scripts/deploy_scientific_gcp.sh
```

---

## Troubleshooting

### Issue: "No baseline available - skipping statistical validation"

**Cause:** First deployment to a service (no previous production version).

**Solution:** Script automatically assigns NNP = 0.80 (KEEP) for first deployment. Subsequent deployments will have baseline for comparison.

---

### Issue: "scipy not found"

**Cause:** Python scipy library not installed.

**Solution:**
```bash
pip3 install scipy numpy
```

---

### Issue: "jq not found"

**Cause:** jq JSON processor not installed.

**Solution:**
```bash
# macOS
brew install jq

# Linux
apt-get install jq

# Windows (via Chocolatey)
choco install jq
```

---

### Issue: "Tests failed - aborting deployment"

**Cause:** Pre-deployment tests (pytest, ruff, etc.) failed.

**Solution:**
1. Review test output: `/tmp/pytest-output.txt`
2. Fix failing tests
3. Re-run deployment

**Important:** Tests are **HARD FAILURES** (no bypass). This is intentional to prevent broken code from reaching production.

---

### Issue: "Cloud Build failed or timed out"

**Cause:** Cloud Build step failed (lint, test, build, deploy).

**Solution:**
1. View build logs: `https://console.cloud.google.com/cloud-build/builds/$BUILD_ID`
2. Fix the issue in `cloudbuild.yaml` or source code
3. Re-run deployment

---

### Issue: "Failed to capture post-deploy metrics"

**Cause:** New service not responding to `/health` endpoint after deployment.

**Possible reasons:**
- Service failed to start
- `/health` endpoint missing or broken
- Firewall blocking requests

**Solution:**
1. Check Cloud Run logs:
   ```bash
   gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=$SERVICE_NAME" --limit=50
   ```
2. Verify service is running:
   ```bash
   gcloud run services describe $SERVICE_NAME --region=$GCP_REGION
   ```
3. Test health endpoint manually:
   ```bash
   curl https://your-service-url.run.app/health
   ```

---

### Issue: "OMIT decision - auto-rollback initiated"

**Cause:** Deployment regressed performance (NNP < 0.40).

**What happens:**
- Traffic automatically shifts back to previous revision
- Deployment is rejected
- Exit code: 1 (failure)

**Solution:**
1. Review deployment metrics in `.gcp-deployment-metrics-new.json`
2. Identify root cause of regression (latency increase, error rate spike)
3. Fix the issue in code
4. Re-run deployment

**Example:**
```bash
# View what caused the regression
jq -r '["Baseline P95:", .latency_ms.p95, "New P95:", .latency_ms.p95] | @tsv' \
  .gcp-deployment-metrics-baseline.json .gcp-deployment-metrics-new.json
```

---

## Advanced Usage

### Custom NNP Thresholds

Adjust decision thresholds based on your risk tolerance:

```bash
# Conservative (require strong evidence)
export NNP_KEEP_THRESHOLD=0.80  # Only KEEP if NNP ≥ 0.80
export NNP_OMIT_THRESHOLD=0.50  # Only OMIT if NNP < 0.50

# Aggressive (accept mixed evidence)
export NNP_KEEP_THRESHOLD=0.60  # KEEP if NNP ≥ 0.60
export NNP_OMIT_THRESHOLD=0.30  # Only OMIT if NNP < 0.30

./scripts/deploy_scientific_gcp.sh
```

### Larger Sample Size

Increase sample size for higher statistical power:

```bash
# Capture 50 samples instead of 30
export SAMPLE_SIZE=50

# Capture 100 samples (slower but more accurate)
export SAMPLE_SIZE=100

./scripts/deploy_scientific_gcp.sh
```

**Trade-off:**
- Higher n → More accurate statistics, longer metrics capture time
- Lower n → Faster deployment, less statistical confidence

**Recommendation:** Use n=30 for most cases, n=50 for critical deployments.

---

### Custom Health Endpoints

Modify the script to test multiple endpoints:

```bash
# Edit scripts/deploy_scientific_gcp.sh
# Change:
#   curl "$service_url/health"
# To:
#   curl "$service_url/api/v1/healthz"
#   curl "$service_url/readiness"
```

---

## Comparison to Traditional Deployment

| Aspect | Traditional CD | [A]iCan Scientific Method |
|--------|----------------|---------------------------|
| **Pre-deploy validation** | Manual review, basic tests | Automated tests + hypothesis definition |
| **Deployment decision** | "Did it deploy?" (binary) | NNP score (continuous, evidence-based) |
| **Performance validation** | Manual smoke test | n=30 statistical sample, t-test |
| **Regression detection** | Manual, often missed | Automatic, statistical (p < 0.05) |
| **Rollback** | Manual, slow | Automatic if NNP < 0.40 |
| **Metrics** | Health check only | P50/P95/P99 latency, error rate, availability |
| **Historical tracking** | None or external | Built-in (`.gcp-deployment-history.jsonl`) |
| **Decision framework** | Subjective | Objective (KIO: Keep/Integrate/Omit) |
| **Statistical rigor** | None | Welch's t-test, 95% confidence |
| **Speed** | Fast (but risky) | Fast + Safe (F²S² principles) |

---

## References

### Academic & Industry Standards

1. **Welch's t-test**
   - Welch, B. L. (1947). "The generalization of 'Student's' problem when several different population variances are involved"
   - Used by Google, Meta, Netflix for A/B testing

2. **Sample Size Selection**
   - Central Limit Theorem (n ≥ 30)
   - Cohen, J. (1988). "Statistical Power Analysis for the Behavioral Sciences"

3. **Web Performance Metrics**
   - Google Web Vitals: P75 latency targets
   - F²S² principles: P95 ≤ 5s

4. **Deployment Best Practices**
   - Google SRE Book: "Release Engineering"
   - AWS Well-Architected Framework: "Operational Excellence"
   - Microsoft Azure: "Deployment Strategies"

### Framework Components

- **H0M Framework:** Hypothesis-Outcome-Measurement (Scientific Method)
- **KIO Framework:** Keep/Integrate/Omit (NNP-based decision making)
- **F²S² Principles:** Fast, Safe, Simple, Scalable
- **SOP v25.1:** Standard Operating Procedures for multi-agent systems

---

## Future Enhancements

### Planned Features

1. **Multi-endpoint testing**
   - Test `/health`, `/api/v1/status`, `/readiness` simultaneously
   - Calculate composite NNP score across all endpoints

2. **Canary deployment integration**
   - Split traffic 90/10 (old/new)
   - Gradually increase to 100% if metrics improve

3. **Cost tracking**
   - Capture GCP billing API data
   - Include cost per request in NNP calculation

4. **Latency breakdown**
   - Measure: DNS lookup, connection, TLS handshake, TTFB, transfer
   - Identify specific performance bottlenecks

5. **Load testing integration**
   - Run Apache Bench (ab) or k6 for sustained load
   - Measure performance under realistic traffic

6. **Alerting integration**
   - Send Slack/PagerDuty alert on OMIT decision
   - Weekly summary of deployment history

7. **Machine learning**
   - Predict deployment success based on historical data
   - Recommend optimal deployment times

---

## License

Part of the AiCan 2.0 platform.
Copyright © 2025 AiCan Development Team.

---

**Document Version:** 1.0
**Last Updated:** 2025-11-17
**Maintained By:** Claude Code (CC1)
**Compliance:** SOP v25.1, F²S², H0M, KIO, NIST/CISA
