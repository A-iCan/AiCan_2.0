# [A]iCan Dev Scientific Method (ADSM)

## Goal
Maximize experiment throughput (AI-speed) with zero regression in production.

## Core States (H → E → X → V → S → P → R)
| State | Description | Artifacts | Guardrail Focus |
| :--- | :--- | :--- | :--- |
| **H**ypothesis | Proposal for change (e.g., new prompt, new tool). | Issue or Bus DIRECTIVE | Business Value / Priority |
| **E**xperiment Spec | Machine-readable definition of the test. | `DevAge/experiments/*.yaml` | Metrics and Guardrails |
| **X**ecution | Running the test (offline validation, canary deploy). | CI/CD, Cloud Run, Cloud Logging | Observability / Failure Detection |
| **V**alidation | Aggregation and comparison of metrics (t-test, p-value). | `DevAge/eval/statistics.py` | Statistical Significance |
| **S**election | Automated decision based on V (promote/prune). | Experiment status update | Hard Limits / Cost |
| **P**romotion | Merging variant code/config to the `main` baseline. | Pull Request (gated by V) | CI/CD Enforcement |
| **R**etrospective | Learning captured for next hypothesis. | Bus STATUS, Final Report | Root Cause Analysis |

## Mandatory Guardrails (Pre-Flight Checks)
1.  **Repo Identity:** MUST verify `git remote get-url origin` is A-iCan/AiCan_2.0 before execution.
2.  **Branch Existence:** MUST verify branch exists via `git rev-parse` before any `git push` or `gh pr create`.
3.  **No Regression:** Promotion (`P`) is BLOCKED if any secondary metric (Latency, Cost) violates hard limits.

## Principles

### Repo-First Rule
All code, configuration, and documentation MUST live in the repository. No external dependencies, no undocumented state.

### Statistical Rigor
- Minimum sample size: n ≥ 30
- Significance threshold: p < 0.05
- Effect size: Cohen's d for meaningful impact
- Baseline comparison: Always compare against production baseline

### Zero Regression
- Primary metric must improve
- Secondary metrics must not degrade beyond hard limits
- No exceptions for "temporary" regressions

### F²S² (Fast, Safe, Simple, Scalable)
- **Fast:** P95 latency ≤ 5s
- **Safe:** Zero secrets in code, all inputs validated
- **Simple:** Single Responsibility, minimal coupling
- **Scalable:** Stateless, horizontal scaling ready

## State Transitions

### H → E (Hypothesis to Experiment Spec)
**Requirements:**
- Clear hypothesis statement
- Defined success criteria (primary metric)
- Identified guardrails (secondary metrics)
- Resource estimates (cost, time)

**Outputs:**
- YAML experiment specification in `DevAge/experiments/`
- Linked issue or bus directive

### E → X (Experiment Spec to Execution)
**Requirements:**
- Valid YAML spec passes schema validation
- Pre-flight checks pass (repo identity, branch existence)
- Resources allocated (compute, budget)

**Outputs:**
- Experiment execution logs
- Metrics collection pipeline active
- Real-time monitoring dashboard

### X → V (Execution to Validation)
**Requirements:**
- Minimum sample size reached (n ≥ 30)
- Metrics collected for both baseline and variant
- No execution errors or timeouts

**Outputs:**
- Statistical analysis report
- Comparison tables (mean, std, p-value)
- Decision recommendation

### V → S (Validation to Selection)
**Requirements:**
- Statistical significance achieved (p < 0.05)
- Effect size meaningful (Cohen's d ≥ 0.5)
- Guardrails not violated

**Decision Matrix:**
| Primary Metric | Guardrails | Decision |
| :--- | :--- | :--- |
| Improved | Pass | PROMOTE |
| Improved | Fail | ITERATE |
| No change | Pass | OMIT |
| No change | Fail | OMIT |
| Degraded | Any | OMIT |

**Outputs:**
- Selection decision (PROMOTE / ITERATE / OMIT)
- Justification with metrics
- Updated experiment status

### S → P (Selection to Promotion)
**Requirements:**
- Selection decision = PROMOTE
- Code review approved
- CI/CD pipeline green
- Documentation updated

**Outputs:**
- Pull request merged to main
- Production deployment
- Metrics baseline updated

### P → R (Promotion to Retrospective)
**Requirements:**
- Production metrics collected (post-deployment)
- Comparison with pre-deployment baseline
- Incident report (if any issues)

**Outputs:**
- Retrospective report
- Lessons learned
- Updated experiment template
- Bus STATUS to team

## Implementation

### Directory Structure
```
DevAge/           # Experimental development
  experiments/    # YAML specs (State E)
  agents/         # Variant implementations
  prompts/        # Prompt templates
  eval/           # Validation scripts (State V)
  docs/           # Experiment documentation

DevApp/           # Production application
  agents/         # Promoted agents
  services/       # Production services
  config/         # Production config
```

### Experiment YAML Schema
```yaml
id: EXPERIMENT-ID
title: "Human-readable title"
owner: "team-name"
status: "proposed | running | completed"
baseline:
  agent: "baseline-name"
  version: "v1.0"
variants:
  - name: "variant-name"
    model: "MODEL_NAME"
    prompt_template: "path/to/prompt.txt"
traffic:
  strategy: "internal_only | canary | a_b_test"
  min_samples: 30
metrics:
  primary: "metric_name"
  secondary:
    - "latency_ms_p95"
    - "token_cost_usd"
guardrails:
  hard_limits:
    latency_ms_p95: 5000
    token_cost_usd_per_request: 0.05
```

### Pre-Flight Validator
Location: `DevAge/eval/preflight_validator.py`

**Checks:**
1. Repository identity verification
2. Branch existence validation
3. YAML schema compliance
4. Resource availability

**Usage:**
```python
from DevAge.eval.preflight_validator import check_repo_identity, check_branch_existence

# Before any git operation
check_repo_identity()
check_branch_existence("feature-branch-name")
```

## Anti-Hallucination Protocol

Before ANY success claim:
1. Run actual execution tests (not just imports)
2. Test with real data (not mock data)
3. Verify with system commands (not status files)
4. Count only functional tests (not trivial checks)
5. Report exact numbers (not approximations)
6. Document failures (never hide issues)

**Golden Rule:** Structure without behavior is worthless. Always test actual functionality with real data.

## References

- SOP v25.1 (§ 0.9 IFF Protocol, § 1.0 Agent Architecture)
- KASD Framework (Know, Assess, Strategize, Delegate)
- H0M + KIO Decision Framework
- F²S² Principles

## Version History

- v0 (2025-11-15): Initial ADSM framework implementation
