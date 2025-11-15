# [A]iCan Dev Scientific Method (ADSM)

## Goal
Maximize experiment throughput (AI-speed) with **zero regression** in production.

## Core States: H → E → X → V → S → P → R

| State | Description | Artifact | Guardrail |
| :--- | :--- | :--- | :--- |
| **H**ypothesis | Proposal for change | Issue/Bus DIRECTIVE | Business value, priority |
| **E**xperiment Spec | Machine-readable test definition | `DevAge/experiments/*.yaml` | Metrics, guardrails defined |
| **X**ecution | Running the test | CI/CD, Cloud Run, logging | Observability, failure detection |
| **V**alidation | Metric aggregation & statistical test | `DevAge/eval/statistics.py` | Statistical significance (p < 0.05) |
| **S**election | Automated decision (promote/prune) | Experiment status update | Hard limits enforcement (cost, latency) |
| **P**romotion | Merge variant to main baseline | Pull request (gated by V) | CI/CD enforcement, no regression |
| **R**etrospective | Learning captured for next cycle | Bus STATUS, final report | Root cause analysis |

## Mandatory Guardrails (Pre-Flight Checks)

1. **Repo Identity:** MUST verify `git remote get-url origin` is A-iCan/AiCan_2.0
2. **Branch Existence:** MUST verify branch exists via `git rev-parse` before push/PR
3. **No Regression:** Promotion (P) BLOCKED if secondary metrics violate hard limits

## Repository Structure (Repo-First Rule)

```
/DevApp/           → Production applications (user-facing)
/DevAge/           → Development artifacts (experiments, agents, prompts)
/DevAge/agents/    → Agent definitions with bus interfaces
/DevAge/experiments/ → YAML experiment specs with metrics & guardrails
/DevAge/prompts/   → Versioned prompt templates
/DevAge/eval/      → Evaluation and validation scripts
```

## Implementation Status
- **H58 (AI Code Review):** First canonical ADSM Experiment (see h58-ai-code-review.yaml)
