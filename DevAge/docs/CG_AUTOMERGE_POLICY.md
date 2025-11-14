# CG Auto-Merge Policy

## Purpose

This document defines the **safe auto-merge policy** for low-risk changes (docs, tests, chore) that can be automatically merged without human review.

## Scope

### ✅ Allowed (Auto-Merge Eligible)

- **Documentation**: Markdown files, README updates, code comments
- **Tests**: Unit tests, integration tests, test fixtures
- **Chore**: Dependency updates (lockfiles), CI/CD config (non-security), formatting
- **Config**: Non-production config files (e.g., `.editorconfig`, `.prettierrc`)

### ❌ Forbidden (Requires Human Review)

- **Production Code**: Any changes to `packages/` business logic
- **Security**: Changes to `.github/security/`, `.github/rulesets/`, authentication
- **Policy**: Changes to `CLAUDE.md`, `SOP_*.md`, agent policies
- **Breaking Changes**: API changes, schema migrations, major refactors
- **Infrastructure**: Deployment configs, secrets, environment variables

## Required Labels

A PR must have **both** labels to be eligible:

1. `cg-auto-merge` - Opt-in label indicating PR is safe for auto-merge
2. `cg-docs-safe` - Confirms PR contains only docs/tests/chore changes

## Workflow Behavior

The `.github/workflows/cg_automerge_docs.yml` workflow:

1. **Triggers** on:
   - PR opened/updated with required labels
   - Check suite completion
   - Status updates

2. **Validates**:
   - All required checks pass (green)
   - No merge conflicts
   - Base branch is approved (`main`, `release/*`)
   - File paths match allowed patterns

3. **Merges**:
   - Uses squash merge
   - Deletes branch after merge
   - Posts success comment

4. **Blocks**:
   - If any condition fails, posts failure comment
   - PR remains open for human review

## Safety Constraints

### Never Auto-Merge

- PRs without both required labels
- PRs with failing checks
- PRs with conflicts
- PRs targeting non-approved branches
- PRs touching forbidden paths

### Human Override

- Remove `cg-auto-merge` label to disable auto-merge
- Add `needs-review` label to force human review
- Comment `/hold` to temporarily block auto-merge

## Extension Policy

**CRITICAL**: This workflow must **never** be extended to production code without:

1. Explicit architectural review
2. Security team approval
3. Updated policy documentation
4. Gradual rollout with monitoring

## Related

- Workflow: `.github/workflows/cg_automerge_docs.yml`
- Team Bus: https://github.com/A-iCan/AiCan_2.0/issues/525
- Task: cg-20251113-automerge-docs-001

