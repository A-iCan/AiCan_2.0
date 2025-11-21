# CI-DOWN Protocol

**Date:** 2025-11-21  
**Status:** ACTIVE  
**Authority:** SOP v25.2 § CI-DOWN Safety Protocol  
**Trigger:** GitHub Actions disabled at org level

---

## Purpose

When GitHub Actions is disabled, enforce **mandatory offline gates** to prevent silent regressions and unverified merges.

---

## Protocol

### Before ANY Merge to `main` (or Protected Branches)

**MANDATORY STEP 1: Run Offline Gate**
```bash
bash scripts/check-readiness.sh
```

**If gate fails:**
- ❌ **DO NOT MERGE**
- Fix issues or revert changes
- Re-run gate until passing

**If gate passes:**
- ✅ Proceed to merge
- Log merge in Team Bus

---

### Exception Handling

**If you MUST merge without clean gate run:**

1. **Create exception status file:**
   - Location: `bus/STATUS_CI_DOWN_<date>_<desc>.md`
   - Template: See below

2. **Document exception:**
   - Date, author, branch
   - Reason for bypass
   - Mitigation plan

3. **Post to Team Bus:**
   - Include exception file reference
   - Alert team to follow-up needed

---

## Exception Status Template

```markdown
# STATUS – CI-DOWN Exception

- **Date:** YYYY-MM-DD
- **Author:** <initials>
- **Branch:** <branch-name>
- **Reason:** <why offline gate could not be run or had to be bypassed>
- **Mitigation:** <follow-up tests, manual checks>
- **Risk Assessment:** <P0/P1/P2>
- **Follow-up Required:** <yes/no, what actions>
```

---

## Pre-Push Hook (Recommended)

**Install local pre-push hook:**

```bash
# .git/hooks/pre-push (chmod +x)
#!/usr/bin/env bash

echo "[pre-push] Running offline readiness gate..."

bash scripts/check-readiness.sh

status=$?

if [ "$status" -ne 0 ]; then
  echo "[pre-push] ❌ Offline gate failed (status=$status). Aborting push."
  exit $status
fi

echo "[pre-push] ✅ Offline gate passed."
```

**Installation:**
```bash
cp devtools/sample-pre-push.sh .git/hooks/pre-push
chmod +x .git/hooks/pre-push
```

---

## Integration Points

**Offline Gate Scripts:**
- `scripts/check-readiness.sh` (main gate)
- `scripts/offline_scientific_gate.py` (scientific validation)
- `scripts/enforce_citation.py` (citation invariants)

**CI Gate (when Actions enabled):**
- `.github/workflows/aican-scientific-gate.yml`
- Runs automatically on PRs
- Blocks merges if checks fail

---

## When Actions Returns

**Transition Protocol:**

1. Verify Actions enabled
2. Run offline gate one final time
3. Merge PR that enables CI checks
4. Update branch protection to require Scientific Gate
5. Archive CI-DOWN exception files

---

**Status:** ACTIVE — Protocol enforced, pre-push hook available

