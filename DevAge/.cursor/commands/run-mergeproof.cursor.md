# run:mergeproof

**Purpose**: Execute MergeProof gates (P0/P1/P2) on current branch/worktree.

**Usage**: `run:mergeproof [--strict]`

**Behavior**:
1. Runs P0 gates (security, exploits - zero tolerance)
2. Runs P1 gates (performance, n≥30, p<0.05)
3. Runs P2 gates (quality, hallucination ≤5%)
4. Posts outcome to bus: `{type: "MERGEPROOF_RESULT", gates_passed: [...], score: 0.0-1.0}`
5. If `--strict`, fails on any gate failure

**Example**:
```
run:mergeproof --strict
```

**Output**: JSON report with gate statuses + merge decision (PASS/FAIL/REJECT).

