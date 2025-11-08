# Phase 0: Statistical Analysis Framework & Success Criteria

**Agent:** Claude Code 2 (Analysis)
**Status:** ACTIVE
**Created:** 2025-11-04
**Purpose:** Define measurement methodology, success criteria, and decision matrix for Phase 0

---

## HYPOTHESIS FRAMEWORK (H0M Methodology)

### Hypothesis Statement

**H0 (Null):** In-house infrastructure will NOT achieve both:
- Throughput improvement ≥ 10x over AIS, AND
- Cost reduction ≤ 50% of AIS cost

**H1 (Alternative):** In-house infrastructure WILL achieve both improvements.

### Success Criteria (HARD GATES - No exceptions)

**Gate 1: Throughput (≥10x improvement)**
- Metric: Average execution time (seconds)
- Baseline: AIS average latency (measured at T1)
- Target: In-house latency ≤ AIS latency / 10
- Statistical: p < 0.05, effect size ≥ 10
- Sample size: n = 100 iterations each

**Gate 2: Cost (≤50% of AIS)**
- Metric: Cost per test execution
- AIS cost: Token usage × $X per 1M tokens
- In-house cost: Infrastructure + external API costs
- Target: In-house cost ≤ AIS cost × 0.5
- Evidence: Token counts + deployment cost breakdown

**Gate 3: Statistical Validity**
- p-value: < 0.05 (95% confidence)
- Effect size (Cohen's d): ≥ 10
- Sample size: n ≥ 100 iterations
- Distribution: Normal or documented non-normal

**Gate 4: Stability (No regressions)**
- Golden Signals maintained:
  - Error rate: ≤ baseline + 2σ
  - Latency P95: ≤ baseline × 1.5
  - Zero P0 test failures

### Failure Criteria (Auto-triggers NO-GO)

**If ANY of these occur:**
- Gate 1: Throughput < 10x (proceed with caution)
- Gate 2: Cost > 50% of AIS (economic case fails)
- Gate 3: p ≥ 0.05 (result not statistically valid)
- Gate 4: Any regression in Golden Signals
- Data quality: Outliers > 5% of samples (investigate)

---

## MEASUREMENT PROTOCOL

### Data Collection (Phase 0 Tasks 1-2)

#### AIS Baseline (100 iterations)
```
Test Suite: 78 tests (current coverage)
Metric Collection:
- Execution time (per iteration)
- Token usage (per iteration)
- Error count (per iteration)
- Wall-clock time (start to finish)

Formula:
  AIS_avg_latency = sum(iteration_times) / 100
  AIS_avg_tokens = sum(token_counts) / 100
  AIS_cost = AIS_avg_tokens × (rate_per_1M_tokens / 1M)
```

#### In-House Baseline (100 iterations)
```
Test Suite: Same 78 tests
Metric Collection:
- Execution time (per iteration)
- Infrastructure cost (EC2/Lambda/compute)
- External API tokens (if applicable)
- Wall-clock time

Formula:
  InHouse_avg_latency = sum(iteration_times) / 100
  InHouse_total_cost = infrastructure_cost + (api_tokens × rate)
  InHouse_cost_per_iteration = InHouse_total_cost / 100
```

### Data Format (Expected)

Each iteration produces JSON:
```json
{
  "iteration": 1,
  "platform": "ais",
  "timestamp": "2025-11-04T12:00:00Z",
  "test_suite": "78_tests",
  "execution_time_seconds": 45.32,
  "token_usage": 2847,
  "error_count": 0,
  "tests_passed": 78,
  "tests_failed": 0
}
```

Collect 100 of these per platform → 200 total JSON objects.

---

## STATISTICAL ANALYSIS (Phase 0 Task 3)

### Throughput Comparison

#### Step 1: Data Loading
```python
import json
import numpy as np
from scipy import stats

# Load AIS data (100 samples)
with open('ais_baseline_metrics.jsonl') as f:
    ais_data = [json.loads(line) for line in f]

# Load In-house data (100 samples)
with open('inhouse_baseline_metrics.jsonl') as f:
    inhouse_data = [json.loads(line) for line in f]

# Extract latencies
ais_latencies = np.array([d['execution_time_seconds'] for d in ais_data])
inhouse_latencies = np.array([d['execution_time_seconds'] for d in inhouse_data])

# Calculate throughput (inverse of latency)
ais_throughput = 1.0 / ais_latencies  # tests/second
inhouse_throughput = 1.0 / inhouse_latencies
```

#### Step 2: Descriptive Statistics
```python
print("=== AIS Baseline ===")
print(f"Mean latency: {np.mean(ais_latencies):.2f}s")
print(f"Std Dev: {np.std(ais_latencies):.2f}s")
print(f"P50: {np.percentile(ais_latencies, 50):.2f}s")
print(f"P95: {np.percentile(ais_latencies, 95):.2f}s")
print(f"P99: {np.percentile(ais_latencies, 99):.2f}s")
print(f"Mean throughput: {np.mean(ais_throughput):.4f} tests/sec")

print("\n=== In-House Baseline ===")
print(f"Mean latency: {np.mean(inhouse_latencies):.2f}s")
print(f"Std Dev: {np.std(inhouse_latencies):.2f}s")
print(f"P50: {np.percentile(inhouse_latencies, 50):.2f}s")
print(f"P95: {np.percentile(inhouse_latencies, 95):.2f}s")
print(f"P99: {np.percentile(inhouse_latencies, 99):.2f}s")
print(f"Mean throughput: {np.mean(inhouse_throughput):.4f} tests/sec")
```

#### Step 3: Hypothesis Test (Two-Sample t-test)
```python
# H0: mu_inhouse = mu_ais
# H1: mu_inhouse > mu_ais (one-tailed, testing for improvement)

t_stat, p_value = stats.ttest_ind(inhouse_throughput, ais_throughput)

print(f"\n=== Hypothesis Test ===")
print(f"t-statistic: {t_stat:.4f}")
print(f"p-value (two-tailed): {p_value:.6f}")
print(f"p-value (one-tailed): {p_value/2:.6f}")

# Gate check
if p_value < 0.05:
    print("✅ Result is statistically significant (p < 0.05)")
else:
    print("❌ Result is NOT statistically significant (p ≥ 0.05)")
```

#### Step 4: Effect Size (Cohen's d)
```python
# Cohen's d = (mean_new - mean_old) / pooled_std
mean_diff = np.mean(inhouse_throughput) - np.mean(ais_throughput)
pooled_std = np.sqrt(((len(inhouse_throughput)-1)*np.std(inhouse_throughput)**2 +
                       (len(ais_throughput)-1)*np.std(ais_throughput)**2) /
                      (len(inhouse_throughput) + len(ais_throughput) - 2))

cohens_d = mean_diff / pooled_std
throughput_improvement = np.mean(inhouse_throughput) / np.mean(ais_throughput)

print(f"\n=== Effect Size ===")
print(f"Throughput improvement: {throughput_improvement:.2f}x")
print(f"Cohen's d: {cohens_d:.4f}")

# Gate check
if throughput_improvement >= 10:
    print("✅ Gate 1 PASS: Throughput improvement ≥10x")
else:
    print(f"❌ Gate 1 FAIL: Throughput improvement only {throughput_improvement:.2f}x (need ≥10x)")
```

#### Step 5: Confidence Interval
```python
# 95% CI for throughput improvement
se = np.sqrt(np.var(inhouse_throughput)/len(inhouse_throughput) +
             np.var(ais_throughput)/len(ais_throughput))
ci_lower = mean_diff - 1.96 * se
ci_upper = mean_diff + 1.96 * se

print(f"\n=== Confidence Interval (95%) ===")
print(f"Mean difference: {mean_diff:.4f} tests/sec")
print(f"CI: [{ci_lower:.4f}, {ci_upper:.4f}] tests/sec")
print(f"Interpretation: We are 95% confident the true improvement is in this range")
```

### Cost Comparison

#### Step 1: Calculate AIS Cost
```python
# AIS token usage
ais_total_tokens = sum([d['token_usage'] for d in ais_data])
ais_avg_tokens_per_run = ais_total_tokens / len(ais_data)

# Pricing assumption: $0.50 per 1M tokens (Claude 3 Haiku rate)
rate_per_million_tokens = 0.50
ais_cost_per_run = (ais_avg_tokens_per_run / 1_000_000) * rate_per_million_tokens

print(f"=== AIS Cost Analysis ===")
print(f"Total tokens (100 runs): {ais_total_tokens:,}")
print(f"Avg tokens per run: {ais_avg_tokens_per_run:,.0f}")
print(f"Rate: ${rate_per_million_tokens}/1M tokens")
print(f"Cost per run: ${ais_cost_per_run:.6f}")
print(f"Cost per 100 runs: ${ais_cost_per_run * 100:.2f}")
```

#### Step 2: Calculate In-House Cost
```python
# In-house infrastructure cost breakdown
ec2_hours_used = 0.5  # Estimated hours for 100 iterations
ec2_hourly_rate = 0.0384  # t3.micro on-demand (adjust as needed)
ec2_cost = ec2_hours_used * ec2_hourly_rate

# In-house external API cost (if using Claude API as fallback)
inhouse_total_tokens = sum([d['token_usage'] for d in inhouse_data])
inhouse_api_cost = (inhouse_total_tokens / 1_000_000) * rate_per_million_tokens

# Total in-house cost
inhouse_total_cost = ec2_cost + inhouse_api_cost
inhouse_cost_per_run = inhouse_total_cost / 100

print(f"\n=== In-House Cost Analysis ===")
print(f"EC2 cost (0.5h @ ${ec2_hourly_rate}/h): ${ec2_cost:.2f}")
print(f"API tokens: {inhouse_total_tokens:,}")
print(f"API cost: ${inhouse_api_cost:.6f}")
print(f"Total cost (100 runs): ${inhouse_total_cost:.2f}")
print(f"Cost per run: ${inhouse_cost_per_run:.6f}")
```

#### Step 3: Cost Ratio
```python
# Cost comparison
cost_ratio = inhouse_cost_per_run / ais_cost_per_run
cost_reduction_percent = (1 - cost_ratio) * 100

print(f"\n=== Cost Comparison ===")
print(f"AIS cost per run: ${ais_cost_per_run:.6f}")
print(f"In-house cost per run: ${inhouse_cost_per_run:.6f}")
print(f"Cost ratio (in-house / AIS): {cost_ratio:.2f}")
print(f"Cost reduction: {cost_reduction_percent:.1f}%")

# Gate check
if cost_ratio <= 0.5:
    print("✅ Gate 2 PASS: Cost ≤50% of AIS")
else:
    print(f"❌ Gate 2 FAIL: Cost is {cost_ratio*100:.0f}% of AIS (need ≤50%)")
```

---

## DECISION MATRIX

### Scenario 1: All Gates PASS (H0 Rejected)

**Conditions:**
- ✅ Throughput improvement ≥ 10x
- ✅ Cost ≤ 50% of AIS
- ✅ p < 0.05 (statistically valid)
- ✅ No regressions

**Decision:** **GO - Proceed with Migration**
- Authorize Phases 1-6 execution
- Begin migration planning
- Timeline: 13 days per plan
- NNP Score: 0.90 (high confidence)

### Scenario 2: Gate 1 or 2 Fails (Partial Success)

**Conditions:**
- ❌ Throughput < 10x OR Cost > 50%
- ✅ Other gates pass

**Decision:** **CONDITIONAL GO - Investigate Further**
- Document why gate(s) failed
- Assess if threshold is achievable
- Options:
  1. Optimize architecture (2 week sprint)
  2. Re-measure with optimizations
  3. Adjust thresholds (with justification)
  4. Stay on AIS (revisit in 3 months)
- NNP Score: 0.50 (uncertain)

### Scenario 3: Multiple Gates Fail (H0 Accepted)

**Conditions:**
- ❌ Throughput < 10x AND Cost > 50%
- OR p ≥ 0.05 (not statistically valid)
- OR Regressions detected

**Decision:** **NO-GO - Stay on AIS**
- Do NOT proceed with migration
- Keep in-house as demo/experiment
- Focus on test expansion (78 → 381 tests)
- Revisit decision in 3 months
- NNP Score: 0.20 (low confidence)

### Scenario 4: Inconclusive (High Variance)

**Conditions:**
- Results near thresholds
- High variance in samples (CV > 30%)
- Potential outliers

**Decision:** **EXTEND - Collect More Data**
- Increase sample size to n=200 (double)
- Extended measurement period (2 weeks)
- Investigate variance sources
- Re-run analysis with larger sample
- Timeline: 2 additional weeks

---

## GATE SUMMARY TABLE

| Gate | Metric | Target | Data Source | Pass/Fail |
|------|--------|--------|-------------|-----------|
| 1 | Throughput improvement | ≥10x | Latency comparison | (Pending) |
| 2 | Cost reduction | ≤50% of AIS | Token counts + infra | (Pending) |
| 3 | Statistical significance | p < 0.05 | t-test | (Pending) |
| 4 | Effect size | Cohen's d ≥ 10 | Calculation | (Pending) |
| 5 | Stability | No regressions | Golden Signals | (Pending) |

---

## ANTI-HALLUCINATION PROTOCOL

**What We WILL Claim:**
- ✅ "Statistical testing confirms X with p < 0.05"
- ✅ "100 samples collected from platform Y"
- ✅ "Effect size calculated as Cohen's d = X"
- ✅ "Confidence interval [lower, upper]"

**What We WILL NOT Claim:**
- ❌ "Results show..." (without p-value)
- ❌ "Clearly better..." (without effect size)
- ❌ "Small sample suggests..." (without n ≥ 30)
- ❌ "Obviously faster..." (without timing data)

**Verification Before Publishing:**
- Run all analysis scripts
- Verify sample sizes (n=100 each)
- Check p-values and effect sizes
- Confirm no hallucinated metrics

---

## TIMELINE

**T+0-2 days:** Data collection (CU2 executes tests)
**T+3 days:** Statistical analysis (CC2 runs scripts)
**T+3-4 days:** Gate evaluation and scoring
**T+5 days:** Final report and GO/NO-GO decision

---

## NEXT STEPS

1. ✅ Receive raw metrics from CU2 (100 AIS + 100 in-house iterations)
2. ⏳ Load data into analysis framework
3. ⏳ Run throughput and cost comparisons
4. ⏳ Evaluate all 5 gates
5. ⏳ Post findings and recommendation to Team Bus

**CC2 Ready to Execute Immediately Upon Data Delivery**

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>
