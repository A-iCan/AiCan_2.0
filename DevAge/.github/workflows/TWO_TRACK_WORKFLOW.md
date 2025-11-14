# Two-Track CI/CD Workflow

## Overview

This repository implements a **two-track CI/CD pipeline** that correctly routes our two subscription workstreams:

1. **Track 1: Claude Code** (Complex R&D) → Auto-create PR, **mandatory review**, no auto-merge
2. **Track 2: Jules Bot** (High-volume routine) → Auto-create PR, **auto-merge on CI pass**

## Rationale

### Hypothesis (H0): "All PRs can be auto-merged"
**Adversarial Analysis:** Claude Code is our "deep reasoning" asset for complex, high-risk tasks. By definition, its output carries the highest risk of unforeseen consequences, logical flaws, or architectural mismatches.

**Scientific Conclusion:** We **REJECT H0**. Automerging high-risk, complex patches violates our "0 regression" mandate and bypasses the validation step of the scientific method.

### KIO Framework

**OMIT:**
- Automerging Claude Code PRs (0 regression violation)

**KEEP:**
- Auto-create PR for both workstreams
- Auto-merge for Jules Bot (high-volume, low-risk)
- Mandatory review for Claude Code (complex, high-risk)

**INTEGRATE:**
- Two-track CI/CD pipeline with proper routing

## Implementation

### Track 1: Claude Code (Complex R&D)

**Identification:**
- Author is NOT `google-labs-jules[bot]`
- PR body contains "Claude Code", "claude-code", or "REQUIRES MANDATORY REVIEW"
- Branch name contains `claude`, `feat/V6`, `rnd/`
- Label `claude-code` or `complex-rnd` exists

**Workflow:**
1. GG assigns complex task to Claude Code subscription
2. Claude executes deep reasoning task, produces patch
3. CU Agent auto-creates PR with flag: `REQUIRES MANDATORY REVIEW`
4. `.github/workflows/claude-review-required.yml` flags PR for review
5. CI runs all tests (80+ tests)
6. **Human-in-the-loop review required** (validation step)
7. Manual merge after validation
8. Result: "0 regression" maintained

**Files:**
- `.github/workflows/claude-review-required.yml` - Flags PRs, disables auto-merge, posts comment

### Track 2: Jules Bot (Rapid Iteration)

**Identification:**
- Author is `google-labs-jules[bot]`
- Label `jules:auto` applied automatically

**Workflow:**
1. GG dispatches hypotheses (H01-H60) to Jules queue
2. Jules Bot processes task, creates PR
3. `.github/workflows/jules-labeler.yml` adds `jules:auto` label
4. CI runs all tests (80+ tests)
5. `.github/workflows/jules-automerge.yml` enables auto-merge on CI pass
6. **Auto-merge if CI passes** (rapid iteration)
7. If CI fails, PR is pruned (not merged)
8. Result: Exponential pace on routine tasks

**Files:**
- `.github/workflows/jules-labeler.yml` - Labels Jules PRs
- `.github/workflows/jules-automerge.yml` - Enables auto-merge for Jules PRs

## Guardrails

### P0: Security (Zero Tolerance)
- All PRs must pass security checks
- No exceptions for either track

### P1: Performance (Hypothesis Required)
- Jules PRs: Auto-merge on CI pass (n≥30, p<0.05)
- Claude PRs: Manual validation required

### P2: Quality (Hallucination Prevention)
- Jules PRs: CI gates prevent regressions
- Claude PRs: Human review prevents logical flaws

## Verification

### Check Track 1 (Claude Code)
```bash
# List PRs flagged for review
gh pr list --label "review-required" --label "claude-code"
```

### Check Track 2 (Jules Bot)
```bash
# List PRs with auto-merge enabled
gh pr list --label "jules:auto" --state open
```

## Compliance

This workflow enforces the "[A]iCan Dev Scientific Method":
- **Generate** → Auto-create PR (both tracks)
- **Test** → CI runs (both tracks)
- **Validate** → Human review (Track 1) or CI pass (Track 2)
- **Keep/Prune** → Manual merge (Track 1) or auto-merge (Track 2)

## References

- SOP v25.1: Adversarial Analysis Framework
- SOP v22.0: Agent Coordination Pattern
- [A]iCan Dev Scientific Method: Generate → Test → Outcome → Learn

