# MergeProof Internal Case Study - Client Intake

**Client:** A-iCan/AiCan_2.0 (Internal - "Client 0")  
**Date:** 2025-11-20  
**Audit Type:** UltraAudit/MergeProof Internal System Health  
**Scope:** Monetization automation, CI/pruner pipeline, daily execution loop

---

## Current Pains

### 1. Script Reliability Issues
- **Autopilot fails on first stage (CONFIG)**: Schema mismatch between validator and actual YAML structure
  - Validator expects: `mergeproof.experiments` (nested)
  - YAML has: `experiments` (flat at root)
  - Sprint engine is flexible (checks both), but validator is strict
  - **Impact**: Daily autopilot cannot run, blocking monetization loop

### 2. Scientific Pruner Git Worktree Issues
- **All PR checkouts fail**: Pruner tries to checkout PR branches but they don't exist locally
  - Error: "git checkout <branch> failed: Failed after 2 retries"
  - **Impact**: Pruner cannot actually test PRs, only comments on them
  - **Root cause**: Branches exist on GitHub but not in local repo (need `git fetch` or worktree setup)

### 3. Schema Inconsistency Across Tools
- **Multiple tools expect different YAML structures**:
  - `check_monetization_config.py`: Requires `mergeproof.experiments`
  - `monetization_sprint.py`: Accepts both `mergeproof.experiments` OR `experiments`
  - `mergeproof_monetization_gate.py`: Unknown (needs verification)
  - **Impact**: Tools fail silently or with confusing errors

### 4. Daily Loop Friction
- **No single reliable entrypoint**: Multiple scripts, unclear execution order
- **Manual intervention required**: Scripts fail, need debugging before daily work can proceed
- **Time cost**: Estimated 45-90 minutes/day to get everything running (when it works)

---

## Constraints

- **Solo dev**: Limited time, need to prioritize revenue work
- **GitHub Actions disabled**: Must use offline Scientific Gate
- **Feature branch workflow**: Changes on `cursor/improve-offerslotengine`, not yet merged
- **Limited testing**: Some scripts work in isolation but fail in orchestration

---

## Desired 30-60 Day Outcome

### Internal System Health
- **0-1 days/week with critical breakage** (down from 4-7 days/week)
- **10-20 minutes/day** to run full daily loop (down from 45-90 minutes)
- **Single reliable entrypoint**: `run_daily_systems.sh` works consistently

### External Monetization Behavior
- **30+ outreach emails/day** (from current 0-5/day)
- **1-2 paying audit clients** closed
- **Less time debugging, more time doing outreach**

### Case Study Deliverable
- **Before/after metrics** showing internal friction reduction
- **Public case study** demonstrating MergeProof value on our own system
- **Proof point** for UltraAudit sales conversations

---

## Success Criteria

1. **Autopilot runs end-to-end** without manual fixes
2. **Scientific Pruner can actually test PRs** (or gracefully skip if branches unavailable)
3. **Schema consistency** across all monetization tools
4. **Measurable improvement** in daily loop execution time
5. **Case study document** ready for external sharing

---

## Timeline

- **Week 1**: Run audit, identify 3-5 high-leverage fixes, implement fixes
- **Week 2**: Measure improvements, finalize case study document
- **Week 3+**: Use case study in outbound sales conversations

**Critical guardrail**: Do NOT let this delay outbound. Run audit in parallel with sending emails.

