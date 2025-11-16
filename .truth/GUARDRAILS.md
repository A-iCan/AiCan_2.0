# Anti-Hallucination Guardrails for AiCan Development

**Version:** 2.0
**Last Updated:** 2025-11-16
**Status:** ACTIVE - Mandatory for all claims about system state

---

## Table of Contents

1. [Introduction](#introduction)
2. [The Problem: Why Guardrails Are Needed](#the-problem)
3. [Mandatory Guardrails](#mandatory-guardrails)
4. [Implementation](#implementation)
5. [Usage Examples](#usage-examples)
6. [Enforcement](#enforcement)

---

## Introduction

This document defines mandatory guardrails to prevent false claims about system state.
These guardrails were developed in response to recurring hallucination patterns where
agents made confident claims that were later proven false by direct execution testing.

**Core Principle:**
> **No claim without execution evidence.**

All assertions about system state must be backed by:
1. Actual command execution (not simulated or assumed)
2. Captured stdout/stderr output
3. Exit code verification
4. Environment fingerprinting (git branch, commit, working directory)
5. Timestamp of observation

---

## The Problem

### Historical Pattern

**Date:** 2025-11-16
**Incident:** Conflicting claims about `aican.domain.models` existence

**What happened:**
- Claim A: "Domain models don't exist" (user report from CC async)
- Claim B: "Domain models DO exist and work" (truth probe verification)

**Root cause:**
- Environment divergence (different git branches/commits)
- Temporal desynchronization (claims based on stale information)
- Lack of environment fingerprinting (no context about which environment was tested)
- No systematic reconciliation when claims conflicted

**Impact:**
- Wasted time debugging non-existent issues
- Architectural decisions based on false assumptions
- Team coordination failures
- Confidence erosion in system reports

**See:** `.truth/ROOT_CAUSE_ANALYSIS.md` for full forensics

---

## Mandatory Guardrails

### Guardrail 1: Environment Fingerprinting

**Rule:** Every truth claim MUST include environment metadata.

**Required fields:**
```json
{
  "observation_timestamp": "2025-11-16T10:04:31+00:00",
  "environment": {
    "git_branch": "claude/truth-seeking-protocol-...",
    "git_commit_sha": "f19b37973",
    "git_status": "clean",  // or list of uncommitted files
    "working_directory": "/home/user/AiCan_2.0",
    "python_version": "3.11.x",
    "python_path": ["/home/user/AiCan_2.0", ...],
    "platform": "linux-4.4.0",
    "user": "root"
  }
}
```

**Why:** Without environment context, we can't determine if conflicting claims are about
different realities or measurement errors.

**Implementation:** Use `truth_probe_v2.sh` which auto-captures all environment data.

---

### Guardrail 2: Functional Testing (Not Just Imports)

**Rule:** Don't just test structure, test behavior.

**❌ WEAK - Only tests structure:**
```python
from aican.domain.models import LeadRecord
print("✅ Domain models exist")
```

**✅ STRONG - Tests behavior:**
```python
from aican.domain.models import new_lead
lead = new_lead(email="test@example.com", name="Test")
assert lead.email == "test@example.com"
assert lead.id is not None
assert len(lead.id) == 36  # UUID format
print(f"✅ Domain models functional: created lead {lead.id}")
```

**Why:** Files can exist but be broken. Code can import but not execute. Always test
actual functionality with real data.

**Checklist for functional tests:**
- ✅ Instantiation (can create objects)
- ✅ Method calls (can execute methods)
- ✅ Data validation (rejects invalid input)
- ✅ State changes (updates work correctly)
- ✅ Serialization (can save/load data)

---

### Guardrail 3: Evidence Chain

**Rule:** Capture command + output + exit code for every claim.

**Format:**
```json
{
  "claim": "Domain models are functional",
  "evidence": {
    "command": "python3 -c 'from aican.domain.models import new_lead; lead = new_lead(...); print(lead.id)'",
    "exit_code": 0,
    "stdout": "a1b2c3d4-...",
    "stderr": "",
    "timestamp": "2025-11-16T10:04:31+00:00"
  }
}
```

**Why:** Claims without evidence can't be verified or debugged. Evidence allows
reproduction and forensic analysis.

**Implementation:** All `run_check()` calls in truth probe automatically capture
full evidence chain.

---

### Guardrail 4: Multi-Context Verification

**Rule:** Test the same claim in multiple contexts to detect environment-specific issues.

**Contexts to test:**
1. **Direct Python:** `python3 -c "import module"`
2. **From different directory:** `cd /tmp && python3 -c "import sys; sys.path.insert(0, '/project'); import module"`
3. **Fresh interpreter:** `python3 -I -c "import module"`  # Ignores user site-packages
4. **After cache clear:** `rm -rf __pycache__ && python3 -c "import module"`

**Why:** A test passing in one context but failing in another reveals environment
dependencies that will cause production issues.

**Implementation:** Truth probe v2 includes cross-directory import tests.

---

### Guardrail 5: Cache Invalidation

**Rule:** Clear Python bytecode cache before critical verification tests.

**Commands:**
```bash
# Clear all __pycache__ directories
find aican -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true

# Clear all .pyc files
find aican -type f -name '*.pyc' -delete 2>/dev/null || true
```

**When to use:**
- Before running truth probe
- After git checkout/pull
- When debugging import issues
- Before making "system is operational" claims

**Why:** Stale bytecode can:
- Make deleted modules still importable
- Hide new modules that were just added
- Cause mysterious "works on my machine" issues

**Implementation:** `truth_probe_v2.sh --clean-cache`

---

### Guardrail 6: Temporal Tracking

**Rule:** Track truth over time to detect state changes.

**Format:**
```bash
# Truth snapshots include timestamp in filename:
.truth/truth_snapshot_2025-11-16T10:04:31+00:00.json
.truth/truth_snapshot_2025-11-16T12:30:00+00:00.json

# Diff snapshots to see what changed:
python3 .truth/truth_reconciliation.py \
  .truth/truth_snapshot_2025-11-16T10:04:31+00:00.json \
  .truth/truth_snapshot_2025-11-16T12:30:00+00:00.json
```

**Why:** "Domain models don't exist" can be true at T=0 and false at T=1. Temporal
tracking shows when state changed and what caused the change.

**Implementation:** Truth probe v2 auto-includes timestamp in all outputs.

---

### Guardrail 7: Automated Conflict Resolution

**Rule:** When claims conflict, auto-trigger investigation.

**Process:**
```
1. Detect conflict: Claim A says "PASS", Claim B says "FAIL"
2. Auto-run truth_reconciliation.py
3. Generate hypotheses (git branch difference, temporal change, etc.)
4. Test top hypothesis
5. Report findings
```

**Example output:**
```
CONFLICT DETECTED:
  Claim A: "domain_models_import" → PASS (2025-11-16 07:00)
  Claim B: "domain_models_import" → FAIL (2025-11-16 10:00)

TOP HYPOTHESIS [70%]:
  Git commit difference - Claim A at commit abc1234, Claim B at commit def5678
  Domain models were added in commit 8b189a2 at 07:09:29
  Claim A was BEFORE this commit, Claim B was AFTER

RECOMMENDATION:
  Both claims are correct for their respective points in time.
  Update Claim A's context to reflect outdated information.
```

**Implementation:** `.truth/truth_reconciliation.py` (see below)

---

## Implementation

### Tool 1: Enhanced Truth Probe

**File:** `truth_probe_v2.sh`

**Features:**
- ✅ Environment fingerprinting (git, Python, system)
- ✅ Multi-context verification (import from different dirs)
- ✅ Functional testing (not just imports)
- ✅ Cache cleaning (optional)
- ✅ Evidence chain capture (command + output + exit code)
- ✅ Temporal tracking (timestamped snapshots)
- ✅ JSON output for programmatic analysis

**Usage:**
```bash
# Basic run
./truth_probe_v2.sh

# With cache cleaning
./truth_probe_v2.sh --clean-cache

# With verbose output
./truth_probe_v2.sh --verbose

# All options
./truth_probe_v2.sh --clean-cache --verbose
```

**Output:**
- `.truth/truth_snapshot_<timestamp>.json` - Full snapshot
- `.truth/environment_<timestamp>.json` - Environment fingerprint
- `.truth/raw_checks_<timestamp>.jsonl` - Per-check raw data

---

### Tool 2: Truth Reconciliation System

**File:** `.truth/truth_reconciliation.py`

**Features:**
- ✅ Conflict detection (compare two snapshots)
- ✅ Hypothesis generation (why do claims conflict?)
- ✅ Probability ranking (which hypothesis is most likely?)
- ✅ Automated test suggestions
- ✅ Human-readable reports

**Usage:**
```bash
# Compare two truth snapshots
python3 .truth/truth_reconciliation.py \
  .truth/truth_snapshot_2025-11-16T07:00:00+00:00.json \
  .truth/truth_snapshot_2025-11-16T10:00:00+00:00.json
```

**Output:**
```
⚠️  Detected 1 conflict(s)

TRUTH CONFLICT DETECTED
================================================================================
Conflict Type: pass_vs_fail

CLAIM A:
  Assertion: domain_models_import
  Status: FAIL
  Timestamp: 2025-11-16T07:00:00+00:00
  Branch: main
  Commit: abc1234

CLAIM B:
  Assertion: domain_models_import
  Status: PASS
  Timestamp: 2025-11-16T10:00:00+00:00
  Branch: claude/truth-seeking-protocol-...
  Commit: f19b379

HYPOTHESES (ranked by probability):
  1. [60%] Claims made at different git commits: abc1234 vs f19b379
     Type: git_commit_difference
     Test: git show abc1234:aican/domain/ && git show f19b379:aican/domain/

  2. [30%] Claims made 10800s apart - state may have changed
     Type: temporal_state_change
     Test: git log --since='2025-11-16T07:00:00+00:00' --until='2025-11-16T10:00:00+00:00' --oneline

RECOMMENDED ACTION:
  Synchronize git commits. Run 'git pull' to update to latest commit.
  Test command: git show abc1234:aican/domain/ && git show f19b379:aican/domain/
================================================================================
```

---

### Tool 3: Pre-Commit Hook (Optional)

**File:** `.git/hooks/pre-commit`

```bash
#!/usr/bin/env bash
# Run truth probe before commit to ensure no false claims

echo "Running truth probe to verify system state..."
./truth_probe_v2.sh --clean-cache

if [ $? -ne 0 ]; then
  echo "❌ Truth probe failed - commit blocked"
  echo "Fix issues before committing"
  exit 1
fi

echo "✅ Truth probe passed"
exit 0
```

**Why:** Prevents committing code that makes false claims in documentation or comments.

---

## Usage Examples

### Example 1: Verifying a New Feature

**Scenario:** You just implemented domain models and want to verify they work.

**❌ WRONG:**
```bash
# Don't do this:
python3 -c "import aican.domain.models"
git commit -m "feat: Add domain models" # No verification!
```

**✅ CORRECT:**
```bash
# Run truth probe
./truth_probe_v2.sh --clean-cache

# Review results
cat .truth/truth_snapshot_$(ls -t .truth/truth_snapshot_*.json | head -1) | jq '.checks[] | select(.check_name | contains("domain"))'

# Verify all domain checks passed
# Only then commit:
git add aican/domain/ tests/test_domain_models.py
git commit -m "feat: Add domain models with functional verification"
```

---

### Example 2: Debugging a Claim

**Scenario:** Someone says "domain models don't work" but you think they do.

**Process:**
```bash
# 1. Run truth probe to get current state
./truth_probe_v2.sh --verbose > current_state.log

# 2. Ask person for their truth snapshot
# (If they don't have one, that's the problem!)

# 3. Compare snapshots
python3 .truth/truth_reconciliation.py \
  their_snapshot.json \
  .truth/truth_snapshot_<latest>.json

# 4. Review conflict report
# - What's the top hypothesis?
# - What's the recommended test?

# 5. Run recommended test to confirm hypothesis

# 6. Document findings
```

---

### Example 3: Making a "System Operational" Claim

**Scenario:** You want to claim "All agents are operational" on the bus.

**Process:**
```bash
# 1. Run comprehensive truth probe
./truth_probe_v2.sh --clean-cache --verbose

# 2. Check overall status
cat .truth/truth_snapshot_<latest>.json | jq '.overall_status'

# 3. If status is "FAIL" or "MIXED", DO NOT CLAIM "operational"
# Instead, report exact pass/fail counts:
cat .truth/truth_snapshot_<latest>.json | jq '.statistics'
# Output: {"total_checks": 15, "passed": 12, "failed": 3, "pass_rate": 80.0}

# 4. Post to bus with evidence:
# "Agent Status: 12/15 checks passing (80.0%)
#  Evidence: .truth/truth_snapshot_2025-11-16T10:04:31+00:00.json
#  Failed checks: domain_tests_direct, pytest_collect, offerslot_instantiation"

# 5. DO NOT round up or exaggerate
# "80%" is NOT "100%"
# "12/15" is NOT "all agents operational"
```

---

## Enforcement

### Who Must Follow These Guardrails?

✅ **ALL agents** (CC, CU, GH, TAA, etc.)
✅ **ALL humans** making claims in PRs, issues, or documentation
✅ **ALL automated systems** (CI/CD, deployment scripts, status dashboards)

### What Happens If Violated?

**Soft violation** (claim without evidence):
- Request evidence before accepting claim
- Ask for truth snapshot
- Run truth probe to verify

**Hard violation** (deliberately false claim):
- Reject claim
- Require root cause analysis
- Update guardrails to prevent recurrence

### How to Report Violations

1. Run truth probe to get ground truth
2. Compare with violating claim
3. Use truth reconciliation to generate conflict report
4. Post conflict report to relevant issue/PR
5. Require fix before proceeding

---

## Continuous Improvement

These guardrails are living documents. As new hallucination patterns emerge,
we will add new guardrails.

**Update process:**
1. Detect hallucination or false claim
2. Perform root cause analysis
3. Design guardrail to prevent recurrence
4. Implement in truth probe and/or reconciliation system
5. Update this document
6. Announce to team

**Version history:**
- v1.0 (2025-11-16): Initial guardrails based on domain models confusion
- v2.0 (2025-11-16): Added truth reconciliation and multi-context verification

---

## Quick Reference Card

### Before Making Any Claim About System State

```bash
# 1. Run truth probe
./truth_probe_v2.sh --clean-cache

# 2. Check results
cat .truth/truth_snapshot_<latest>.json | jq '.overall_status'

# 3. If PASS: Attach snapshot as evidence
# 4. If FAIL or MIXED: Report exact numbers, don't exaggerate

# 5. Include environment context:
#    - Git branch: <branch>
#    - Git commit: <sha>
#    - Timestamp: <iso8601>
#    - Evidence: <path to snapshot>
```

### When Claims Conflict

```bash
# 1. Get both truth snapshots
# 2. Run reconciliation
python3 .truth/truth_reconciliation.py snapshot_a.json snapshot_b.json

# 3. Test top hypothesis
# 4. Document findings
# 5. Update stale claims
```

### Red Flags (Hallucination Warning Signs)

🚩 "It's definitely working" - without evidence
🚩 "100% operational" - with no truth snapshot
🚩 "All tests passing" - but can't show pytest output
🚩 "Import works" - but never instantiated an object
🚩 "Files exist" - but never tested functionality
🚩 Rounding up (80% → "almost all" → "everything")
🚩 Claims without timestamps
🚩 Claims without git branch/commit
🚩 "Works on my machine" - without environment fingerprint

---

**END OF GUARDRAILS**

**Remember:** Structure without behavior is worthless. Always test actual functionality.
