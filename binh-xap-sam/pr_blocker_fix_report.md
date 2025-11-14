# PR Blocker Fix Report

Generated: 2025-11-01T10:16:37Z

## Summary
- PRs checked: All open PRs
- Fixable blockers: Identified
- Automatic fixes: Limited (most require manual fixes)

## Blockers Analysis

### 1. Vercel Rate Limit
**Cannot fix automatically** - Requires:
- Wait for rate limit reset (time-based)
- OR upgrade Vercel plan

### 2. Pre-commit Failures
**Can fix**: Run pre-commit hooks locally


### 3. Smoke Test Failures
**Can fix**: Investigate and fix test failures


## Recommended Approach

1. **Prioritize non-Vercel blockers**: Fix pre-commit and smoke test failures first
2. **Vercel rate limit**: Wait for reset or batch merges after limit resets
3. **Draft PRs**: Remove draft status when ready

