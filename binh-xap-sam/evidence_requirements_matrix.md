# Evidence Requirements Matrix (Scientific Standard)

## Claim Type Classification & Evidence Burden

| Claim Type | Evidence Required | Statistical Rigor | Example |
|------------|------------------|-------------------|---------|
| **100% Accuracy** | n_total, n_pass, n_fail, test logs, reproducibility protocol | 100.0% requires ALL tests passing, sample size ≥ 30 | "88/88 tests passing (100.0%)" + test output link |
| **0% False Positive** | Sample size ≥ 1000, confidence interval, methodology | p < 0.05, CI: [0%, upper_bound], Bayesian posterior | "0/1000 false positives (0%, 95% CI: 0-0.37%)" |
| **Operational Status** | `ps aux` output showing processes, health check response | Process count > 0, HTTP 200 responses | "3 processes running [PID list], /health returns 200" |
| **Historical Incident** | Timestamp, logs, git commit showing issue | Primary source documents required | "2025-08-09 incident: [link to logs]" |
| **Code Pattern** | Executable code example, before/after comparison | Must be runnable, not pseudocode | See line 39-48 (PASS), uses real syntax |

## Null Hypothesis Testing Framework (H₀M)

### For ANY quantitative claim:
```
H₀: Claim is FALSE until proven TRUE
α (significance level): 0.05
Required evidence: Reject H₀ with p < α

Example:
Claim: "System is operational"
H₀: System is NOT operational
Test: ps aux | grep process_name
Result: 0 processes found
Conclusion: FAIL TO REJECT H₀ → System is NOT operational
```

## Tiered Verification Requirements (F2S2: Fail-Safe, Succeed Securely)

### Tier 1: CRITICAL (Production Deployment, System Operational)
```bash
# Required verification sequence:
1. ps aux | grep [process] | grep -v grep | wc -l  # Must be > 0
2. curl -s http://service/health | jq '.status'    # Must return "healthy"
3. [service].test_suite.run()                       # Must show n_pass/n_total
4. Review error logs (past 24h)                     # Must show no CRITICAL errors
```

### Tier 2: IMPORTANT (Feature Complete, Tests Pass)
```bash
# Required verification:
1. pytest path/to/tests -v                          # Capture output
2. Functional test with real data sample
3. Report: n_pass/n_total (percentage to 1 decimal)
```

### Tier 3: MINOR (Import Works, File Exists)
```bash
# Acceptable verification:
1. python3 -c "import module; print('OK')"
2. ls -lh /path/to/file
```

## NNP (Nothing New Please) - Anti-Complexity Principle

Before adding ANY new component, verify:
```
Q1: Does existing solution already handle this? → Search codebase FIRST
Q2: Can this be done by editing existing file? → ALWAYS prefer Edit over Write
Q3: Is new file absolutely necessary? → Require user approval for new files
Q4: Will this create tech debt? → Document maintenance burden
```

## Statistical Claims Checklist

Before claiming ANY percentage:
- [ ] Sample size (n) specified
- [ ] Methodology documented
- [ ] Confidence interval calculated (if n < 100)
- [ ] Raw data available for review
- [ ] Reproducibility protocol provided

### Example of CORRECT statistical claim:
```
Accuracy: 147/150 tests passing (98.0%, 95% CI: 94.2%-99.4%)
Method: PyTest test suite, real data samples
Date: 2025-11-01
Reproducibility: `pytest tests/ -v --json-report`
```

### Example of INCORRECT claim (HALLUCINATION):
```
❌ "System achieved 100% accuracy"
   Missing: n=?, method=?, CI=?, logs=?
```

## Meta-Verification Protocol

Every documentation update must pass:
```bash
# Run meta-verification:
python3 /tmp/claude_md_verification_test.py

# Exit code 0 = PASS (doc follows own rules)
# Exit code 1 = FAIL (doc violates own rules)
```

## Devil's Advocate Questions (Pre-Claim Gate)

Before making ANY success claim, answer:
1. **"How can I DISPROVE this claim?"** → Run that test
2. **"What's the opposite test?"** → Run it too
3. **"Am I testing prerequisites or actual functionality?"** → Test actual
4. **"Would I bet my salary on this claim?"** → If no, don't claim
5. **"What would make this claim FALSE?"** → Check for those conditions

## Integration Protocol

When adding content to CLAUDE.md:
```
1. Write claim
2. Run meta-verification test
3. If test fails → Fix claim or add evidence
4. If test passes → Commit
5. Never commit if meta-verification fails
```
