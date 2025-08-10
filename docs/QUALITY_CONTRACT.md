# AiCan Quality Contract

This contract defines the non-negotiable rules every autonomous coding instance must satisfy before escalating.

- Tests
  - Unit and integration tests exist for changed code paths.
  - Coverage ≥ 85% (or policy minimum).
- Quality
  - Lint clean (ruff), formatted (black), imports sorted (isort).
  - Typed (mypy clean) and documented (pydocstyle clean).
- Security
  - Bandit passes; dependencies audited (pip-audit).
- Evidence
  - AI review checklist completed (.vscode/ai_review_template.md).
  - ADR added when touching orchestrator/agents design.
- CI Gates
  - GateStatus = OPEN with no critical test failures.
- Risk
  - Risk score below policy threshold; else escalate to Code Expert.

No merge to main without passing this contract. No exceptions.