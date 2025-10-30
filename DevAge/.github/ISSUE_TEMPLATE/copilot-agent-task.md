---
name: Copilot Agent Task
about: Template for delegating tasks to GitHub Copilot coding agent
title: '[COPILOT] '
labels: 'copilot-agent, agent-first'
assignees: ''
---

## Task Description
<!-- Clear, imperative description of what needs to be done -->

## Business Context
<!-- Why this task matters, what problem it solves -->

## Acceptance Criteria
<!-- Specific, testable conditions for completion -->
- [ ] Criterion 1
- [ ] Criterion 2
- [ ] Criterion 3

## Constraints & Guardrails
<!-- Files/areas to avoid, performance targets, style requirements -->
- Avoid: `path/to/avoid`
- Performance: <Xms latency
- Style: Follow existing patterns

## Testing Requirements
<!-- Tests, linters, CodeQL checks that must pass -->
- [ ] Unit tests pass
- [ ] Linting passes (ESLint/Pylint)
- [ ] CodeQL checks (if enabled)
- [ ] Manual testing (if applicable)

## MergeProof Gates
<!-- SOP v22 gates (P0/P1/P2) -->
- [ ] P0: Security (zero tolerance)
- [ ] P1: Performance (n≥30, p<0.05)
- [ ] P2: Quality (hallucination ≤5%)

## Instructions for Copilot
<!-- Optional: Specific instructions for the coding agent -->
<!-- Example: "Use streaming upload to avoid 413 errors. Test with 10MB payload." -->

---

**To Delegate:**
1. Assign this issue to **Copilot** (Assignees → Copilot)
2. Or use Agents panel (GitHub.com) for ad-hoc delegation
3. Iterate via `@copilot` mentions in PR comments
4. Merge when all gates pass

**Status**: Ready for delegation

