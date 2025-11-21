# Quick Fix Guide: Missing Critical Files

## If you see "Missing Critical Files" error:

### 1. Check what's missing
```bash
python3 scripts/validate_critical_files.py --fix
```

### 2. Merge the source branch to main
```bash
git checkout main
git merge cursor/improve-offerslotengine  # (or whatever branch has the files)
git push origin main
```

### 3. Update your branch
```bash
git checkout your-branch
git merge main
```

### 4. Verify
```bash
python3 scripts/validate_critical_files.py
```

## Before creating new branches:

```bash
./scripts/pre_branch_check.sh
```

This ensures you have all critical files before branching.

## Prevention:

- Always merge infrastructure work to main immediately
- Run `pre_branch_check.sh` before creating branches
- CI will block merges if critical files missing

