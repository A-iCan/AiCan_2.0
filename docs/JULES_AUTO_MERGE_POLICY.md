# Jules Auto-Merge Policy

**Authority:** User Directive (H0M Protocol)  
**SOP Version:** v24.1  
**Status:** ACTIVE  
**Last Updated:** 2025-11-06

---

## Policy Overview

All Pull Requests created by **Jules Bot** (Google Labs) are automatically configured for **auto-merge** after passing required safety checks.

**Human Review:** OPTIONAL (per user directive)  
**Merge Method:** Squash and merge  
**Branch Cleanup:** Automatic deletion after merge

---

## Rationale

Jules Bot operates under strict task definitions with comprehensive specifications. Tasks delegated to Jules include:
- Complete implementation requirements
- Test validation criteria
- Documentation standards
- Success criteria

**User Directive:** "They should be auto merged!" (2025-11-06)

This follows the **H0M (Human-Orchestrated Model)** protocol where the user controls all critical decisions, including merge policies.

---

## Safety Gates

All Jules PRs must pass these gates before auto-merge executes:

### 1. ✅ Author Verification
- PR must be authored by Jules Bot (`google-labs-jules[bot]`)
- GitHub Actions verifies author identity

### 2. ✅ All Checks Pass
- Unit tests
- Integration tests
- Linting validation
- Build verification

### 3. ✅ No Merge Conflicts
- Clean merge to target branch (main)
- No conflicting changes

### 4. ✅ Branch Status
- Up to date with base branch
- All commits signed off

---

## Workflow Implementation

**File:** `.github/workflows/jules-auto-merge.yml`

### Triggers:
- `pull_request` opened
- `pull_request` synchronize (new commits)
- `pull_request` reopened

### Actions:
1. **Verify Author:** Check if PR is from Jules Bot
2. **Enable Auto-Merge:** Set auto-merge flag with squash method
3. **Add Labels:** `auto-merge`, `jules-bot`
4. **Post Status:** Comment on PR with auto-merge status
5. **Notify Team Bus:** Log to coordination bus

### On Merge Complete:
1. **Notify Issue:** Comment on originating Jules task issue
2. **Log to Team Bus:** Record merge completion with metrics
3. **Clean Up:** Auto-delete feature branch

---

## Example Flow

```mermaid
graph TD
    A[Jules Creates PR] --> B{Author = Jules?}
    B -->|Yes| C[Enable Auto-Merge]
    B -->|No| D[Standard Review Process]
    C --> E[Run CI Checks]
    E --> F{All Checks Pass?}
    F -->|Yes| G[Auto-Merge to Main]
    F -->|No| H[Wait for Fixes]
    H --> E
    G --> I[Delete Branch]
    I --> J[Notify Team Bus]
```

---

## Manual Override

If auto-merge needs to be disabled for a specific Jules PR:

```bash
# Disable auto-merge for PR #123
gh pr merge 123 --disable-auto -R A-iCan/AiCan_2.0

# Or via label
gh pr edit 123 --remove-label "auto-merge" -R A-iCan/AiCan_2.0
```

---

## Monitoring

### Check Auto-Merge Status:
```bash
# List all Jules PRs with auto-merge enabled
gh pr list -R A-iCan/AiCan_2.0 \
  --author app/google-labs-jules \
  --label "auto-merge" \
  --state open
```

### View Merge History:
```bash
# Recent Jules merges
gh pr list -R A-iCan/AiCan_2.0 \
  --author app/google-labs-jules \
  --state merged \
  --limit 10
```

### Team Bus Logs:
Check `bus/message_bus.jsonl` for:
- `AUTO_MERGE_ENABLED` events
- `JULES_PR_MERGED` completions

---

## Security Considerations

### Protected Branches
Main branch protection rules still apply:
- Status checks required
- No force push
- Linear history (squash merge)

### Token Permissions
GitHub Actions uses `GITHUB_TOKEN` with scoped permissions:
- `contents: write` (for merge)
- `pull-requests: write` (for auto-merge flag)

### Audit Trail
All auto-merge events logged to:
1. GitHub PR comments
2. Team Bus (`bus/message_bus.jsonl`)
3. GitHub Actions workflow logs

---

## Rollback Procedure

If an auto-merged PR causes issues:

```bash
# 1. Identify the problematic merge
gh pr list -R A-iCan/AiCan_2.0 --author app/google-labs-jules --state merged --limit 5

# 2. Create revert PR
gh pr create \
  --title "Revert: [Original PR Title]" \
  --body "Reverting PR #XXX due to [reason]" \
  --base main

# 3. If critical, disable auto-merge temporarily
gh workflow disable jules-auto-merge.yml -R A-iCan/AiCan_2.0
```

---

## Exceptions

Auto-merge does **NOT** apply to:
- PRs touching security-critical files (if configured)
- PRs modifying CI/CD workflows
- PRs with explicit `no-auto-merge` label

To add exceptions, update `.github/workflows/jules-auto-merge.yml`:

```yaml
if: |
  contains(github.event.pull_request.user.login, 'jules') &&
  !contains(github.event.pull_request.labels.*.name, 'no-auto-merge') &&
  !contains(github.event.pull_request.changed_files, 'secrets')
```

---

## Related Documentation

- **Jules Task Creation:** `docs/JULES_DELEGATION_GUIDE.md`
- **Jules Capacity Management:** SOP v24.1 § 8 (Max 60 concurrent sessions)
- **Team Bus Coordination:** `.claude/bus.md`
- **H0M Protocol:** `.aicanrules/agent_guidance.md`

---

## Compliance

**SOP v24.1 Compliance:**
- ✅ **H0M Protocol:** User controls critical decisions (merge policy)
- ✅ **Transparency:** All actions logged to Team Bus
- ✅ **Safety Gates:** Automated checks before merge
- ✅ **Audit Trail:** Full history in GitHub + Team Bus
- ✅ **Governance:** 10% human expertise applied to exceptions

**Framework Alignment:**
- **NNP (No Null Pointers):** Explicit author verification
- **F2S2 (Fast Feedback, Safe Systems):** Automated checks provide fast feedback
- **AiDSM (AI-Driven Scientific Method):** Evidence-based merge decisions

---

## Metrics

Track auto-merge effectiveness:

```bash
# Total Jules PRs auto-merged (last 30 days)
gh pr list -R A-iCan/AiCan_2.0 \
  --author app/google-labs-jules \
  --state merged \
  --json createdAt,mergedAt,title \
  --jq 'length'

# Average time from PR open to merge
# (indicates check efficiency)
```

**Target Metrics:**
- **Auto-merge success rate:** >95%
- **Time to merge:** <2 hours (after checks complete)
- **Revert rate:** <5% (indicates quality)

---

**Authority:** User directive (2025-11-06)  
**Implementation:** Cursor 1 (correlation: cursor-1-auto-merge-directive-1762422420)  
**Status:** ACTIVE - All Jules PRs now auto-merge after passing checks

