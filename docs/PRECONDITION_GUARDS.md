# Precondition Guards: Preventing Hallucinations Across Sessions

**Status**: Operational
**Version**: 1.0.0
**Last Updated**: 2025-11-15

---

## Overview

This document specifies mandatory precondition checks that **MUST** be verified before ANY operation that modifies the repository. These guards prevent hallucinations where agents assume state without verification.

**Key Principle**: *Never assume. Always verify.*

---

## Guard 1: Repository Identity (MANDATORY)

**Purpose**: Ensure all operations occur in the correct repository.

**Check**:
```bash
GIT_REMOTE=$(git remote get-url origin)
if [ "$GIT_REMOTE" != "https://github.com/A-iCan/AiCan_2.0.git" ]; then
  echo "❌ ABORT: Wrong repository. Expected A-iCan/AiCan_2.0"
  exit 1
fi
```

**Why**: Prevents operations on wrong forks or test repos.

**Failure Mode**: ABORT - Never proceed.

**History**: This prevented operations on wrong repo during cross-session hand-offs.

---

## Guard 2: Working Directory Match (MANDATORY)

**Purpose**: Ensure commands execute in AiCan_2.0 directory, not elsewhere.

**Check**:
```bash
if ! pwd | grep -q "AiCan_2.0"; then
  echo "❌ ABORT: Wrong working directory"
  echo "   Current: $(pwd)"
  echo "   Required: <something>/AiCan_2.0"
  exit 1
fi
```

**Why**: Prevents accidental operations in /var/tmp or other locations.

**Failure Mode**: ABORT - Never proceed.

---

## Guard 3: Branch Existence (MANDATORY before git operations)

**Purpose**: Verify branch exists before attempting to push/merge/checkout.

**Check**:
```bash
BRANCH_NAME="$1"
if ! git rev-parse --verify "$BRANCH_NAME" >/dev/null 2>&1; then
  echo "❌ ABORT: Branch does not exist: $BRANCH_NAME"
  echo ""
  echo "Available local branches:"
  git branch | head -10
  exit 1
fi
```

**Why**: Prevents "src refspec does not match any" errors that cascade into failed PR attempts.

**Failure Mode**: ABORT - Never proceed.

**Real Example**:
- Shell 187209 attempted to push `claude/assess-repo-design-str-011CV3h7RPxY67TQPisbTXmr`
- Guard would have caught: "Branch does not exist locally"
- PR attempt never would have been made

---

## Guard 4: CI Pipeline Status (MANDATORY before merge)

**Purpose**: Verify all required checks pass before merging to main.

**Check**:
```bash
PR_NUMBER="$1"
gh pr checks "$PR_NUMBER" --required || {
  echo "❌ ABORT: Required checks failing on PR #$PR_NUMBER"
  exit 1
}
```

**Why**: Prevents merging code that fails tests/linting.

**Failure Mode**: ABORT - Never proceed.

---

## Guard 5: Idempotency Key Presence (MANDATORY for DIRECTIVE)

**Purpose**: Prevent duplicate execution of critical operations.

**Check**:
```yaml
# In any DIRECTIVE message:
if [ -z "$IDEMPOTENCY_KEY" ]; then
  echo "❌ REJECT: DIRECTIVE missing idempotency_key"
  exit 1
fi
```

**Why**: Ensures same operation never runs twice (prevents double-deployments).

**Failure Mode**: REJECT - Message refused.

**Example**: PR #2048 deployed. If same DIRECTIVE sent again, idempotency key would skip re-deployment.

---

## Guard 6: Message Schema Validation (MANDATORY for Bus v3)

**Purpose**: Ensure all coordination messages conform to Bus v3 schema.

**Check**:
```bash
python3 -c "
from src.coordination.schema import BusV3Validator
msg = json.load(sys.stdin)
is_valid, error = BusV3Validator.validate(msg)
if not is_valid:
  print(f'❌ REJECT: {error}')
  sys.exit(1)
"
```

**Why**: Prevents messages with missing fields, wrong types, or invalid priorities from being accepted.

**Failure Mode**: REJECT - Message refused.

---

## Guard 7: Evidence Requirement (MANDATORY for P0/P1 STATUS)

**Purpose**: Prevent status claims without supporting evidence.

**Check**:
```bash
if [ "$PRIORITY" = "P0" ] || [ "$PRIORITY" = "P1" ]; then
  if [ ${#POINTERS[@]} -eq 0 ] || [ -z "$DETAILS" ]; then
    echo "❌ REJECT: P0/P1 STATUS missing evidence (pointers/details)"
    exit 1
  fi
fi
```

**Why**: Catches false success claims. P0 alerts MUST have pointers to evidence.

**Failure Mode**: REJECT - Message refused.

**Real Example**:
- Earlier claims of "100% operational" with no pointers would be rejected
- Forces: "Here's the link to the passing test run" or "Here's the metrics dashboard"

---

## Guard 8: Precondition Chain Validation (MANDATORY before DIRECTIVE execution)

**Purpose**: Verify all stated preconditions pass before executing directive.

**Check**:
```bash
for precond in "${PRECONDITIONS[@]}"; do
  if ! eval "$precond"; then
    echo "❌ ABORT: Precondition failed: $precond"
    exit 1
  fi
done
```

**Why**: Fail-fast pattern. If "branch must exist" fails, stop immediately.

**Failure Mode**: ABORT - Directive rejected.

**Real Example**:
- Directive: "Merge feature/agent-runner to main"
- Precondition 1: `git rev-parse --verify feature/agent-runner` ✅ PASS
- Precondition 2: `gh run list ... status:success` ❌ FAIL
- Result: ABORT - Don't merge until CI passes

---

## Cross-Session Hallucination Prevention

### Pattern: Agent A → Assumption → Agent B → Failure

**What happened in shell 187209:**

1. ❌ **Agent assumed**: Branch `claude/assess-repo-design-str-011CV3h7RPxY67TQPisbTXmr` exists
2. ❌ **No guard**: Attempted push without verification
3. ❌ **Result**: Push failed, PR attempt made anyway, PR creation failed
4. ❌ **Cascading failure**: Three error messages instead of one clear "branch doesn't exist"

**With guards applied:**

1. ✅ **Guard 3 triggered**: "Branch does not exist: claude/assess-repo-design-str-011CV3h7RPxY67TQPisbTXmr"
2. ✅ **Early exit**: Script stops immediately, clear error message
3. ✅ **No cascade**: Wasted API calls to GitHub never made

---

## Implementation Checklist

Before any operation, verify:

- [ ] Guard 1: Repository is `A-iCan/AiCan_2.0`
- [ ] Guard 2: Working directory contains `AiCan_2.0`
- [ ] Guard 3: Branch exists (if git operation)
- [ ] Guard 4: CI passing (if merging)
- [ ] Guard 5: Idempotency key present (if DIRECTIVE)
- [ ] Guard 6: Message validates against schema (if Bus v3)
- [ ] Guard 7: Evidence present (if P0/P1 STATUS)
- [ ] Guard 8: All preconditions pass (if DIRECTIVE)

---

## Testing Guards

### Unit Test Pattern

```bash
# Test Guard 3: Branch Existence
test_guard_branch_exists() {
  local BRANCH="nonexistent-branch-xyz"
  if git rev-parse --verify "$BRANCH" >/dev/null 2>&1; then
    echo "❌ FAIL: Guard allowed non-existent branch"
    return 1
  fi
  echo "✅ PASS: Guard rejected non-existent branch"
  return 0
}

# Run all guard tests
for guard in test_guard_*; do
  if ! $guard; then
    echo "❌ Guard test failed: $guard"
    exit 1
  fi
done
```

---

## Recovery Protocol: When a Guard Fails

**IF** a guard fails:

1. **STOP** - Do not proceed with operation
2. **REPORT** - Post STATUS message with error and guard name
3. **ESCALATE** - If P0/P1, notify human immediately
4. **FIX** - Address root cause (create branch, fix CI, etc)
5. **RETRY** - Re-run with preconditions verified

**Example**:
```bash
if ! git rev-parse --verify "$BRANCH"; then
  # Guard failed
  gh issue comment 525 --body "
  ❌ Guard 3 (Branch Existence) failed

  Attempted: Push branch 'feature/xyz'
  Error: Branch does not exist locally

  Required actions:
  1. Create branch locally
  2. Push to origin
  3. Retry
  "
  exit 1
fi
```

---

## Notes for Next Session

1. **Guards are stateless**: They don't require external state, just command-line checks
2. **Guards are idempotent**: Running them multiple times produces same result
3. **Guards prevent cascade failures**: One check stops the whole operation
4. **Guards document assumptions**: Each guard makes explicit what was implicit

---

## Related

- `src/coordination/schema.ts` - Bus v3 validator (Guard 6)
- `DevAge/promotion_checklist.md` - Pre-promotion guards
- `docs/PLATFORM_MODEL.md` - Architecture that uses these guards

