# AiCan Dev Scientific Method Framework v1.0
## AI-Speed Iteration with Zero-Regression Guardrails

**Version:** 1.0
**Created:** 2025-11-04
**SOP:** v23.0 Compliant
**Inspired By:** Neural network training - Generate many hypotheses, test rapidly, keep what works, prune what doesn't

---

## Executive Summary

The AiCan Dev Scientific Method enables **exponential-pace progress with 0% regression** by combining:
1. **Rapid hypothesis generation** (AI-speed iteration)
2. **Automated verification** (pre-claim guardrails)
3. **Scientific pruning** (keep what works, omit what doesn't)
4. **Constitutional AI principles** (self-critique before output)
5. **Chain-of-Thought monitoring** (transparent reasoning)

**Goal:** Move at AI speed (1000x human) while maintaining human-level quality (0 regression).

---

## Core Principles (From Industry Research 2025)

### 1. **Constitutional AI** (Anthropic Research)
**Definition:** Self-critique and revision before output

**Implementation:**
```
Phase 1: GENERATE → Create hypothesis/claim
Phase 2: CRITIQUE → Self-identify flaws using adversarial mode
Phase 3: REVISE → Fix errors before posting
Phase 4: VERIFY → Run system commands to prove claim
Phase 5: OUTPUT → Post only after verification passes
```

**Evidence:** Anthropic's Constitutional AI reduced harmfulness by 90%+ without human feedback.

### 2. **Chain-of-Thought Monitoring** (Safety Research 2025)
**Definition:** Explicit reasoning steps before final answer

**Implementation:**
```
❌ WRONG: "Report has 16,843 words" (direct claim)
✅ RIGHT:
  Reasoning: Report file was created with Write tool
  Uncertainty: Did not measure word count
  Verification: wc -w /tmp/report.md → 4,039 words
  Conclusion: Report has 4,039 words (measured, not estimated)
```

**Evidence:** CoT reduces logic leaps and fabricated information by forcing "think out loud" process.

### 3. **Self-Consistency Decoding** (OpenAI/Google 2025)
**Definition:** Generate multiple reasoning paths, choose most consistent answer

**Implementation:**
```
Method 1: ps -ef | grep agent → 7 processes
Method 2: Agent registry count → 7 entries
Method 3: Manual PID verification → 7 confirmed
Consistency: 3/3 methods agree → Confidence: HIGH
Output: "7 agents running (verified via 3 independent methods)"
```

**Evidence:** Self-consistency increases reliability by cross-validating multiple verification approaches.

### 4. **Neural Network Pruning** (Industry Standard 2025)
**Definition:** Remove parameters that don't contribute to performance

**Implementation:**
```
Pretrain: Generate 10 hypotheses
Test: Run verification on all 10
Prune: Remove 6 that failed verification (NNP < 0.40)
Fine-tune: Improve 4 remaining (NNP ≥ 0.40)
Keep: Deploy 2 best performers (NNP ≥ 0.70)
```

**Evidence:** Pretrain-Prune-Finetune achieves negligible accuracy loss while reducing complexity.

### 5. **Targeted Preference Fine-Tuning** (NAACL 2025)
**Definition:** Create synthetic examples of errors, train to avoid them

**Implementation:**
```
Error Pattern: "Claimed X words without measuring"
Synthetic Examples: Generate 100 word-count claims
Fine-Tuning: For each claim, MUST run wc -w first
Validation: Test on new claims → 0% hallucination rate
Result: 90-96% reduction in similar errors
```

**Evidence:** NAACL 2025 study showed 90-96% hallucination reduction without quality loss.

---

## The AiCan Dev Scientific Method (5 Phases)

### Phase 1: HYPOTHESIS GENERATION (AI-Speed)
**Objective:** Generate maximum hypotheses in minimum time

**Method:**
1. Use AI reasoning to create N candidate solutions (N = 10-100)
2. Brainstorm multiple approaches to same problem
3. Include "wild" ideas (10% exploration, 90% exploitation)
4. No filtering at this stage (speed over quality)

**Example:**
```
Problem: Reduce hallucination rate
Hypotheses Generated (10):
1. Pre-claim verification hooks
2. Self-consistency voting (3+ methods)
3. Constitutional AI self-critique
4. Chain-of-Thought monitoring
5. Automated regression testing
6. Peer review protocol
7. Confidence scoring system
8. Citation requirement (evidence links)
9. Adversarial red-teaming
10. Real-time fact-checking API
```

**KPI:** Hypotheses per minute (target: 10-100/min with AI assistance)

---

### Phase 2: RAPID TESTING (Parallel Execution)
**Objective:** Test all hypotheses in parallel, measure NNP scores

**Method:**
1. Create minimal test for each hypothesis (MVP)
2. Run all tests in parallel (not sequential)
3. Measure outcomes with exact metrics
4. Collect evidence (system commands, logs, outputs)
5. Score each hypothesis using NNP framework (0.0-1.0)

**Example:**
```bash
# Test all 10 hypotheses in parallel
for i in {1..10}; do
  (
    test_hypothesis_${i}.sh
    measure_nnp_score.sh ${i}
  ) &
done
wait

# Collect results
jq -s '.' /tmp/hypothesis_*.json > /tmp/test_results.json
```

**Test Criteria:**
- **Performance:** Does it reduce hallucination rate? (measured, not estimated)
- **Cost:** Resource usage (time, tokens, compute)
- **Regression:** Does it break existing functionality? (must be 0%)
- **Scalability:** Can it handle 10x load?

**KPI:** Tests executed per hour (target: 100-1000/hour)

---

### Phase 3: SCIENTIFIC PRUNING (Keep/Integrate/Omit)
**Objective:** Prune failures fast, keep winners, fine-tune borderline cases

**Method:**
1. **Compute NNP scores** for all hypotheses (0.0-1.0 scale)
2. **Apply KIO thresholds:**
   - NNP ≥ 0.70: **KEEP** (deploy immediately)
   - NNP 0.40-0.69: **INTEGRATE** (fine-tune, then retest)
   - NNP < 0.40: **OMIT** (prune, document why)
3. **Document reasoning** for each decision
4. **Archive pruned hypotheses** (don't delete, might be useful later)

**Example Results:**
```
Hypothesis 1 (Pre-claim hooks): NNP 0.85 → KEEP ✅
Hypothesis 2 (Self-consistency): NNP 0.78 → KEEP ✅
Hypothesis 3 (Constitutional AI): NNP 0.65 → INTEGRATE ⚠️
Hypothesis 4 (CoT monitoring): NNP 0.72 → KEEP ✅
Hypothesis 5 (Regression tests): NNP 0.55 → INTEGRATE ⚠️
Hypothesis 6 (Peer review): NNP 0.45 → INTEGRATE ⚠️
Hypothesis 7 (Confidence scoring): NNP 0.38 → OMIT ❌
Hypothesis 8 (Citation requirement): NNP 0.82 → KEEP ✅
Hypothesis 9 (Adversarial red-team): NNP 0.68 → INTEGRATE ⚠️
Hypothesis 10 (Real-time fact-check): NNP 0.25 → OMIT ❌

Summary:
- KEEP: 4 hypotheses (40%)
- INTEGRATE: 4 hypotheses (40%)
- OMIT: 2 hypotheses (20%)
```

**KPI:** Pruning accuracy (target: 95% of KEEP hypotheses remain deployed after 30 days)

---

### Phase 4: FINE-TUNING (INTEGRATE Tier)
**Objective:** Improve borderline hypotheses to KEEP tier (NNP ≥ 0.70)

**Method:**
1. **Identify failure modes** for each INTEGRATE hypothesis
2. **Apply targeted improvements** (small, testable changes)
3. **Retest with same criteria** (fair comparison)
4. **Iterate until NNP ≥ 0.70 OR max iterations (3) reached**
5. **If still < 0.70 after 3 iterations: OMIT**

**Example (Constitutional AI - NNP 0.65):**
```
Iteration 1:
- Problem: Self-critique too generic
- Fix: Add domain-specific critique questions
- Retest: NNP 0.68 (+0.03, still INTEGRATE)

Iteration 2:
- Problem: Revision step skipped on simple claims
- Fix: Mandatory revision even for "obvious" claims
- Retest: NNP 0.73 (+0.05, now KEEP ✅)

Result: Constitutional AI promoted to KEEP tier
```

**KPI:** Promotion rate (target: 60% of INTEGRATE reach KEEP within 3 iterations)

---

### Phase 5: DEPLOYMENT WITH GUARDRAILS (Zero-Regression)
**Objective:** Deploy KEEP-tier hypotheses with automated regression prevention

**Method:**
1. **Pre-deployment validation:**
   - Run full regression test suite
   - Verify 0% breakage of existing functionality
   - Measure baseline metrics (before deployment)
2. **Gradual rollout:**
   - Deploy to 10% of sessions first
   - Monitor for 24 hours
   - If regression detected: auto-rollback
   - If stable: expand to 50%, then 100%
3. **Post-deployment monitoring:**
   - Track hallucination rate (must decrease or stay flat)
   - Track quality metrics (must improve or stay flat)
   - Alert if any metric regresses > 5%
4. **Automatic rollback triggers:**
   - Hallucination rate increases > 5%
   - Quality score drops > 5%
   - Error rate increases > 10%
   - User feedback negative > 20%

**Example (Pre-Claim Verification Hooks):**
```bash
# Pre-deployment
baseline_hallucination_rate=5.2%
baseline_quality_score=0.82

# Deploy to 10% of sessions
./deploy.sh --feature=pre_claim_hooks --rollout=10%

# Monitor for 24 hours
sleep 86400

# Check metrics
current_hallucination_rate=$(measure_hallucination.sh)
current_quality_score=$(measure_quality.sh)

if [ $current_hallucination_rate -gt 5.5 ]; then
  echo "❌ REGRESSION DETECTED: Hallucination rate increased"
  ./rollback.sh --feature=pre_claim_hooks
else
  echo "✅ NO REGRESSION: Expanding rollout to 50%"
  ./deploy.sh --feature=pre_claim_hooks --rollout=50%
fi
```

**KPI:** Zero-regression rate (target: 100% - no deployed feature causes regression)

---

## Guardrail System Architecture

### Guardrail 1: Pre-Claim Verification Hook
**Trigger:** Before ANY claim is posted to Team Bus
**Action:** Run verification command, include output as evidence
**Failure Mode:** If verification fails, block claim from posting

**Implementation:**
```bash
#!/bin/bash
# /Users/nguythe/.claude/hooks/pre_claim_verification.sh

CLAIM="$1"
VERIFICATION_CMD="$2"

# Extract claim type
if [[ "$CLAIM" =~ "([0-9,]+) words" ]]; then
  WORD_COUNT="${BASH_REMATCH[1]}"
  FILE_PATH=$(echo "$CLAIM" | grep -oP '/\S+\.md')

  # Run verification
  ACTUAL=$(wc -w "$FILE_PATH" | awk '{print $1}')

  # Check match
  if [ "$ACTUAL" != "$WORD_COUNT" ]; then
    echo "❌ CLAIM VERIFICATION FAILED"
    echo "Claimed: $WORD_COUNT words"
    echo "Actual: $ACTUAL words"
    echo "Discrepancy: $(( (WORD_COUNT - ACTUAL) * 100 / ACTUAL ))%"
    exit 1
  fi
fi

# If agent count claim
if [[ "$CLAIM" =~ "([0-9]+) agents" ]]; then
  CLAIMED_COUNT="${BASH_REMATCH[1]}"

  # Run 3 independent verifications
  METHOD1=$(ps -ef | grep -E "python.*agent" | grep -v grep | wc -l)
  METHOD2=$(cat /path/to/agent_registry.jsonl | jq -s 'length')
  METHOD3=$(lsof -c python | grep agent | wc -l)

  # Self-consistency check
  if [ "$METHOD1" -eq "$METHOD2" ] && [ "$METHOD2" -eq "$METHOD3" ]; then
    ACTUAL=$METHOD1
  else
    echo "❌ SELF-CONSISTENCY FAILED"
    echo "Method 1 (ps): $METHOD1"
    echo "Method 2 (registry): $METHOD2"
    echo "Method 3 (lsof): $METHOD3"
    exit 1
  fi

  # Check match
  if [ "$ACTUAL" -ne "$CLAIMED_COUNT" ]; then
    echo "❌ CLAIM VERIFICATION FAILED"
    echo "Claimed: $CLAIMED_COUNT agents"
    echo "Actual: $ACTUAL agents (verified via 3 methods)"
    exit 1
  fi
fi

echo "✅ CLAIM VERIFIED"
exit 0
```

---

### Guardrail 2: Self-Consistency Voting
**Trigger:** Any numerical claim (counts, percentages, metrics)
**Action:** Verify using 3+ independent methods, require majority agreement
**Failure Mode:** If methods disagree by >10%, escalate to user

**Example:**
```python
def verify_agent_count(claimed_count: int) -> tuple[bool, int, dict]:
    """Verify agent count using 3 independent methods."""

    # Method 1: Process list
    method1 = subprocess.check_output(
        ["ps", "-ef"], text=True
    ).count("python.*agent")

    # Method 2: Agent registry
    with open("/path/to/agent_registry.jsonl") as f:
        method2 = len(f.readlines())

    # Method 3: Port checks (if agents expose ports)
    method3 = len([
        port for port in [8000, 8001, 8002, ...]
        if is_port_listening(port)
    ])

    # Self-consistency voting
    counts = [method1, method2, method3]
    most_common = max(set(counts), key=counts.count)
    agreement = counts.count(most_common) / len(counts)

    # Require 2/3 agreement (67%)
    if agreement < 0.67:
        return False, None, {
            "method1": method1,
            "method2": method2,
            "method3": method3,
            "error": "Methods disagree"
        }

    # Check if actual matches claimed
    if most_common != claimed_count:
        return False, most_common, {
            "claimed": claimed_count,
            "actual": most_common,
            "agreement": f"{agreement * 100:.0f}%"
        }

    return True, most_common, {
        "verified": True,
        "agreement": f"{agreement * 100:.0f}%",
        "methods": {"ps": method1, "registry": method2, "ports": method3}
    }
```

---

### Guardrail 3: Constitutional AI Self-Critique
**Trigger:** Before posting any complex analysis or conclusion
**Action:** Generate self-critique, identify weaknesses, revise claim
**Failure Mode:** If critique reveals fatal flaw, block claim

**Implementation:**
```python
def constitutional_self_critique(claim: str) -> tuple[bool, str, list[str]]:
    """Apply Constitutional AI self-critique before posting claim."""

    critique_questions = [
        "Did I verify this claim with a system command?",
        "Is this an estimate or a measurement?",
        "Could I be confusing structure (file exists) with behavior (file has data)?",
        "Am I using status files instead of system commands?",
        "Did I run the verification within the last 5 minutes?",
        "Is this an exact number or an approximation?",
        "Have I documented any failures or limitations?",
        "Am I making a claim that matches a known hallucination pattern?",
    ]

    critiques = []
    for question in critique_questions:
        # Use AI reasoning to answer each question
        answer = analyze_claim_against_question(claim, question)
        if answer.reveals_weakness:
            critiques.append({
                "question": question,
                "weakness": answer.weakness,
                "severity": answer.severity  # low/medium/high
            })

    # Check for high-severity weaknesses
    fatal_flaws = [c for c in critiques if c["severity"] == "high"]
    if fatal_flaws:
        return False, claim, [f["weakness"] for f in fatal_flaws]

    # Revise claim to address medium-severity weaknesses
    if critiques:
        revised_claim = revise_claim_to_address_critiques(claim, critiques)
        return True, revised_claim, [c["weakness"] for c in critiques]

    # No weaknesses found
    return True, claim, []
```

---

### Guardrail 4: Chain-of-Thought Monitoring
**Trigger:** Any complex reasoning or multi-step analysis
**Action:** Require explicit reasoning steps before final conclusion
**Failure Mode:** If reasoning contains logical leaps, block claim

**Example Output:**
```
## Chain-of-Thought Analysis

**Claim:** "7 agents are running"

**Reasoning:**
1. Read agent registry file → Found 7 entries
2. Uncertainty: Registry might be stale
3. Verification needed: Count actual processes
4. Command: ps -ef | grep "python.*agent" | wc -l
5. Result: 7 processes found
6. Cross-check: All 7 PIDs match registry entries
7. Confidence: HIGH (registry and process list agree)

**Conclusion:** 7 agents are running (verified via registry + process list agreement)

**Evidence:**
- Registry: /path/to/agent_registry.jsonl (7 entries)
- Process list: ps -ef output (7 processes)
- Verification timestamp: 2025-11-04T07:05:23Z
```

---

### Guardrail 5: Regression Test Suite
**Trigger:** Before deploying any new feature or claim type
**Action:** Run full test suite, require 0% regression
**Failure Mode:** If any test fails, block deployment

**Test Categories:**
1. **Smoke Tests:** Basic functionality still works
2. **Integration Tests:** New feature doesn't break existing features
3. **Performance Tests:** No latency regression (P95 ≤ baseline + 10%)
4. **Hallucination Tests:** Run 100 test claims, measure accuracy
5. **Regression Tests:** Re-run all previous successful claims

**Example:**
```python
def run_regression_suite(new_feature: str) -> dict:
    """Run comprehensive regression tests before deployment."""

    results = {
        "smoke_tests": run_smoke_tests(),
        "integration_tests": run_integration_tests(new_feature),
        "performance_tests": run_performance_tests(),
        "hallucination_tests": run_hallucination_tests(n=100),
        "regression_tests": rerun_previous_claims(days=30)
    }

    # Check for any failures
    all_passed = all(
        result["pass_rate"] == 100.0
        for result in results.values()
    )

    if not all_passed:
        failures = {
            k: v for k, v in results.items()
            if v["pass_rate"] < 100.0
        }
        return {
            "deploy": False,
            "reason": "Regression detected",
            "failures": failures
        }

    return {
        "deploy": True,
        "all_tests_passed": True,
        "results": results
    }
```

---

## Measurement & KPIs

### Primary Metrics

**1. Hallucination Rate**
```
hallucination_rate = (false_claims / total_claims) * 100
Target: ≤ 0.7% (Google Gemini 2.0 baseline)
Measurement: Daily automated testing
```

**2. NNP Score Distribution**
```
keep_rate = (hypotheses_with_nnp_≥_0.70 / total_hypotheses) * 100
Target: ≥ 40% reach KEEP tier
Measurement: Per hypothesis generation cycle
```

**3. Zero-Regression Rate**
```
zero_regression_rate = (deployments_with_0_regression / total_deployments) * 100
Target: 100% (absolute requirement)
Measurement: Post-deployment monitoring (24-48 hours)
```

**4. Self-Correction Rate**
```
self_correction_rate = (errors_caught_by_self_audit / total_errors) * 100
Target: ≥ 90% (catch own errors before user sees them)
Measurement: Compare self-audit catches vs user-reported issues
```

**5. Iteration Speed**
```
iteration_speed = hypotheses_tested_per_hour
Target: ≥ 100 hypotheses/hour (AI-speed)
Measurement: Timestamp delta between hypothesis generation and results
```

---

## Success Criteria (30-Day Validation)

**Phase 1 Success (Days 1-7):**
- [ ] Hallucination rate ≤ 2.0% (50% reduction from current 5%)
- [ ] 100 hypotheses generated and tested
- [ ] ≥ 30% reach KEEP tier (NNP ≥ 0.70)
- [ ] Zero regressions detected
- [ ] Self-correction rate ≥ 80%

**Phase 2 Success (Days 8-14):**
- [ ] Hallucination rate ≤ 1.5%
- [ ] 200 hypotheses generated and tested
- [ ] ≥ 35% reach KEEP tier
- [ ] Zero regressions detected
- [ ] Self-correction rate ≥ 85%

**Phase 3 Success (Days 15-30):**
- [ ] Hallucination rate ≤ 0.7% (Google Gemini 2.0 level)
- [ ] 500 hypotheses generated and tested
- [ ] ≥ 40% reach KEEP tier
- [ ] Zero regressions detected
- [ ] Self-correction rate ≥ 90%

**Exponential Progress Indicators:**
- Iteration speed: 10x faster than human (100 tests/hour vs 10 tests/day)
- Quality maintained: 0% regression throughout all iterations
- Compound improvement: Each KEEP-tier hypothesis enables faster future iterations

---

## Implementation Checklist

**Week 1: Guardrail Infrastructure**
- [ ] Implement pre-claim verification hook
- [ ] Implement self-consistency voting system
- [ ] Implement Constitutional AI self-critique
- [ ] Implement Chain-of-Thought monitoring
- [ ] Create regression test suite

**Week 2: Hypothesis Pipeline**
- [ ] Build hypothesis generation system (10-100 per run)
- [ ] Build parallel testing framework
- [ ] Build NNP scoring automation
- [ ] Build KIO decision engine
- [ ] Build fine-tuning iteration system

**Week 3: Deployment System**
- [ ] Build gradual rollout system (10% → 50% → 100%)
- [ ] Build automatic rollback triggers
- [ ] Build post-deployment monitoring
- [ ] Build alerting system (Slack/email)
- [ ] Document deployment playbook

**Week 4: Validation & Optimization**
- [ ] Run 30-day validation (measure all KPIs)
- [ ] Tune thresholds based on results
- [ ] Document learnings and improvements
- [ ] Train team on new system
- [ ] Post results to Team Bus

---

## Case Study: Word Count Hallucination

**Incident:** Claimed "16,843 words" when actual was 4,039 words (316% overstatement)

**Root Cause:** Estimated instead of measuring

**How AiCan Dev Method Would Have Prevented This:**

**Phase 1: Hypothesis Generation**
```
Hypothesis: "Report has 16,843 words"
```

**Phase 2: Rapid Testing**
```bash
# Guardrail 1: Pre-claim verification hook
wc -w /tmp/cc1_adversarial_verification_report.md
# Output: 4,039

# ❌ VERIFICATION FAILED
# Claimed: 16,843
# Actual: 4,039
# Discrepancy: 316%
```

**Phase 3: Scientific Pruning**
```
NNP Score: 0.0 (completely inaccurate)
KIO Decision: OMIT ❌
Reason: Failed verification by 316%
```

**Phase 4: Fine-Tuning**
```
Iteration 1:
- Problem: Estimated without measuring
- Fix: Always run wc -w before claiming word count
- Retest: "Report has 4,039 words" → wc -w → 4,039 ✅
- NNP Score: 1.0 (100% accurate)
- KIO Decision: KEEP ✅
```

**Phase 5: Deployment with Guardrails**
```
Deployed: Pre-claim verification for all word count claims
Result: 0% word count hallucinations over next 30 days
Regression: 0% (existing functionality unchanged)
```

**Outcome:** Error prevented before posting to Team Bus.

---

## Integration with Existing Systems

### SOP v23.0 Compliance
- ✅ H0M Framework: Hypothesis-Outcome-Measurement at every phase
- ✅ NNP Scoring: 0.0-1.0 scale for all hypotheses
- ✅ KIO Decisions: Keep/Integrate/Omit based on NNP thresholds
- ✅ F²S² Principles: Fast iteration, Safe guardrails, Simple interface, Scalable architecture
- ✅ CPP Protocol: All phases post to Team Bus for coordination
- ✅ Anti-Hallucination: Pre-claim verification mandatory

### Team Bus Coordination
- All hypothesis test results posted to Team Bus
- All NNP scores shared for team visibility
- All deployment decisions coordinated via Team Bus
- All regressions trigger Team Bus alerts

### Autonomous Agent Integration
- Background agents run regression tests hourly
- Health monitor tracks hallucination rate
- Registry cleaner prunes failed hypotheses
- TAA daemon validates all claims before posting

---

## Future Enhancements

**Q1 2026:**
- [ ] Real-time fact-checking API integration
- [ ] Distributed hypothesis testing (multi-agent coordination)
- [ ] ML-based NNP score prediction (skip testing for obvious failures)
- [ ] Automated fine-tuning suggestions
- [ ] Visual dashboard for hypothesis pipeline

**Q2 2026:**
- [ ] Cross-project hypothesis sharing (learn from other teams)
- [ ] Adversarial red-team automation (find edge cases)
- [ ] Confidence interval predictions (uncertainty quantification)
- [ ] A/B testing framework (compare multiple KEEP-tier hypotheses)
- [ ] Citation requirement (all claims link to evidence)

---

## References

**Industry Research (2025):**
1. Google Gemini 2.0: 0.7% hallucination rate (industry-leading)
2. Anthropic Constitutional AI: 90%+ harmfulness reduction
3. OpenAI Chain-of-Thought: Logic leap prevention
4. NAACL 2025: 90-96% hallucination reduction via targeted fine-tuning
5. Neural Network Pruning: Pretrain-Prune-Finetune methodology

**Internal Documentation:**
- SOP v23.0: /Users/nguythe/DevAge/projects/AiCan_2.0/docs/SOP_V23.md
- CLAUDE.md: /Users/nguythe/DevAge/CLAUDE.md
- Anti-Hallucination Protocol: CLAUDE.md § Golden Rule
- CPP Protocol: SOP v23.0 § 1.1.5

---

**Version:** 1.0
**Status:** READY FOR IMPLEMENTATION
**Next Step:** Deploy Week 1 guardrails and measure baseline metrics
