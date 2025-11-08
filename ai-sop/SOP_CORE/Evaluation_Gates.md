# Evaluation and Release Gates

**Framework:** SVC (Ship / Validate / Correct)  
**Methodology:** H₀M (Hypothesis-Driven Statistical Validation)

## SVC Decision Framework

**SHIP:**
- All tests passing (100%)
- H₀M validation: p < 0.01
- Zero regressions confirmed
- Golden Signals within thresholds

**VALIDATE:**
- 80-99% tests passing
- Need 1-2 iterations
- Minor threshold breaches (<10%)

**CORRECT:**
- <80% tests passing
- Critical failures detected
- Rollback required

## H₀M Statistical Validation

**Requirements:**
- Sample size: n ≥ 300 per group
- Significance: α = 0.01 (99% confidence)
- Power: β = 0.90 (90% power)
- Effect size: Cohen's d (calculated)

**Test Template:**
```yaml
experiment:
  h0_null: "Change X has NO effect on metric Y"
  h1_alternative: "Change X improves metric Y by Z%"
  control: {baseline_metrics, n: 300}
  treatment: {modified_metrics, n: 300}
  success: {metric_improvement: "Z%", p_value: "<0.01"}
```

## Quality Gates

**P0 (Security):** Zero critical vulnerabilities  
**P1 (Performance):** Zero regression, P95 < 300s  
**P2 (Quality):** Hallucination < 2%, test coverage > 80%
