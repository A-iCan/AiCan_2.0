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
1. **Repo Identity:** MUST verify `git remote get-url origin` is A-iCan/AiCan_2.0 before execution.
2. **Branch Existence:** MUST verify branch exists via `git rev-parse` before any `git push` or `gh pr create`.
3. **No Regression:** Promotion (P) is BLOCKED if any secondary metric (Latency, Cost) violates hard limits.

## Repository Structure (Repo-First Rule)
```
/DevApp/        → Production applications (user-facing)
/DevAge/        → Development artifacts (experiments, agents, prompts)
/DevAge/agents/ → Agent definitions with bus interfaces
/DevAge/experiments/ → YAML specs with hypothesis, metrics, guardrails
/DevAge/prompts/ → Versioned prompt templates
/DevAge/eval/   → Evaluation scripts and validators
```

## ADSM Workflow Example (H58: AI Code Review)
1. **H**: Propose H58 - "AI Code Review improves code quality acceptance by 5%"
2. **E**: Create `DevAge/experiments/h58-ai-code-review.yaml` with metrics
3. **X**: Deploy to internal Cloud Run with logging
4. **V**: Analyze metrics using statistical tests (p < 0.05)
5. **S**: Automated decision (promote if p95 latency < 5s AND cost < $0.05/review)
6. **P**: Merge to main only if passed selection gate
7. **R**: Document learnings in bus STATUS message

## Enforcement
All new features MUST follow ADSM. Regression = blocking violation. Cost and latency are hard limits.
