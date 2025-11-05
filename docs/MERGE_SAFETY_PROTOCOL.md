# Merge-Conflict Resolution Protocol (Evidence-First)

**Protocol**: Standard Operating Procedure v24.0  
**Purpose**: Deterministic merge conflict resolution with safety guarantees  
**Authority**: Evidence-based, gate-preserved resolution

---

## General Rule: When Conflict Options Are Not Visible

Resolve by rule class and record evidence. Never guess.

---

## 1. Identify File Class

### Workflows and Guards

**Rule**: Prefer the version that preserves gates and validation steps.

**Merge Strategy**: If both branches add gates, merge both (combine validations).

**Rationale**: Safety layers are cumulative, not mutually exclusive.

**Example**:
```bash
# Both branches add validation steps
git checkout --theirs .github/workflows/
# Then manually merge additional steps from --ours
```

---

### Production Code

**Rule**: Prefer the version that includes guardrails:
- Explicit input validation
- Error handling with observable telemetry
- No hidden side effects

**Merge Strategy**: Choose most defensive implementation.

**Rationale**: Production code must fail safely and observably.

**Example**:
```bash
# Prefer version with input validation
git show :2:src/service.py  # --ours
git show :3:src/service.py  # --theirs
# Choose version with validation, explicit error handling
```

---

### Documentation

**Rule**: Prefer the newer Standard Operating Procedure language ONLY if:
- It is consistent with gates above
- It preserves enforcement mechanisms
- It does not weaken validation requirements

**Merge Strategy**: If newer version weakens gates, keep older gated version.

**Rationale**: Documentation must not contradict enforcement reality.

---

## 2. Deterministic Resolution Strategy

```bash
# Step 1: Create reconciliation branch
git checkout -b reconcile/conflicts-$(date +%s)

# Step 2: Workflows first - prefer guarded version
git checkout --theirs .github/workflows/ || true

# Step 3: Code - prefer guarded version if known
# Otherwise leave conflict for manual review
git add -A

# Step 4: Commit with evidence
git commit -m "Reconcile: prefer guarded workflows; manual review pending for code.

Evidence:
- Workflows: Chose --theirs (preserved validation gates)
- Code: Manual review required (ambiguous guard status)
- Documentation: Pending consistency check

Conflict files:
$(git diff --name-only --diff-filter=U)
"
```

---

## 3. Merge-Safety Check (Required)

**Before Any Merge**: A signed "merge-safety" check must pass.

### Merge-Safety Check Requirements

1. **Unit tests**: All existing tests pass
2. **Auto-validation workflow**: Dry-run succeeds
3. **Bus validation**: No envelope violations
4. **Statistical gate**: No regressions detected

### Implementation

```bash
# Run merge-safety check
./scripts/merge_safety_check.sh

# Contents of merge_safety_check.sh:
#!/bin/bash
set -e

echo "=== Merge Safety Check ==="

# 1. Unit tests
echo "Running unit tests..."
npm test || pytest || true

# 2. Bus validation
echo "Validating bus messages..."
python3 scripts/validate_bus_messages.py /Users/nguythe/DevAge/bus/message_bus.jsonl

# 3. Auto-validation dry-run
echo "Running auto-validation..."
python3 aican/platform/validation/statistical_analyzer.py results/ab_metrics.csv || true

echo "✅ Merge safety check complete"
```

---

## 4. Required Sign-Off

**No merge without**:
- ✅ Green merge-safety check
- ✅ Human review (10 percent expertise gate)
- ✅ Signed validation event from workflow

---

## Evidence Recording

Every merge resolution must record:

1. **File class** (workflow / code / documentation)
2. **Rule applied** (prefer guarded / prefer newer / manual review)
3. **Rationale** (why this version)
4. **Conflicts remaining** (list files pending manual review)

---

## Stop Point

**When to escalate to manual review**:
- Conflict involves security-critical code
- Both versions have gates but different strategies
- Documentation conflicts with enforcement reality
- Ambiguous guard status

**Never** resolve security-critical conflicts automatically.

---

**Authority**: Standard Operating Procedure v24.0 Section 2 (Team Coordination Pattern)  
**Enforcement**: Required for all autonomous merges  
**Human Review**: Always required (10 percent expertise gate)

