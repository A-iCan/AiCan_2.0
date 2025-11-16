# AiDSM Maintenance SOP

**Purpose:** Guidelines for maintaining the AiDSM Org Policy enforcement workflow and preventing recurring "required workflow not satisfied" errors.

**Authority:** SOP v22.2.3 § 0.9 IFF Protocol + Organization Ruleset 9523629

**Last Updated:** 2025-11-15

---

## Critical Contract

The following are **platform invariants** and must not be changed without coordinating with AiDSM maintainers:

| Item | Value | Protection |
|------|-------|-----------|
| Workflow path | `.github/workflows/aidsm_enforcement.yml` | Org ruleset 9523629 depends on this exact path |
| Trigger event | `on: pull_request` | Must trigger on PRs to main |
| Trigger branch | `main` | Must filter to main branch only |
| Trigger types | `[opened, synchronize, reopened]` | Must run on PR creation, updates, and reopens |

**If any of these change:**
- Update org ruleset 9523629 in parallel, OR
- All PRs to main will be permanently blocked.

---

## Common Issues & Fixes

### Issue 1: "Required workflow not satisfied" on blocked PR

**Symptom:**
- GitHub says: "Required workflow 'AiDSM Org Policy (Required Workflow), .github/workflows/aidsm_enforcement.yml' is not satisfied"
- PR's Checks tab shows NO AiDSM check

**Root Cause:**
- PR was opened **before** `.github/workflows/aidsm_enforcement.yml` existed (pre-workflow PR)
- OR workflow triggers don't match PR event

**Fix:**
```bash
git commit --allow-empty -m "chore: trigger AiDSM enforcement workflow"
git push origin <your-branch-name>
```

**Why:** Forces a new commit → triggers all workflows on new HEAD → AiDSM passes → ruleset satisfied.

---

### Issue 2: AiDSM check fails on valid PR

**Symptom:**
- AiDSM check appears in Checks tab
- Status shows "Failed" or "Cancelled"

**Root Cause:**
- One of the validation jobs (preflight, schema, experiment, governance) failed
- OR workflow has an `if:` condition that evaluates false

**Fix:**
1. Open the failed workflow run (click the "Failed" check).
2. Look for the failing job step.
3. Fix the actual validation issue in code/docs.
4. Push a commit with the fix.
5. Workflow re-runs automatically; should pass.

---

### Issue 3: Workflow file accidentally deleted or renamed

**Symptom:**
- AiDSM check stops appearing on any PRs
- Previously unblocked PRs are now blocked

**Root Cause:**
- Someone renamed/deleted `.github/workflows/aidsm_enforcement.yml`

**Fix (Immediate):**
```bash
git restore .github/workflows/aidsm_enforcement.yml
git push origin main
```

If the file is actually gone from history:
1. Restore from backup: `git show HEAD~1:.github/workflows/aidsm_enforcement.yml > .github/workflows/aidsm_enforcement.yml`
2. Commit and push to main
3. Apply empty-commit fix to all blocked PRs

---

## Maintenance Tasks

### Weekly: Canary Test

Whenever AiDSM workflow or org ruleset changes:

1. Create a trivial test PR (e.g., edit a comment in a markdown file)
2. Verify:
   - AiDSM check appears in Checks tab
   - AiDSM check passes (green checkmark)
   - Merge button is enabled (no required status blocker)
3. Merge the canary PR
4. Delete the test branch

**Why:** Catches ruleset mismatches before they block developer PRs.

---

### Monthly: Audit Trail Review

Check `/issues/525` (AiDSM Coordination Hub) for:
- New patterns of blocked PRs
- Changes to workflow configuration
- Integration health (Bus v3 message flow)

Post summary comment with:
- Number of pre-workflow PR fixes applied
- Any ruleset mismatches discovered
- Recommended improvements

---

### Quarterly: Platform Invariants Review

Review this SOP and confirm:
- Workflow path is still `.github/workflows/aidsm_enforcement.yml`
- Org ruleset 9523629 still points to that path
- Trigger configuration matches this SOP
- All documentation is up-to-date

Update the "Last Updated" date when reviewed.

---

## Escalation Path

**If none of the above fixes work:**

1. Open GitHub issue with:
   - Link to blocked PR
   - Screenshot of Checks tab (showing what's running or not)
   - Output of: `git log -1 --oneline` (on the PR's branch)
   - Confirmation that `.github/workflows/aidsm_enforcement.yml` exists with correct triggers

2. Tag: `@aidsm-maintainers`

3. Include error message verbatim

This gives maintainers minimal required context to debug ruleset edge cases.

---

## Guard Rails

### Guard 1: Lock the Contract

Add comment to top of `.github/workflows/aidsm_enforcement.yml`:

```yaml
# NOTE: This file is tied to Org ruleset 9523629 ("AiDSM Org Policy").
# Do NOT rename, delete, or move without updating the org ruleset.
# Violations will permanently block all PRs to main.
```

---

### Guard 2: "Audit Mode" vs "Strict Mode"

Keep workflow in **audit mode** by default:

```yaml
env:
  AIDSM_MODE: audit
```

This means:
- Validation runs
- Violations are logged as warnings
- Workflow always passes (`exit 0`)
- Never blocks merges

Switch to **strict mode** only when:
- You're confident in validation rules
- You've tested on canary PRs
- You want failures to actually block merges

```yaml
env:
  AIDSM_MODE: strict
```

---

### Guard 3: Change Log

Whenever `.github/workflows/aidsm_enforcement.yml` is modified:

1. Commit message must include:
   - What changed
   - Why it changed
   - Whether ruleset needs updating

Example:
```
fix(aidsm): Fix trigger from pull_request_target to pull_request

- Changed trigger to execute on incoming PRs (not just target PRs)
- Added checks: write and statuses: write for status reporting
- Resolves issue #2079: "Required workflow not satisfied" on blocked PRs
- Org ruleset 9523629 updated in parallel (see linked PR)
```

2. Create corresponding PR with title like:
   ```
   chore(aidsm): Update workflow trigger + permissions
   ```

3. Require at least one approval from `@aidsm-maintainers`

---

## References

- **Workflow File:** `.github/workflows/aidsm_enforcement.yml`
- **Org Ruleset:** 9523629 ("AiDSM Org Policy Enforcement")
- **Coordination Hub:** GitHub Issue #525
- **Authority:** SOP v22.2.3 § 0.9 IFF Protocol
- **Bus v3 Schema:** `src/coordination/schema.ts`
- **Precondition Guards:** `docs/PRECONDITION_GUARDS.md`

---

## History

| Date | Change | By |
|------|--------|-----|
| 2025-11-15 | Initial SOP: Pre-workflow PR fix + maintenance tasks | CC4 |
