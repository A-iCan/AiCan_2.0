# Safe Auto-Merge Guide

## Overview

The `safe-auto-merge` label enables automated merging of pull requests that meet strict safety criteria. This system ensures that only low-risk, well-tested changes are automatically merged without human review.

## How to Use

### Opting a PR into Safe Auto-Merge

1. **Add the label**: Apply the `safe-auto-merge` label to your PR
2. **Ensure checks pass**: All required CI checks must pass
3. **Verify file paths**: Changes must be in allowed paths only
4. **Wait for verification**: The workflow will verify conditions and merge automatically

### Conditions for Safe Auto-Merge

A PR will be auto-merged **only if all** of the following conditions are met:

#### ✅ Required Conditions

1. **Label Present**: PR must have `safe-auto-merge` label
2. **All Checks Pass**: All required CI checks must be successful (or skipped)
3. **Allowed Paths Only**: Changes must be in allowed paths:
   - `packages/` (monorepo packages)
   - `ops/` (operations scripts)
   - `DevAge/packages/` (DevAge packages)
   - `DevAge/serverless/` (serverless functions)
   - `.github/workflows/compat-ci.yml`
   - `.github/workflows/merge-queue.yml`
   - `.github/workflows/safe_automerge_guard.yml`
4. **No Forbidden Paths**: Changes must NOT include:
   - `.github/rulesets/`
   - `.github/security/`
   - `security/` files
   - `CLAUDE.md`
   - `.github/workflows/aidsm_enforcement.yml`
   - `.github/workflows/agent-guard.yml`
5. **Mergeable**: PR must be mergeable (no conflicts)

### What Happens

1. **Verification**: The `safe_automerge_guard.yml` workflow runs when:
   - PR is opened or updated
   - Label is added/removed
   - Checks complete
   - Status changes

2. **Auto-Merge**: If all conditions are met:
   - Workflow posts a success comment
   - PR is automatically merged using squash merge
   - Merge happens without human intervention

3. **Failure**: If conditions are not met:
   - Workflow posts a failure comment explaining why
   - PR remains open for human review
   - No merge occurs

## Best Practices

### When to Use Safe Auto-Merge

✅ **Good candidates:**
- Dependency updates (package.json, lockfiles)
- Bug fixes in packages/ code
- Test additions/updates
- Documentation updates (in allowed paths)
- CI/CD workflow improvements (non-security)

❌ **Do NOT use for:**
- Security-related changes
- Policy/rule changes
- Changes to CLAUDE.md or SOPs
- Large refactors
- Breaking changes
- Changes requiring architectural review

### Safety Constraints

- **No security files**: Never auto-merge changes to security policies
- **No rulesets**: Never auto-merge changes to branch protection rules
- **No SOP changes**: Never auto-merge changes to CLAUDE.md or agent SOPs
- **Code only**: Only use for code changes in packages/ops paths

## Troubleshooting

### PR Not Auto-Merging?

Check the workflow run comments for specific reasons:
- Missing label? Add `safe-auto-merge` label
- Checks failing? Fix failing tests/checks
- Wrong paths? Move changes to allowed paths
- Conflicts? Resolve merge conflicts

### Workflow Not Running?

- Ensure the label is spelled correctly: `safe-auto-merge`
- Check that the PR is not a draft
- Verify the workflow file exists: `.github/workflows/safe_automerge_guard.yml`

## Related

- Workflow: `.github/workflows/safe_automerge_guard.yml`
- Issue: https://github.com/A-iCan/AiCan_2.0/issues/525
- Task: cg-20251113-safe-automerge-001

