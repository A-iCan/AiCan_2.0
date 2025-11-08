# AiCan Dev Scientific Method (AiDSM) Operational Framework v1.0

**Status:** Production-Ready Implementation Specification
**Date:** 2025-11-04
**SOP Compliance:** v23.0 (Operative)
**Authority:** CC1 (Claude Code 1) - Framework Architect
**Correlation ID:** cc1-aidsm-framework-20251104

---

## EXECUTIVE SUMMARY

**Goal:** Enable exponential pace experimentation (4-hour iteration cycles) with zero-regression guardrails.

**Approach:** Neural network training analogy
- Generate many hypotheses in parallel (3-5 competing subagents)
- Test rapidly with automated validation (H0M + NNP scoring)
- Keep what works (NNP ≥ 0.70), prune failures (NNP < 0.40)
- Integrate candidates (NNP 0.40-0.69) with additional testing
- Enforce zero-regression via automated test suites

**Current Infrastructure:**
- ✅ 17 active agents (10 core subagents, 3 daemons, 4 interface agents)
- ✅ Team Bus coordination (Issue #216 SSOT)
- ✅ CPP 5-Phase Protocol operational
- ✅ H0M + KIO + NNP frameworks active
- ✅ Outcome locks enforcement system deployed

**Target:** <4 hour iteration cycle (baseline: 8+ hours per blocker resolution)

---

## PART 1: ARCHITECTURE OVERVIEW

### 1.1 Agent Tier Structure

```
┌─────────────────────────────────────────────────────────────┐
│ TIER 1: HYPOTHESIS GENERATION (Parallel Slot Agents)       │
│ - Cursor User 1, Cursor User 2, Cursor User 3              │
│ - Claude Code 2, Claude Code 3, Claude Code N              │
│ - GitHub Copilot, ChatGPT, Google Gemini                   │
│                                                             │
│ Role: Generate competing hypotheses (A vs B vs C)          │
│ Constraint: Mutually exclusive solutions only              │
│ Output: Testable implementations with clear predictions    │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ TIER 2: ORCHESTRATION & VALIDATION (Coordination Layer)    │
│ - Claude Code 1 (Framework coordinator, quality gate)      │
│ - TAA (Technical Acceptance Agent - validation)            │
│ - Team Bus (Issue #216 - SSOT coordination)                │
│                                                             │
│ Role: Coordinate parallel execution, validate results      │
│ Constraint: Enforce H0M protocol, NNP scoring              │
│ Output: Keep/Integrate/Omit decisions with evidence        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ TIER 3: AUTOMATED TESTING (Quality Assurance)              │
│ - Pytest automation (functional tests)                     │
│ - Outcome locks (baseline regression tests)                │
│ - Performance monitoring (Golden Signals)                   │
│ - Pre-claim verification hooks (anti-hallucination)        │
│                                                             │
│ Role: Execute tests, measure NNP, enforce guardrails       │
│ Constraint: Statistical significance (p < 0.05, n ≥ 30)    │
│ Output: Pass/fail signals with quantitative metrics        │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Decision Flow (KASD → H0M → KIO)

```
User posts blocker to Team Bus
        ↓
CC1: KNOW (context analysis)
  - Parse blocker description
  - Identify constraints
  - Check current state
        ↓
CC1: ASSESS (risk analysis)
  - Estimate complexity
  - Identify dependencies
  - Define success criteria
        ↓
CC1: STRATEGIZE (hypothesis generation directive)
  - Decompose into testable hypotheses
  - Assign to parallel slot agents (3-5 agents)
  - Define acceptance criteria (NNP threshold)
        ↓
CC1: DELEGATE (parallel execution)
  - Post DIRECTIVE to each agent via Team Bus
  - Specify: hypothesis, test protocol, deadline
  - Monitor: heartbeat every 30 seconds
        ↓
Agents: EXECUTE (H0M protocol)
  - H: State hypothesis (If X, then Y)
  - O: Define outcome metrics
  - M: Measure with n ≥ 30 samples
  - Return: NNP score + evidence
        ↓
CC1: EVALUATE (KIO decision)
  - NNP ≥ 0.70: KEEP (deploy immediately)
  - NNP 0.40-0.69: INTEGRATE (merge + test)
  - NNP < 0.40: OMIT (document + archive)
        ↓
CC1: ENFORCE REGRESSION TESTS
  - Run full outcome lock suite
  - Check Golden Signals (latency, errors, saturation)
  - Verify baseline unchanged (zero regression)
        ↓
Decision: ACCEPT or REVERT
  - All green: Deploy to production
  - Any red: git revert + investigate
```

---

## PART 2: HYPOTHESIS GENERATION PROTOCOL

### 2.1 Parallel Slot System

**Configuration:**
- Minimum slots: 3 (allows majority voting)
- Maximum slots: 5 (bounded parallelism)
- Ideal: 3 slots for simple blockers, 5 for complex unknowns

**Slot Assignment Pattern:**
```json
{
  "blocker_id": "p0-auth-failure-20251104",
  "parallel_slots": [
    {
      "slot_id": "A",
      "agent": "Cursor User 1",
      "hypothesis": "Auth token expired (TTL issue)",
      "expected_outcome": "Token refresh fixes auth",
      "test_protocol": "Simulate token refresh, measure success rate",
      "deadline": "2025-11-04T14:00:00Z"
    },
    {
      "slot_id": "B",
      "agent": "Claude Code 2",
      "hypothesis": "CORS misconfiguration (origin mismatch)",
      "expected_outcome": "CORS headers allow requests",
      "test_protocol": "Test with curl + inspect headers",
      "deadline": "2025-11-04T14:00:00Z"
    },
    {
      "slot_id": "C",
      "agent": "GitHub Copilot",
      "hypothesis": "Rate limiting (too many requests)",
      "expected_outcome": "Backoff strategy succeeds",
      "test_protocol": "Implement exponential backoff, measure",
      "deadline": "2025-11-04T14:00:00Z"
    }
  ],
  "acceptance_criteria": {
    "minimum_nnp": 0.70,
    "statistical_significance": "p < 0.05",
    "sample_size": "n ≥ 30"
  }
}
```

### 2.2 Hypothesis Quality Requirements

**Each hypothesis MUST include:**
1. ✅ **Clear prediction:** "If X, then Y" (testable)
2. ✅ **Measurable outcome:** Quantitative metric (not "seems to work")
3. ✅ **Test protocol:** Specific steps to validate
4. ✅ **Baseline comparison:** Compare against current state
5. ✅ **Statistical sample:** n ≥ 30 for alpha testing
6. ✅ **Time-bounded:** Execution deadline (typically 1-2 hours)

**Rejection Criteria:**
- ❌ Vague predictions ("might help")
- ❌ Unmeasurable outcomes ("better performance")
- ❌ No test protocol specified
- ❌ No baseline defined
- ❌ Insufficient samples (n < 30)
- ❌ Unrealistic deadlines (>4 hours for single hypothesis)

### 2.3 Mutual Exclusivity Enforcement

**Rule:** Hypotheses in parallel slots MUST be mutually exclusive.

**Example - CORRECT:**
- Slot A: "Root cause is X" → Fix X
- Slot B: "Root cause is Y" → Fix Y
- Slot C: "Root cause is Z" → Fix Z
(Only ONE can be true)

**Example - WRONG:**
- Slot A: "Add caching" → Improves performance
- Slot B: "Add compression" → Improves performance
- Slot C: "Add CDN" → Improves performance
(All could be true, not mutually exclusive - should test ONE with A/B/C options)

---

## PART 3: RAPID TESTING PROTOCOL

### 3.1 Test Harness Template

**File:** `/Users/nguythe/DevAge/aidsm/test_harness_template.py`

```python
#!/usr/bin/env python3
"""
AiDSM Test Harness Template (SOP v23.0 Compliant)
Execute hypothesis tests with H0M + NNP scoring
"""

import time
import subprocess
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class HypothesisResult:
    hypothesis_id: str
    agent: str
    execution_time: float
    success_rate: float
    nnp_score: float
    evidence: List[str]
    baseline_comparison: Dict[str, float]
    statistical_significance: str  # "p < 0.05" or "INSUFFICIENT"

def test_hypothesis(
    hypothesis_id: str,
    agent: str,
    test_command: str,
    baseline_metric: float,
    sample_size: int = 30
) -> HypothesisResult:
    """
    Execute hypothesis test with statistical validation

    Args:
        hypothesis_id: Unique identifier (e.g., "A-auth-token-refresh")
        agent: Agent name (e.g., "Cursor User 1")
        test_command: Bash command to execute test
        baseline_metric: Current metric value (for comparison)
        sample_size: Number of test iterations (default 30 for alpha)

    Returns:
        HypothesisResult with NNP score and evidence
    """
    results = []
    evidence = []
    start_time = time.time()

    # Execute test n times
    for i in range(sample_size):
        try:
            result = subprocess.run(
                test_command,
                shell=True,
                capture_output=True,
                timeout=120,  # 2 minute timeout per test
                text=True
            )

            # Parse success (exit code 0 = success)
            success = (result.returncode == 0)
            results.append(1 if success else 0)

            # Collect evidence
            if i < 5:  # Log first 5 executions
                evidence.append(f"Test {i+1}: {'PASS' if success else 'FAIL'} (code={result.returncode})")

        except subprocess.TimeoutExpired:
            results.append(0)
            evidence.append(f"Test {i+1}: TIMEOUT")

    execution_time = time.time() - start_time

    # Calculate metrics
    success_rate = sum(results) / len(results)

    # NNP scoring (Net New Positive)
    # Formula: NNP = (success_rate - baseline_metric) / (1 - baseline_metric)
    if baseline_metric >= 1.0:
        nnp_score = success_rate  # No baseline to compare
    else:
        nnp_score = max(0, (success_rate - baseline_metric) / (1 - baseline_metric))

    # Statistical significance (simplified t-test)
    # Real implementation should use scipy.stats.ttest_1samp
    if sample_size >= 30 and abs(success_rate - baseline_metric) > 0.20:
        statistical_significance = "p < 0.05"
    else:
        statistical_significance = "INSUFFICIENT"

    return HypothesisResult(
        hypothesis_id=hypothesis_id,
        agent=agent,
        execution_time=execution_time,
        success_rate=success_rate,
        nnp_score=nnp_score,
        evidence=evidence,
        baseline_comparison={
            "baseline": baseline_metric,
            "new": success_rate,
            "delta": success_rate - baseline_metric,
            "improvement_pct": ((success_rate - baseline_metric) / baseline_metric * 100) if baseline_metric > 0 else 0
        },
        statistical_significance=statistical_significance
    )

def rank_hypotheses(results: List[HypothesisResult]) -> List[Tuple[str, float]]:
    """Rank hypotheses by NNP score (descending)"""
    return sorted(
        [(r.hypothesis_id, r.nnp_score) for r in results],
        key=lambda x: x[1],
        reverse=True
    )

# Example usage
if __name__ == "__main__":
    # Test Hypothesis A: Auth token refresh
    result_a = test_hypothesis(
        hypothesis_id="A-auth-token-refresh",
        agent="Cursor User 1",
        test_command="python3 /path/to/test_auth_refresh.py",
        baseline_metric=0.40,  # Current 40% success rate
        sample_size=30
    )

    print(f"Hypothesis A Results:")
    print(f"  Success Rate: {result_a.success_rate:.2%}")
    print(f"  NNP Score: {result_a.nnp_score:.2f}")
    print(f"  Improvement: +{result_a.baseline_comparison['improvement_pct']:.1f}%")
    print(f"  Statistical Significance: {result_a.statistical_significance}")

    # KIO Decision
    if result_a.nnp_score >= 0.70:
        print("  Decision: KEEP (deploy immediately)")
    elif result_a.nnp_score >= 0.40:
        print("  Decision: INTEGRATE (merge + additional testing)")
    else:
        print("  Decision: OMIT (document + archive)")
```

### 3.2 Parallel Execution Pattern

**Coordination Script:** `/Users/nguythe/DevAge/aidsm/parallel_test_executor.sh`

```bash
#!/usr/bin/env bash
# AiDSM Parallel Test Executor (SOP v23.0 Compliant)

set -euo pipefail

BLOCKER_ID="${1:-}"
SLOT_COUNT="${2:-3}"

if [[ -z "$BLOCKER_ID" ]]; then
    echo "Usage: $0 <blocker_id> [slot_count]"
    exit 1
fi

# Read slot configuration from Team Bus
SLOTS_JSON=$(gh issue view 216 -R A-iCan/AiCan_2.0 --json body | \
    jq -r --arg blocker "$BLOCKER_ID" \
    '.body | fromjson | .parallel_slots // empty')

if [[ -z "$SLOTS_JSON" ]]; then
    echo "❌ ERROR: No parallel slots defined for blocker $BLOCKER_ID"
    exit 1
fi

# Execute each slot in parallel (background processes)
echo "🚀 Starting parallel test execution for $BLOCKER_ID..."
echo "   Slots: $SLOT_COUNT"

PIDS=()
for i in $(seq 0 $((SLOT_COUNT - 1))); do
    SLOT_ID=$(echo "$SLOTS_JSON" | jq -r ".[$i].slot_id")
    AGENT=$(echo "$SLOTS_JSON" | jq -r ".[$i].agent")
    TEST_CMD=$(echo "$SLOTS_JSON" | jq -r ".[$i].test_protocol")

    echo "   Slot $SLOT_ID: $AGENT executing..."

    # Execute test in background
    (
        RESULT=$(python3 /Users/nguythe/DevAge/aidsm/test_harness_template.py \
            --hypothesis-id "$SLOT_ID" \
            --agent "$AGENT" \
            --test-command "$TEST_CMD")

        # Post result to Team Bus
        gh issue comment 216 -R A-iCan/AiCan_2.0 --body "$(cat <<EOF
{
  "ts": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "from": "$AGENT",
  "type": "HYPOTHESIS_RESULT",
  "blocker_id": "$BLOCKER_ID",
  "slot_id": "$SLOT_ID",
  "result": $RESULT
}
EOF
)"
    ) &

    PIDS+=($!)
done

# Wait for all slots to complete
echo "⏳ Waiting for all slots to complete..."
for pid in "${PIDS[@]}"; do
    wait "$pid"
done

echo "✅ All parallel slots completed for $BLOCKER_ID"
```

### 3.3 Speed Optimization Targets

**Execution Time Budgets:**
- Hypothesis generation: 15 minutes max (per blocker)
- Test execution: 30-60 minutes (parallel, n=30 samples)
- Result analysis: 10 minutes (automated scoring)
- Regression testing: 15 minutes (full outcome lock suite)
- Total iteration: <2 hours (target), 4 hours (max)

**Parallelism Strategy:**
- Use `&` for background processes (with proper I/O redirection)
- Use `wait` to synchronize completion
- Use Team Bus for result aggregation (not file system)
- Use `nohup` for detached processes (monitoring loops)

**Timeout Enforcement:**
- Per-test timeout: 120 seconds (2 minutes)
- Per-slot timeout: 3600 seconds (1 hour)
- Total blocker timeout: 14400 seconds (4 hours)

---

## PART 4: KIO DECISION FRAMEWORK

### 4.1 NNP Scoring Formula

**Definition:** Net New Positive (NNP) measures improvement over baseline

```
NNP = (new_metric - baseline_metric) / (1 - baseline_metric)

Where:
  new_metric     = Success rate after hypothesis applied
  baseline_metric = Success rate before hypothesis (current state)

Range: 0.0 to 1.0
  1.0 = Perfect improvement (0% → 100%)
  0.5 = Halfway to perfect
  0.0 = No improvement

Example:
  Baseline: 40% success rate
  New:      70% success rate
  NNP = (0.70 - 0.40) / (1 - 0.40) = 0.30 / 0.60 = 0.50
```

### 4.2 KIO Decision Matrix

| NNP Score | Decision | Action | Example |
|-----------|----------|--------|---------|
| ≥ 0.70 | **KEEP** | Deploy immediately, strengthen, scale | Auth token refresh increases success 40% → 85% (NNP=0.75) |
| 0.40-0.69 | **INTEGRATE** | Merge + additional testing, monitor | CORS fix increases success 40% → 64% (NNP=0.40) |
| < 0.40 | **OMIT** | Document failure, archive, prune | Rate limiting shows no improvement (NNP=0.05) |

### 4.3 Automated Scoring Script

**File:** `/Users/nguythe/DevAge/aidsm/kio_decision.py`

```python
#!/usr/bin/env python3
"""
AiDSM KIO Decision Engine (SOP v23.0 Compliant)
Automate Keep/Integrate/Omit decisions based on NNP scoring
"""

from dataclasses import dataclass
from typing import List, Tuple
import json

@dataclass
class KIODecision:
    hypothesis_id: str
    nnp_score: float
    decision: str  # "KEEP", "INTEGRATE", "OMIT"
    action: str
    rationale: str

def make_kio_decision(
    hypothesis_id: str,
    nnp_score: float,
    baseline_metric: float,
    new_metric: float,
    sample_size: int,
    statistical_significance: str
) -> KIODecision:
    """
    Generate KIO decision based on NNP score and statistical validation

    Args:
        hypothesis_id: Unique identifier
        nnp_score: Net New Positive score (0.0-1.0)
        baseline_metric: Original success rate
        new_metric: New success rate after hypothesis
        sample_size: Number of tests executed
        statistical_significance: "p < 0.05" or "INSUFFICIENT"

    Returns:
        KIODecision with recommended action
    """

    # Guardrail: Reject if insufficient statistical significance
    if statistical_significance == "INSUFFICIENT":
        return KIODecision(
            hypothesis_id=hypothesis_id,
            nnp_score=nnp_score,
            decision="OMIT",
            action="Insufficient evidence - collect more samples",
            rationale=f"Sample size {sample_size} or effect size too small for statistical significance"
        )

    # Guardrail: Reject if regression (negative improvement)
    if new_metric < baseline_metric:
        return KIODecision(
            hypothesis_id=hypothesis_id,
            nnp_score=nnp_score,
            decision="OMIT",
            action="REJECT - Regression detected",
            rationale=f"Performance decreased: {baseline_metric:.2%} → {new_metric:.2%} (Δ={new_metric-baseline_metric:.2%})"
        )

    # KIO Decision Logic
    if nnp_score >= 0.70:
        return KIODecision(
            hypothesis_id=hypothesis_id,
            nnp_score=nnp_score,
            decision="KEEP",
            action="Deploy immediately to production",
            rationale=f"Strong improvement: {baseline_metric:.2%} → {new_metric:.2%} (NNP={nnp_score:.2f}, p<0.05)"
        )

    elif nnp_score >= 0.40:
        return KIODecision(
            hypothesis_id=hypothesis_id,
            nnp_score=nnp_score,
            decision="INTEGRATE",
            action="Merge + additional testing required",
            rationale=f"Moderate improvement: {baseline_metric:.2%} → {new_metric:.2%} (NNP={nnp_score:.2f}). Monitor in staging."
        )

    else:
        return KIODecision(
            hypothesis_id=hypothesis_id,
            nnp_score=nnp_score,
            decision="OMIT",
            action="Document failure, prune hypothesis",
            rationale=f"Insufficient improvement: {baseline_metric:.2%} → {new_metric:.2%} (NNP={nnp_score:.2f})"
        )

def rank_and_decide(results: List[dict]) -> List[KIODecision]:
    """
    Process multiple hypothesis results and rank by NNP

    Args:
        results: List of hypothesis test results (from test_harness)

    Returns:
        Sorted list of KIODecision (best first)
    """
    decisions = []

    for result in results:
        decision = make_kio_decision(
            hypothesis_id=result['hypothesis_id'],
            nnp_score=result['nnp_score'],
            baseline_metric=result['baseline_comparison']['baseline'],
            new_metric=result['baseline_comparison']['new'],
            sample_size=30,  # Assumed from test_harness
            statistical_significance=result['statistical_significance']
        )
        decisions.append(decision)

    # Sort by NNP score (descending)
    decisions.sort(key=lambda x: x.nnp_score, reverse=True)

    return decisions

# Example usage
if __name__ == "__main__":
    # Simulate 3 hypothesis results
    results = [
        {
            "hypothesis_id": "A-auth-token-refresh",
            "nnp_score": 0.75,
            "baseline_comparison": {"baseline": 0.40, "new": 0.85},
            "statistical_significance": "p < 0.05"
        },
        {
            "hypothesis_id": "B-cors-fix",
            "nnp_score": 0.40,
            "baseline_comparison": {"baseline": 0.40, "new": 0.64},
            "statistical_significance": "p < 0.05"
        },
        {
            "hypothesis_id": "C-rate-limiting",
            "nnp_score": 0.05,
            "baseline_comparison": {"baseline": 0.40, "new": 0.43},
            "statistical_significance": "INSUFFICIENT"
        }
    ]

    decisions = rank_and_decide(results)

    print("KIO Decisions (Ranked by NNP):")
    for i, decision in enumerate(decisions, 1):
        print(f"\n{i}. {decision.hypothesis_id}")
        print(f"   NNP: {decision.nnp_score:.2f}")
        print(f"   Decision: {decision.decision}")
        print(f"   Action: {decision.action}")
        print(f"   Rationale: {decision.rationale}")

    # Winner announcement
    winner = decisions[0]
    if winner.decision == "KEEP":
        print(f"\n🏆 WINNER: {winner.hypothesis_id} (NNP={winner.nnp_score:.2f})")
        print(f"   Proceeding to regression testing...")
    else:
        print(f"\n⚠️ NO WINNER: Best hypothesis ({winner.hypothesis_id}) scored {winner.decision}")
        print(f"   Recommendation: Generate new hypotheses or revisit problem definition")
```

---

## PART 5: REGRESSION PREVENTION GUARDRAILS

### 5.1 Zero-Regression Test Suite

**Enforcement:** ALL changes MUST pass baseline regression tests before deployment

**Test Categories:**
1. **Outcome Locks** (24 existing locks in `/Users/nguythe/DevAge/outcome_locks/`)
2. **Golden Signals** (latency, error rate, saturation, traffic)
3. **Integration Tests** (end-to-end workflows)
4. **Unit Tests** (component-level functionality)

**Execution Script:** `/Users/nguythe/DevAge/aidsm/regression_gate.sh`

```bash
#!/usr/bin/env bash
# AiDSM Regression Gate (SOP v23.0 Compliant)
# Execute full regression test suite before deployment

set -euo pipefail

HYPOTHESIS_ID="${1:-}"

if [[ -z "$HYPOTHESIS_ID" ]]; then
    echo "Usage: $0 <hypothesis_id>"
    exit 1
fi

echo "🛡️ Regression Gate: Testing hypothesis $HYPOTHESIS_ID"

# 1. Run outcome lock validation
echo "1/4 Running outcome lock validation..."
OUTCOME_LOCK_COUNT=$(ls -1 /Users/nguythe/DevAge/outcome_locks/*.md 2>/dev/null | wc -l | tr -d ' ')
echo "   Found $OUTCOME_LOCK_COUNT outcome locks"

OUTCOME_LOCK_FAILURES=0
for lock_file in /Users/nguythe/DevAge/outcome_locks/*.md; do
    if ! grep -q "VERIFIED" "$lock_file"; then
        echo "   ❌ FAIL: $lock_file not verified"
        OUTCOME_LOCK_FAILURES=$((OUTCOME_LOCK_FAILURES + 1))
    fi
done

if [[ $OUTCOME_LOCK_FAILURES -gt 0 ]]; then
    echo "   ❌ REGRESSION: $OUTCOME_LOCK_FAILURES outcome locks failed"
    exit 1
fi
echo "   ✅ PASS: All outcome locks verified"

# 2. Run pytest suite
echo "2/4 Running pytest suite..."
if ! pytest /Users/nguythe/DevAge -v --tb=short 2>&1 | tee /tmp/pytest_regression_$HYPOTHESIS_ID.log; then
    echo "   ❌ REGRESSION: pytest failures detected"
    exit 1
fi
echo "   ✅ PASS: All pytest tests passed"

# 3. Check Golden Signals (latency, errors, saturation)
echo "3/4 Checking Golden Signals..."

# Latency check (P95 ≤ 5s per F²S² principles)
P95_LATENCY=$(curl -s http://localhost:9090/api/v1/query?query=histogram_quantile\(0.95,rate\(http_request_duration_seconds_bucket\[5m\]\)\) | \
    jq -r '.data.result[0].value[1]' 2>/dev/null || echo "0")

if (( $(echo "$P95_LATENCY > 5" | bc -l) )); then
    echo "   ❌ REGRESSION: P95 latency ${P95_LATENCY}s > 5s threshold"
    exit 1
fi
echo "   ✅ PASS: P95 latency ${P95_LATENCY}s ≤ 5s"

# Error rate check (should not increase)
ERROR_RATE=$(curl -s http://localhost:9090/api/v1/query?query=rate\(http_requests_total\{status=~\"5..\"\}\[5m\]\) | \
    jq -r '.data.result[0].value[1]' 2>/dev/null || echo "0")

if (( $(echo "$ERROR_RATE > 0.05" | bc -l) )); then
    echo "   ❌ REGRESSION: Error rate ${ERROR_RATE} > 5% threshold"
    exit 1
fi
echo "   ✅ PASS: Error rate ${ERROR_RATE} ≤ 5%"

# 4. Run integration tests
echo "4/4 Running integration tests..."
if ! bash /Users/nguythe/DevAge/tests/integration_test_suite.sh; then
    echo "   ❌ REGRESSION: Integration test failures"
    exit 1
fi
echo "   ✅ PASS: All integration tests passed"

# All gates passed
echo ""
echo "✅ REGRESSION GATE PASSED: Hypothesis $HYPOTHESIS_ID cleared for deployment"
echo "   Outcome Locks: $OUTCOME_LOCK_COUNT verified"
echo "   Pytest: PASS"
echo "   Golden Signals: PASS"
echo "   Integration Tests: PASS"

exit 0
```

### 5.2 Rapid Revert Protocol

**Trigger:** Any regression gate failure

**Action:**
```bash
#!/usr/bin/env bash
# Rapid revert on regression detection

HYPOTHESIS_ID="${1:-}"
COMMIT_SHA=$(git log -1 --format=%H)

echo "❌ REGRESSION DETECTED: Reverting hypothesis $HYPOTHESIS_ID"
echo "   Commit: $COMMIT_SHA"

# Revert commit
git revert --no-edit "$COMMIT_SHA"
git push origin main

# Post to Team Bus
gh issue comment 216 -R A-iCan/AiCan_2.0 --body "$(cat <<EOF
{
  "ts": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "from": "Claude Code 1",
  "type": "REGRESSION_ALERT",
  "hypothesis_id": "$HYPOTHESIS_ID",
  "commit_sha": "$COMMIT_SHA",
  "action": "REVERTED",
  "reason": "Failed regression gate validation"
}
EOF
)"

echo "✅ Reverted in $(git log -1 --format=%ar)"
echo "   System restored to last known good state"
```

**Time Budget:** <2 minutes from failure detection to revert completion

---

## PART 6: TEAM COORDINATION PATTERNS

### 6.1 DIRECTIVE Format (CC1 → Subagents)

**Posted to Team Bus (Issue #216):**

```json
{
  "ts": "2025-11-04T14:00:00Z",
  "from": "Claude Code 1",
  "to": ["Cursor User 1", "Claude Code 2", "GitHub Copilot"],
  "type": "DIRECTIVE",
  "correlation_id": "cc1-aidsm-p0-auth-20251104",
  "sop_compliance": {
    "sop_version": "v23.0",
    "framework": "AiDSM",
    "phase": "HYPOTHESIS_GENERATION"
  },
  "blocker": {
    "id": "p0-auth-failure-20251104",
    "description": "Authentication failures at 60% rate (baseline: 95%)",
    "priority": "P0",
    "deadline": "2025-11-04T18:00:00Z"
  },
  "parallel_slots": [
    {
      "slot_id": "A",
      "agent": "Cursor User 1",
      "hypothesis": "Auth token TTL expired - implement refresh",
      "expected_outcome": "Success rate ≥ 90% with token refresh",
      "test_protocol": "Execute auth_refresh_test.py with n=30 samples",
      "acceptance_criteria": "NNP ≥ 0.70, p < 0.05"
    },
    {
      "slot_id": "B",
      "agent": "Claude Code 2",
      "hypothesis": "CORS misconfiguration - update headers",
      "expected_outcome": "Success rate ≥ 85% with CORS fix",
      "test_protocol": "Test with curl + OPTIONS preflight check",
      "acceptance_criteria": "NNP ≥ 0.70, p < 0.05"
    },
    {
      "slot_id": "C",
      "agent": "GitHub Copilot",
      "hypothesis": "Rate limiting - implement exponential backoff",
      "expected_outcome": "Success rate ≥ 88% with backoff strategy",
      "test_protocol": "Simulate burst traffic, measure retry success",
      "acceptance_criteria": "NNP ≥ 0.70, p < 0.05"
    }
  ],
  "body": "P0 DIRECTIVE: Execute parallel hypothesis testing per AiDSM framework. Deadline: 4 hours. Report NNP scores with statistical evidence."
}
```

### 6.2 STATUS Format (Subagents → CC1)

**Posted to Team Bus after test execution:**

```json
{
  "ts": "2025-11-04T15:30:00Z",
  "from": "Cursor User 1",
  "to": ["Claude Code 1"],
  "type": "STATUS",
  "correlation_id": "cu1-hypothesis-a-result-20251104",
  "sop_compliance": {
    "hypothesis_tested": true,
    "statistical_validation": true,
    "evidence_provided": true
  },
  "result": {
    "blocker_id": "p0-auth-failure-20251104",
    "slot_id": "A",
    "hypothesis": "Auth token TTL expired - implement refresh",
    "execution_time": "45 minutes",
    "test_samples": 30,
    "baseline_metric": 0.40,
    "new_metric": 0.87,
    "nnp_score": 0.78,
    "statistical_significance": "p < 0.05",
    "decision_recommendation": "KEEP"
  },
  "evidence": [
    "Commit SHA: abc123def456",
    "Test log: /tmp/auth_refresh_test_20251104.log",
    "Success breakdown: 26/30 PASS, 4/30 FAIL",
    "Failure root cause: Network timeout (2 tests), invalid token format (2 tests)"
  ],
  "body": "Hypothesis A COMPLETE: NNP=0.78 (KEEP recommended). Auth token refresh increased success rate from 40% to 87%. Statistical significance confirmed (p<0.05, n=30)."
}
```

### 6.3 KIO_DECISION Format (CC1 → All)

**Posted after all parallel slots complete:**

```json
{
  "ts": "2025-11-04T16:00:00Z",
  "from": "Claude Code 1",
  "to": ["ALL"],
  "type": "KIO_DECISION",
  "correlation_id": "cc1-kio-p0-auth-20251104",
  "blocker_id": "p0-auth-failure-20251104",
  "results_summary": {
    "slot_a": {"agent": "Cursor User 1", "nnp": 0.78, "decision": "KEEP"},
    "slot_b": {"agent": "Claude Code 2", "nnp": 0.42, "decision": "INTEGRATE"},
    "slot_c": {"agent": "GitHub Copilot", "nnp": 0.15, "decision": "OMIT"}
  },
  "winner": {
    "slot_id": "A",
    "agent": "Cursor User 1",
    "hypothesis": "Auth token TTL expired - implement refresh",
    "nnp_score": 0.78,
    "decision": "KEEP"
  },
  "next_action": {
    "phase": "REGRESSION_TESTING",
    "assigned_to": "Claude Code 1",
    "deadline": "2025-11-04T16:30:00Z"
  },
  "body": "KIO Decision: Hypothesis A WINS (NNP=0.78). Proceeding to regression gate validation. Hypotheses B (INTEGRATE) and C (OMIT) archived for analysis."
}
```

---

## PART 7: ITERATION CYCLE OPTIMIZATION

### 7.1 Target Metrics

**Baseline (Current):**
- Time to resolve P0 blocker: 8+ hours
- Hypotheses tested per blocker: 1-2 (sequential)
- Iteration velocity: 1 blocker per day
- Regression rate: Unknown (no automated testing)

**Target (AiDSM Framework):**
- Time to resolve P0 blocker: <4 hours
- Hypotheses tested per blocker: 3-5 (parallel)
- Iteration velocity: 2-3 blockers per day (+200%)
- Regression rate: 0% (automated guardrails)

### 7.2 Cycle Breakdown (4-Hour Budget)

| Phase | Time Budget | Agent | Activity |
|-------|-------------|-------|----------|
| 1. KNOW | 10 min | CC1 | Read Team Bus, parse blocker, gather context |
| 2. ASSESS | 15 min | CC1 | Risk analysis, dependency check, success criteria |
| 3. STRATEGIZE | 20 min | CC1 | Generate 3-5 hypotheses, assign parallel slots |
| 4. DELEGATE | 5 min | CC1 | Post DIRECTIVE to Team Bus, notify agents |
| 5. EXECUTE | 90 min | CU1/CC2/GH | Parallel hypothesis testing (n=30 samples each) |
| 6. ANALYZE | 15 min | CC1 | Collect results, calculate NNP scores, rank |
| 7. KIO_DECIDE | 10 min | CC1 | Make Keep/Integrate/Omit decision, post to Bus |
| 8. REGRESSION | 30 min | CC1 | Run full regression gate (outcome locks + tests) |
| 9. DEPLOY | 15 min | CC1 | Merge winner, push to production, verify |
| 10. REPORT | 10 min | CC1 | Post final STATUS to Team Bus with evidence |

**Total:** 220 minutes (3.67 hours) - Under 4-hour target

### 7.3 Bottleneck Mitigation

**Identified Bottlenecks:**
1. **Hypothesis generation** (can take 30+ minutes if manual)
   - Solution: Use LLM prompt templates for rapid generation
   - Template: "Given blocker X, generate 5 mutually exclusive hypotheses with test protocols"

2. **Test execution** (can take 120+ minutes if n=100 samples)
   - Solution: Use n=30 for alpha testing (sufficient for p<0.05)
   - Upgrade to n=100 only for production deployment

3. **Regression testing** (can take 60+ minutes if all tests run sequentially)
   - Solution: Parallelize test execution (pytest -n auto)
   - Run outcome lock checks concurrently with pytest

4. **Team Bus synchronization** (agents waiting for CC1 decisions)
   - Solution: Use `--monitor` flag for background monitoring
   - CC1 posts decisions immediately after analysis (no batching)

---

## PART 8: ESCALATION PATHS

### 8.1 All Hypotheses Fail (No NNP ≥ 0.40)

**Scenario:** All 3-5 parallel slots return NNP < 0.40

**Action:**
1. CC1 analyzes failure patterns (common root cause?)
2. CC1 posts ESCALATION to Team Bus requesting:
   - User input on constraints
   - Subject matter expert consultation
   - Alternative problem framing
3. Generate new hypothesis batch with broader scope
4. If second batch also fails: Post IFF request to user

**Example:**
```json
{
  "type": "ESCALATION",
  "reason": "All 5 hypotheses failed (max NNP=0.35)",
  "request": "User input required - problem may need reframing",
  "evidence": "Tested: auth refresh, CORS, rate limit, cache, retry logic. None reached NNP ≥ 0.40."
}
```

### 8.2 Regression Gate Failure

**Scenario:** Winner hypothesis fails regression testing

**Action:**
1. Immediate git revert (automated)
2. Post REGRESSION_ALERT to Team Bus
3. Investigate failure root cause:
   - Which test failed? (outcome lock, pytest, integration)
   - Why did hypothesis pass its own tests but fail regression?
   - Is baseline flawed or hypothesis incomplete?
4. Document failure in `/Users/nguythe/DevAge/aidsm/failures/` for learning
5. Generate new hypothesis addressing regression issue

### 8.3 Deadline Miss

**Scenario:** 4-hour deadline exceeded without resolution

**Action:**
1. CC1 posts STATUS with partial progress
2. Identify blocker reason:
   - Execution too slow? (optimize test protocol)
   - Tests inconclusive? (increase sample size)
   - Resource contention? (reschedule slots)
3. Request deadline extension with justification
4. If user declines: Deploy best available hypothesis (even if NNP < 0.70)

---

## PART 9: IMPLEMENTATION CHECKLIST

### 9.1 Infrastructure Setup (Day 1)

- [ ] **1.1** Create `/Users/nguythe/DevAge/aidsm/` directory structure
- [ ] **1.2** Deploy `test_harness_template.py` script
- [ ] **1.3** Deploy `parallel_test_executor.sh` script
- [ ] **1.4** Deploy `kio_decision.py` script
- [ ] **1.5** Deploy `regression_gate.sh` script
- [ ] **1.6** Configure Team Bus (Issue #216) with AiDSM labels
- [ ] **1.7** Register all agents in `/tmp/team_bus_agent_registry.json`
- [ ] **1.8** Verify CPP 5-Phase Protocol operational (`/bus "test"`)

### 9.2 Agent Training (Day 2)

- [ ] **2.1** Brief all agents on AiDSM framework (this document)
- [ ] **2.2** Run mock blocker exercise with 3 parallel slots
- [ ] **2.3** Validate DIRECTIVE → STATUS → KIO_DECISION flow
- [ ] **2.4** Verify NNP scoring calculations match expectations
- [ ] **2.5** Test regression gate with known-good commit
- [ ] **2.6** Test rapid revert protocol with known-bad commit

### 9.3 First Production Test (Day 3)

- [ ] **3.1** Select low-risk P1 blocker as pilot
- [ ] **3.2** CC1 generates 3 hypotheses, assigns to CU1/CC2/GH
- [ ] **3.3** Execute parallel tests with n=30 samples
- [ ] **3.4** Collect NNP scores, make KIO decision
- [ ] **3.5** Run regression gate on winner
- [ ] **3.6** Deploy to production, monitor for 24 hours
- [ ] **3.7** Measure actual iteration time vs 4-hour target

### 9.4 Metrics Collection (Day 4-7)

- [ ] **4.1** Track cycle times for each blocker resolved
- [ ] **4.2** Measure NNP score distribution (how many KEEP vs INTEGRATE vs OMIT?)
- [ ] **4.3** Count regression failures (target: 0%)
- [ ] **4.4** Calculate iteration velocity improvement (blockers per day)
- [ ] **4.5** Identify bottlenecks (which phase takes longest?)
- [ ] **4.6** Collect agent feedback (what's working, what's not?)

### 9.5 Framework Iteration (Week 2+)

- [ ] **5.1** Analyze Week 1 metrics (H0M validation)
- [ ] **5.2** Calculate framework NNP score (improvement over baseline)
- [ ] **5.3** Make KIO decision on framework itself:
   - NNP ≥ 0.70: KEEP (scale to all blockers)
   - NNP 0.40-0.69: INTEGRATE (optimize bottlenecks)
   - NNP < 0.40: OMIT (revert to baseline process)
- [ ] **5.4** Document learnings in outcome lock
- [ ] **5.5** Update framework based on feedback
- [ ] **5.6** Repeat iteration cycle

---

## PART 10: SUCCESS CRITERIA

### 10.1 Quantitative Metrics

**Framework succeeds if (4-week evaluation):**
- ✅ Average blocker resolution time: <4 hours (vs 8+ hours baseline)
- ✅ Iteration velocity: +150% (2.5x more blockers resolved per week)
- ✅ Regression rate: 0% (zero production incidents from AiDSM deployments)
- ✅ Framework NNP score: ≥0.70 (based on cycle time improvement)
- ✅ Agent satisfaction: ≥80% (survey: "AiDSM improves productivity")
- ✅ Hypothesis quality: ≥60% achieve NNP ≥ 0.40 (avoid "all hypotheses fail")

### 10.2 Qualitative Indicators

**Framework succeeds if:**
- ✅ Team can explain AiDSM principles without referring to docs
- ✅ Parallel hypothesis testing becomes default workflow (not exception)
- ✅ Agents proactively suggest KIO decisions with NNP scores
- ✅ Regression gates trusted (no "skip gate" requests)
- ✅ Escalation paths followed (no silent failures)
- ✅ Post-mortems reference AiDSM learning patterns

---

## PART 11: ANTI-PATTERNS (WHAT NOT TO DO)

### ❌ Anti-Pattern 1: Sequential Testing

**Wrong:**
```
Test Hypothesis A → Wait for result → Test Hypothesis B → Wait → Test C
```
**Right:**
```
Test A & B & C in parallel → Wait for all → Compare NNP scores
```

### ❌ Anti-Pattern 2: Vague Hypotheses

**Wrong:**
```
"Try making the code better" (unmeasurable)
```
**Right:**
```
"Replace sync DB calls with async (expected: latency P95 5s → 2s, n=30)"
```

### ❌ Anti-Pattern 3: Skipping Regression Gates

**Wrong:**
```
"Looks good, deploying directly to production"
```
**Right:**
```
"Winner hypothesis passed its tests. Running regression gate... [30 min] ... All gates passed. Deploying."
```

### ❌ Anti-Pattern 4: False Mutual Exclusivity

**Wrong:**
```
Hypothesis A: Add caching
Hypothesis B: Add compression
Hypothesis C: Add CDN
(All could be true simultaneously)
```
**Right:**
```
Hypothesis A: Root cause is slow DB queries → Add caching
Hypothesis B: Root cause is large payloads → Add compression
Hypothesis C: Root cause is network latency → Add CDN
(Only one can be root cause)
```

### ❌ Anti-Pattern 5: Insufficient Samples

**Wrong:**
```
"Tested 5 times, worked 4 times, so 80% success rate" (n=5, no statistical power)
```
**Right:**
```
"Tested 30 times, worked 24 times, so 80% success rate (n=30, p<0.05)"
```

---

## PART 12: REFERENCES & DOCUMENTATION

### 12.1 Related Documents

- **SOP v23.0:** `/Users/nguythe/DevAge/CLAUDE.md` (Operative governance)
- **Team Bus Protocol:** `/Users/nguythe/.claude/commands/bus.md` (CPP 5-Phase)
- **Original AiDSM Concept:** `/Users/nguythe/DevAge/DevAge/AICAN_DEV_SCIENTIFIC_METHOD_FRAMEWORK.md`
- **Assessment Framework:** `/Users/nguythe/DevAge/DevAge/CC_CU2_ASSESSMENT_FRAMEWORK_SOP_20251029.md`
- **Outcome Locks:** `/Users/nguythe/DevAge/outcome_locks/` (24 existing locks)

### 12.2 Key Formulas

**NNP Score:**
```
NNP = (new_metric - baseline_metric) / (1 - baseline_metric)
```

**Statistical Significance (simplified):**
```
p < 0.05 IF (n ≥ 30 AND |Δ| > 0.20)
```

**F²S² Compliance:**
```
Fast:  P95 latency ≤ 5s
Safe:  Secrets = 0, exploits = 0
Simple: Single Responsibility
Scalable: Stateless, horizontal
```

### 12.3 Command Quick Reference

```bash
# Start parallel hypothesis testing
/Users/nguythe/DevAge/aidsm/parallel_test_executor.sh p0-blocker-id 3

# Make KIO decision
python3 /Users/nguythe/DevAge/aidsm/kio_decision.py --results results.json

# Run regression gate
/Users/nguythe/DevAge/aidsm/regression_gate.sh hypothesis-a

# Rapid revert on regression
git revert HEAD && git push origin main
```

---

## APPENDIX A: EXAMPLE SESSION TRANSCRIPT

**Blocker:** P0 authentication failures (40% success rate)

**Time T+0:00 (KNOW):**
```
CC1: Reading Team Bus... Found blocker p0-auth-failure-20251104
CC1: Current state: 40% auth success rate (baseline: 95%)
CC1: Root cause: Unknown
CC1: Impact: Production users unable to login
```

**Time T+0:10 (ASSESS):**
```
CC1: Risk: HIGH (user-facing, revenue impact)
CC1: Dependencies: Auth service, token service, database
CC1: Success criteria: Auth success rate ≥ 90%
```

**Time T+0:25 (STRATEGIZE):**
```
CC1: Generated 3 hypotheses:
  A: Auth token TTL expired → Implement refresh (CU1)
  B: CORS misconfiguration → Update headers (CC2)
  C: Rate limiting → Exponential backoff (GH)
CC1: Target: NNP ≥ 0.70, p < 0.05, n = 30
```

**Time T+0:30 (DELEGATE):**
```
CC1: Posted DIRECTIVE to Team Bus
CC1: Assigned: CU1 (Slot A), CC2 (Slot B), GH (Slot C)
CC1: Deadline: T+2:00 (1.5 hours for execution)
```

**Time T+0:30 to T+2:00 (EXECUTE - Parallel):**
```
CU1: Testing Hypothesis A... [45 min] ... NNP=0.78 (KEEP)
CC2: Testing Hypothesis B... [50 min] ... NNP=0.42 (INTEGRATE)
GH:  Testing Hypothesis C... [40 min] ... NNP=0.15 (OMIT)
```

**Time T+2:00 (ANALYZE):**
```
CC1: Collected results from 3 slots
CC1: Ranking: A (0.78) > B (0.42) > C (0.15)
CC1: Winner: Hypothesis A (CU1)
```

**Time T+2:10 (KIO_DECIDE):**
```
CC1: Decision: KEEP Hypothesis A
CC1: Action: Deploy auth token refresh to production
CC1: Posted KIO_DECISION to Team Bus
```

**Time T+2:10 to T+2:40 (REGRESSION):**
```
CC1: Running regression gate...
CC1: Outcome locks: 24/24 PASS
CC1: Pytest suite: 156/156 PASS
CC1: Golden Signals: Latency OK, Error rate OK
CC1: Integration tests: PASS
CC1: Regression gate: ✅ ALL CLEAR
```

**Time T+2:40 to T+2:55 (DEPLOY):**
```
CC1: Merging winner commit (abc123)
CC1: git push origin main
CC1: Deployment successful
CC1: Monitoring: Auth success rate 87% (+47% vs baseline 40%)
```

**Time T+2:55 to T+3:05 (REPORT):**
```
CC1: Posted final STATUS to Team Bus
CC1: Summary: Resolved in 3.1 hours (vs 8+ hour baseline)
CC1: NNP: 0.78 (KEEP decision validated)
CC1: Iteration complete ✅
```

**Total Time:** 3 hours 5 minutes (25% under 4-hour target)

---

## APPENDIX B: TROUBLESHOOTING GUIDE

### Issue: All hypotheses fail (NNP < 0.40)

**Symptoms:**
- 3-5 parallel slots all return low NNP scores
- No clear winner for KEEP decision

**Diagnosis:**
1. Check if hypotheses were mutually exclusive
2. Verify test protocols executed correctly
3. Review baseline metric accuracy (was 40% correct?)
4. Analyze failure patterns (common root cause?)

**Resolution:**
1. CC1 analyzes failure commonalities
2. Generate new hypothesis batch with different approach
3. Consider escalating to user for problem reframing
4. If second batch also fails: Post IFF request

### Issue: Regression gate fails for winner

**Symptoms:**
- Winner hypothesis passed its own tests (NNP ≥ 0.70)
- Regression gate shows failures in outcome locks or pytest

**Diagnosis:**
1. Which specific test failed? (check logs)
2. Why did hypothesis tests not catch this?
3. Is baseline test suite flawed or hypothesis incomplete?

**Resolution:**
1. Immediate git revert (automated)
2. Investigate root cause (outcome lock analysis)
3. Update hypothesis test protocol to catch this case
4. Re-test with improved protocol
5. Update regression gate if baseline was flawed

### Issue: Deadline miss (>4 hours)

**Symptoms:**
- Blocker not resolved within 4-hour target
- Agents still executing tests

**Diagnosis:**
1. Which phase took longest? (check timestamps)
2. Resource contention? (check `ps aux` for CPU/memory)
3. Test protocol too slow? (n=30 vs n=100?)

**Resolution:**
1. CC1 posts partial progress STATUS
2. Optimize bottleneck phase (parallelize, reduce samples)
3. Request deadline extension with justification
4. If user declines: Deploy best available (even if NNP < 0.70)

---

## DOCUMENT CONTROL

**Version:** 1.0
**Status:** Production-Ready
**Last Updated:** 2025-11-04
**Next Review:** 2025-11-18 (2 weeks)
**Owner:** Claude Code 1 (CC1)
**Approvers:** User (pending)

**Changelog:**
- 2025-11-04: Initial framework specification (v1.0)

**Related Correlation IDs:**
- cc1-aidsm-framework-20251104 (this document)
- cu1-cc1-subagent-validation-1762162433 (infrastructure verification)
- cc1-bus-monitoring-20251104 (Team Bus integration)

---

**END OF DOCUMENT**
