# Enable Auto-Merge for P0 Infrastructure PRs

## Quick Start

```bash
# 1. Authenticate GitHub CLI (if not already done)
gh auth login

# 2. Run the auto-merge script
bash scripts/enable_automerge_p0_infra.sh
```

## Manual Commands (Alternative)

If you prefer to enable auto-merge manually:

```bash
REPO="A-iCan/AiCan_2.0"

# PR #589: CG Relay Shim (enables CG automation)
gh pr merge 589 --repo $REPO --auto --squash --delete-branch
gh pr edit 589 --repo $REPO --add-label "auto-merge-enabled" "infrastructure-p0"

# PR #587: Task Router (cost-optimized routing)
gh pr merge 587 --repo $REPO --auto --squash --delete-branch
gh pr edit 587 --repo $REPO --add-label "auto-merge-enabled" "infrastructure-p0"

# PR #590: BSX Routes (extends task router)
gh pr merge 590 --repo $REPO --auto --squash --delete-branch
gh pr edit 590 --repo $REPO --add-label "auto-merge-enabled" "infrastructure-p0"

# PR #588: Playbook (documentation)
gh pr merge 588 --repo $REPO --auto --squash --delete-branch
gh pr edit 588 --repo $REPO --add-label "auto-merge-enabled" "infrastructure-p0"
```

## Merge Sequence

**Recommended order:**
1. **#589** (CG Relay Shim) - Enables CG automation
2. **#587** (Task Router) - Requires relay to be active
3. **#590** (BSX Routes) - Extends task router
4. **#588** (Playbook) - Documentation (can merge anytime)

## Verification

Check auto-merge status:
```bash
for pr in 589 587 590 588; do
    echo "PR #$pr:"
    gh pr view $pr --repo A-iCan/AiCan_2.0 --json autoMergeRequest -q '.autoMergeRequest.enabledAt // "not enabled"'
done
```

## Troubleshooting

**If auto-merge fails:**
- PRs may need all checks to pass first
- Some PRs may require manual approval
- Check: `gh pr checks <PR_NUMBER> --repo A-iCan/AiCan_2.0`

**If GitHub CLI not authenticated:**
```bash
# Option 1: Interactive login
gh auth login

# Option 2: Use token
export GH_TOKEN=your_github_token
```

---

**Status:** Ready to execute  
**Authority:** User directive (H0M protocol)  
**SOP Compliance:** v25.0

