# Branch Strategy & Critical Files Guard

## Problem: Branch Fragmentation

**Issue:** Critical monetization and scientific gate infrastructure was created on feature branches (`cursor/improve-offerslotengine`) but never merged to `main`. This causes:

- Scripts missing on new branches
- Daily automation failures
- Inconsistent development environment
- Wasted debugging time

## Solution: Critical Files Guard

### 1. Automated Validation

**Script:** `scripts/validate_critical_files.py`

Validates that all critical infrastructure exists on current branch:

```bash
# Check current branch
python3 scripts/validate_critical_files.py

# Check specific branch
python3 scripts/validate_critical_files.py --branch main

# Get fix suggestions
python3 scripts/validate_critical_files.py --fix
```

**CI Integration:** `.github/workflows/validate-critical-files.yml`

- Runs on every PR
- Blocks merge to main if critical files missing
- Comments on PR with fix suggestions

### 2. Pre-Branch Creation Guard

**Script:** `scripts/pre_branch_check.sh`

Run before creating new branches:

```bash
./scripts/pre_branch_check.sh
```

**What it checks:**
- Current branch is up to date with main
- All critical files present
- Safe to create new branch

### 3. Critical Files Manifest

Files that **MUST** exist on `main` and all active branches:

#### Monetization Infrastructure
- `scripts/monetization_autopilot.py` - Daily orchestration
- `scripts/monetization_sprint.py` - Experiment planning
- `scripts/monetization_log_aggregator.py` - Revenue scoreboard
- `scripts/log_experiment_result.py` - Execution logging
- `scripts/measure_monetization_experiments.py` - Metrics collection

#### Scientific Gate Infrastructure
- `scripts/offline_scientific_gate.py` - Local CI replacement
- `scripts/scientific_pruner.py` - Automated PR evaluation
- `scripts/kio_scoring.py` - NNP-based scoring
- `.github/workflows/aican-scientific-gate.yml` - CI gate
- `.github/workflows/scientific-pruner.yml` - Scheduled pruner

#### MergeProof Infrastructure
- `scripts/mergeproof_monetization_gate.py` - Experiment guardrails
- `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml` - Experiment config

#### Automation
- `scripts/run_daily_systems.sh` - Daily automation entrypoint

## Workflow Rules

### ✅ DO

1. **Merge infrastructure work to main immediately**
   ```bash
   git checkout main
   git merge feature-branch
   git push origin main
   ```

2. **Run pre-branch check before creating branches**
   ```bash
   ./scripts/pre_branch_check.sh
   git checkout -b new-feature
   ```

3. **Validate after merging**
   ```bash
   python3 scripts/validate_critical_files.py
   ```

### ❌ DON'T

1. **Don't leave infrastructure on feature branches**
   - Infrastructure belongs on main
   - Feature branches should only have feature code

2. **Don't create branches without checking**
   - Always run `pre_branch_check.sh` first
   - Ensures you have latest critical files

3. **Don't ignore CI failures**
   - If critical files guard fails, fix it immediately
   - Don't merge PRs with missing infrastructure

## Recovery Procedure

If you discover missing critical files:

1. **Identify source branch:**
   ```bash
   python3 scripts/validate_critical_files.py --fix
   ```

2. **Merge to main:**
   ```bash
   git checkout main
   git merge source-branch
   git push origin main
   ```

3. **Verify:**
   ```bash
   python3 scripts/validate_critical_files.py
   ```

4. **Update your branch:**
   ```bash
   git checkout your-branch
   git merge main
   ```

## CI Integration

The `validate-critical-files.yml` workflow:

- **On PRs:** Warns if files missing, suggests fix
- **On main push:** **FAILS** if critical files missing (P0)
- **On dispatch:** Manual validation trigger

This ensures main **always** has critical infrastructure.

## Prevention Checklist

Before creating a new branch:
- [ ] Run `./scripts/pre_branch_check.sh`
- [ ] Ensure main is up to date
- [ ] Verify critical files present

Before merging infrastructure work:
- [ ] Run `python3 scripts/validate_critical_files.py`
- [ ] Ensure all critical files included
- [ ] Merge to main (not feature branch)

After merging to main:
- [ ] CI validates critical files
- [ ] Verify validation passes
- [ ] Update dependent branches

## Monitoring

Check branch health regularly:

```bash
# Check all branches
for branch in $(git branch -a | grep -v HEAD); do
    echo "Checking $branch..."
    git checkout "$branch" 2>/dev/null || continue
    python3 scripts/validate_critical_files.py || echo "❌ $branch missing files"
done
```

## Related Files

- `scripts/validate_critical_files.py` - Validation script
- `.github/workflows/validate-critical-files.yml` - CI guard
- `scripts/pre_branch_check.sh` - Pre-branch guard
- This document - Strategy and procedures

