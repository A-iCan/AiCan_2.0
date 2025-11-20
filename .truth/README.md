# Truth System for AiCan Development

**Purpose:** Systematic prevention of hallucinations and false claims about system state.

**Version:** 2.0
**Status:** ACTIVE

---

## Quick Start

### Verify Current System State

```bash
# Run comprehensive verification
./truth_probe_v2.sh --clean-cache --verbose

# Check results
cat .truth/truth_snapshot_<latest>.json | jq '.overall_status'
```

### Compare Two States (Detect Changes)

```bash
# Compare snapshots
python3 .truth/truth_reconciliation.py \
  .truth/truth_snapshot_<older>.json \
  .truth/truth_snapshot_<newer>.json
```

---

## What's In This Directory?

### Core Tools

1. **`truth_probe_v2.sh`** (in project root)
   - Comprehensive system verification script
   - Tests imports, functionality, file structure, tests
   - Captures full environment fingerprint
   - Outputs timestamped JSON snapshots

2. **`truth_reconciliation.py`**
   - Detects conflicts between snapshots
   - Generates hypotheses for why claims differ
   - Suggests verification commands
   - Produces human-readable reports

### Documentation

3. **`GUARDRAILS.md`**
   - Mandatory anti-hallucination rules
   - How to make verifiable claims
   - Enforcement procedures
   - Quick reference card

4. **`ROOT_CAUSE_ANALYSIS.md`**
   - Forensic analysis of 2025-11-16 domain models confusion
   - Timeline of events
   - Hypotheses tested
   - Lessons learned

5. **`TRUTH_ASSESSMENT_2025-11-16.md`**
   - Initial truth assessment that revealed the issue
   - Evidence-based findings
   - Comparison with previous claims

### Data Files

6. **`truth_snapshot_<timestamp>.json`**
   - Complete system state snapshots
   - Includes all check results + environment fingerprint
   - Timestamped for temporal tracking

7. **`environment_<timestamp>.json`**
   - Detailed environment metadata
   - Git branch, commit, status
   - Python version, path, platform
   - Working directory, user, environment variables

8. **`raw_checks_<timestamp>.jsonl`**
   - Per-check detailed logs
   - Command, exit code, stdout, stderr
   - JSONL format (one JSON object per line)

---

## Workflows

### Workflow 1: Making a Claim About System State

```bash
# 1. Run truth probe
./truth_probe_v2.sh --clean-cache

# 2. Check overall status
LATEST=$(ls -t .truth/truth_snapshot_*.json | head -1)
jq '.overall_status, .statistics' "$LATEST"

# 3. If status is PASS or MIXED:
#    - Include exact numbers (e.g., "14/16 checks passed")
#    - Attach snapshot as evidence
#    - Include git branch and commit

# 4. DO NOT:
#    - Round up (87.5% ≠ "almost 100%" ≠ "fully operational")
#    - Claim "all tests passing" if any failed
#    - Omit failed checks
```

### Workflow 2: Investigating a Disputed Claim

```bash
# Scenario: User says "X doesn't work" but you think it does

# 1. Run truth probe to get YOUR environment's state
./truth_probe_v2.sh --verbose > my_verification.log

# 2. Ask user for THEIR truth snapshot
# (If they don't have one, that's a red flag!)

# 3. Compare snapshots
python3 .truth/truth_reconciliation.py \
  their_snapshot.json \
  .truth/truth_snapshot_<latest>.json

# 4. Review conflict report
#    - What's the top hypothesis?
#    - Git branch difference?
#    - Temporal change?
#    - Environment divergence?

# 5. Run suggested verification command

# 6. Document findings in issue/PR
```

### Workflow 3: Continuous Integration

```bash
# In CI/CD pipeline:

# Before merge:
./truth_probe_v2.sh --clean-cache
if [ $(jq -r '.overall_status' .truth/truth_snapshot_*.json | tail -1) != "PASS" ]; then
  echo "❌ Truth probe failed - blocking merge"
  exit 1
fi

# After merge:
./truth_probe_v2.sh --clean-cache
git add .truth/truth_snapshot_*.json
git commit -m "chore: Update truth snapshot after merge"
```

---

## Understanding Truth Snapshots

### Snapshot Structure

```json
{
  "version": "2.0",
  "timestamp": "2025-11-16T10:18:49.944413+00:00",
  "environment": {
    "git": {
      "branch": "claude/truth-seeking-protocol-...",
      "commit_sha": "f19b37973...",
      "commit_short": "f19b379",
      "status": "clean"
    },
    "python": {
      "version": "3.11.x",
      "path": [...]
    },
    "system": {...},
    "environment": {...}
  },
  "overall_status": "PASS|FAIL|MIXED",
  "statistics": {
    "total_checks": 16,
    "passed": 14,
    "failed": 2,
    "pass_rate": 87.5
  },
  "categories": {
    "import": {"pass": 3, "fail": 0, "pass_rate": 100.0},
    "functional": {"pass": 6, "fail": 0, "pass_rate": 100.0},
    "file_check": {"pass": 4, "fail": 0, "pass_rate": 100.0},
    "test": {"pass": 1, "fail": 2, "pass_rate": 33.3}
  },
  "checks": [
    {
      "timestamp": "2025-11-16T10:18:49+00:00",
      "check_name": "domain_models_import",
      "check_type": "import",
      "command": "python3 -c 'from aican.domain.models import ...'",
      "status": "PASS",
      "exit_code": 0,
      "stdout": "import_ok\n",
      "stderr": ""
    },
    ...
  ]
}
```

### Status Meanings

- **PASS**: All checks passed (100% success rate)
- **FAIL**: All checks failed (0% success rate)
- **MIXED**: Some checks passed, some failed (partial functionality)

### Check Types

- **import**: Module import tests (structure exists)
- **functional**: Actual code execution tests (behavior works)
- **file_check**: File/directory existence and size tests
- **test**: Test suite health checks (pytest collection/execution)

---

## Interpreting Conflict Reports

### Example Conflict

```
TRUTH CONFLICT DETECTED
================================================================================
Conflict Type: pass_vs_fail

CLAIM A:
  Status: FAIL
  Branch: feature-branch
  Commit: abc1234

CLAIM B:
  Status: PASS
  Branch: main
  Commit: def5678

HYPOTHESES:
  1. [70%] Git branch difference - Claims on different branches
     Test: git checkout feature-branch && <test> ; git checkout main && <test>

  2. [60%] Git commit difference - Code changed between commits
     Test: git log abc1234..def5678 --oneline

RECOMMENDED ACTION:
  Verify which branch contains expected state.
  Test command: git checkout feature-branch && <test>
================================================================================
```

### How to Use This

1. **Read top hypothesis** - Usually most likely cause
2. **Run suggested test command** - Verify hypothesis
3. **Document findings** - Update issue/PR with evidence
4. **Take recommended action** - Fix environment or code
5. **Rerun truth probe** - Verify fix

---

## Best Practices

### DO:

✅ Run truth probe before making claims
✅ Include snapshot timestamp in evidence
✅ Report exact numbers (14/16, not "almost all")
✅ Clean cache before critical tests
✅ Compare snapshots when investigating changes
✅ Attach environment fingerprint to bug reports
✅ Test behavior, not just structure
✅ Use multi-context verification for critical claims

### DON'T:

❌ Make claims without evidence
❌ Round up pass rates
❌ Ignore failed checks
❌ Skip environment context
❌ Test only imports (test functionality too)
❌ Trust status files (verify with commands)
❌ Assume "works on my machine" = "works everywhere"

---

## Troubleshooting

### Truth Probe Fails to Run

**Symptom:** `./truth_probe_v2.sh: command not found`

**Solution:**
```bash
chmod +x truth_probe_v2.sh
./truth_probe_v2.sh
```

### All Checks Show FAIL

**Symptom:** Even known-good code shows FAIL

**Likely causes:**
1. Wrong working directory → `cd /home/user/AiCan_2.0`
2. Python path issue → Check `python3 -c "import sys; print(sys.path)"`
3. Missing dependencies → `pip install -r requirements.txt`

### Snapshots Don't Match Reality

**Symptom:** Snapshot says PASS but code actually fails

**Likely causes:**
1. Stale cache → Run with `--clean-cache`
2. Test only imports, not functionality → Check test implementation
3. False positive test → Review assertion logic

### Can't Compare Snapshots

**Symptom:** `truth_reconciliation.py` errors or shows no conflicts

**Solution:**
```bash
# Verify snapshots are valid JSON
jq . .truth/truth_snapshot_<timestamp>.json

# Check they have same structure version
jq '.version' .truth/truth_snapshot_*.json
```

---

## Maintenance

### Cleaning Old Snapshots

```bash
# Keep only last 10 snapshots
ls -t .truth/truth_snapshot_*.json | tail -n +11 | xargs rm -f

# Keep only last week
find .truth -name "truth_snapshot_*.json" -mtime +7 -delete
```

### Archiving Important Snapshots

```bash
# Before major deployment
cp .truth/truth_snapshot_<latest>.json \
   .truth/archive/pre_deployment_$(date +%Y%m%d).json

# After major changes
cp .truth/truth_snapshot_<latest>.json \
   .truth/archive/post_refactor_$(date +%Y%m%d).json
```

### Updating Guardrails

When new hallucination patterns emerge:

1. Document the incident
2. Perform root cause analysis
3. Design new guardrail
4. Update `truth_probe_v2.sh` if needed
5. Update `GUARDRAILS.md`
6. Announce to team

---

## FAQs

**Q: How often should I run truth probe?**
A: Before making any significant claim, before commits, before merges, and when investigating issues.

**Q: What if truth probe is too slow?**
A: Use subset of checks for quick verification, full suite for comprehensive validation.

**Q: Can I trust old snapshots?**
A: Only as historical record. Always run fresh probe for current state.

**Q: What if two snapshots conflict?**
A: Run reconciliation script to generate hypotheses, then test them systematically.

**Q: Should snapshots be committed to git?**
A: Archive snapshots (pre/post major changes) should be committed. Regular snapshots can be gitignored.

---

## Related Documents

- **`GUARDRAILS.md`** - Mandatory anti-hallucination rules
- **`ROOT_CAUSE_ANALYSIS.md`** - Deep dive into 2025-11-16 incident
- **`TRUTH_ASSESSMENT_2025-11-16.md`** - Initial assessment that revealed the issue
- **`CLAUDE.md`** (project root) - Includes critical lesson on hallucinations
- **`.claude/CLAUDE.md`** - SOP v25.1 compliance and IFF protocol

---

## Contact & Support

For questions about the truth system:
1. Review this README
2. Check `GUARDRAILS.md` for specific rules
3. Post to project issue tracker with evidence

When reporting issues:
- Attach truth snapshot
- Include environment fingerprint
- Show conflict report if comparing claims
- Provide exact commands run

---

**Remember:** No claim without execution evidence. Always verify, never assume.
