# Branch Protection & Merge Queue Configuration

## Required Settings for Main/Master Branch

### Branch Protection Rules

1. **Require Pull Request Reviews**
   - Required approvals: 1
   - Dismiss stale reviews: Enabled
   - Require review from CODEOWNERS: Enabled

2. **Require Status Checks**
   - Require branches to be up to date before merging: Enabled
   - Required status checks:
     - `ci / test (3.10)`
     - `ci / test (3.11)`
     - `ci / lint`
     - `ci / pre-commit`
     - `codeql / analyze (python)`
     - `codeql / analyze (javascript)`

3. **Require Conversation Resolution**
   - All conversations must be resolved before merging: Enabled

4. **Require Signed Commits**
   - Require signed commits: Enabled (recommended)

5. **Require Linear History**
   - Require linear history: Enabled
   - Use squash merge only

6. **Merge Queue**
   - Enable merge queue: **Enabled**
   - Minimum number of check runs: 1
   - Status check timeout: 60 minutes
   - Only merge non-failing pull requests: Enabled

### Rulesets (New GitHub Feature)

Create a ruleset with the following settings:

```yaml
name: "Main Branch Protection"
target: main, master
enforcement: active

rules:
  - require_pull_request:
      required_approving_review_count: 1
      dismiss_stale_reviews_on_push: true
      require_code_owner_review: true
      require_last_push_approval: true

  - require_status_checks:
      strict_branch_policy: true
      checks:
        - context: "ci / test (3.10)"
        - context: "ci / test (3.11)"
        - context: "ci / lint"
        - context: "codeql / analyze (python)"

  - require_merge_queue: true

  - block_force_pushes: true

  - require_linear_history: true

  - require_signatures: true
```

## Merge Queue Configuration

### How It Works

1. PR passes all required checks
2. Developer enables auto-merge
3. PR enters merge queue
4. Queue creates a temporary `merge_group` branch
5. CI runs against merge group (validates merged state)
6. If checks pass, PR is automatically merged
7. If checks fail, PR is removed from queue

### Benefits

- Prevents "merge train" issues
- Ensures merged code always passes CI
- Handles concurrent merges safely
- Reduces manual merge overhead

### Developer Workflow

```bash
# 1. Create PR
gh pr create --title "feat: add feature" --body "..."

# 2. Wait for checks to pass
# 3. Enable auto-merge
gh pr merge --auto --squash

# 4. PR enters merge queue automatically
# 5. Merged when queue processes it
```

## Secret Scanning Configuration

### Push Protection

- **Enabled**: Yes
- **Scope**: All branches
- **Action**: Block pushes containing secrets

### Bypass Protocol

If a false positive is detected:

1. Developer documents why it's safe (in bypass message)
2. Security team reviews bypass log
3. Update `.gitignore` or secret patterns if needed

### Supported Secret Types

- GitHub tokens
- AWS credentials
- Google Cloud credentials
- Azure credentials
- Private SSH keys
- API keys from 200+ services

## CODEOWNERS Configuration

See `.github/CODEOWNERS` for current ownership rules.

Key principles:
- Repository owner must approve all changes
- Agent code requires specialized review
- Workflow changes require infrastructure review

## Enforcement

- **Branch protection**: Enforced by GitHub
- **Status checks**: Required in branch settings
- **CODEOWNERS**: Required reviews automatically requested
- **Secret scanning**: Blocks pushes at git level

## References

- [GitHub Merge Queue Docs](https://docs.github.com/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/using-a-merge-queue)
- [Branch Protection Rules](https://docs.github.com/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [Secret Scanning](https://docs.github.com/code-security/secret-scanning/about-secret-scanning)
