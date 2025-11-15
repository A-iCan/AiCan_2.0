# H60: AiDSM Enforcement Workflow Analysis (KASD + H0M + KIO Framework)

**Hypothesis ID**: H60
**Session**: claude/implement-aidsm-enforcement-workflow-01ML1wd5bVVe9PnMJpotTqzy
**Date**: 2025-11-15
**Framework**: KASD + H0M + KIO
**Status**: Analysis Complete

---

## KASD Framework Analysis

### K - KNOW (Context, Constraints, Current State)

**Current State Assessment:**
- ✅ Existing `aidsm_enforcement.yml` with 4 jobs (preflight, schema, experiment, governance)
- ✅ PLATFORM_MODEL.md defines 3-layer architecture (DevApp/DevAge/Infra)
- ✅ PRECONDITION_GUARDS.md defines 8 guard types
- ❌ READ_PROJECT_SPECIFICATION.md does NOT exist
- ❌ monetization/ directory does NOT exist
- ⚠️  Current workflow: mix of hard blocks (repo/branch) + soft warnings (schema/experiments)

**Industry Research (2025):**

1. **Google SAIF** (updated Feb 2025):
   - 6 core elements: security foundations, detection/response, automated defenses, harmonized controls, adapted controls, contextualized risks
   - Governance committee with RACI matrix
   - Organizational Policy Service for enforcement
   - Holistic design-to-deployment approach

2. **Salesforce Einstein Trust Layer / Agentforce**:
   - Zero data retention policy
   - Data masking for PII/PCI/PHI
   - Agent Testing Center (sandbox)
   - Immutable audit trail (Data 360)
   - Human-in-the-loop for most use cases
   - Shared responsibility: permissions, data, usage

3. **AWS/Azure MLOps**:
   - SageMaker Clarify: bias/explainability reports
   - Model Monitor: drift detection
   - ISO/IEC 42001 certification
   - Azure Policy + Purview: automated enforcement
   - EU AI Act support

4. **GitHub Required Workflows** (Nov 2025):
   - Organization rulesets for centralized control
   - Version locking (branch/tag/SHA)
   - Bypass lists for "break glass"
   - Impact evaluation before enforcement
   - Required review by specific teams

**Constraints:**
- Must NOT break current CI (audit mode first)
- Must align with SOP v25.1 (KASD, H0M, KIO, F²S²)
- Must support rapid experimentation (H/E/X pattern)
- Must prevent regression (0 regression principle)
- Workflow must be organization-wide required workflow

---

### A - ASSESS (Risks, Dependencies, Impact Analysis)

**Risks:**

1. **Premature Optimization Risk** (HIGH)
   - Proposal enforces Read/monetization coupling
   - Problem: Read spec and monetization/ don't exist yet
   - Impact: Immediate CI failures on all PRs
   - Mitigation: Omit until artifacts exist

2. **False Positive Risk** (MEDIUM)
   - Strict hypothesis tag enforcement (Hxx in title)
   - Problem: Not all PRs are hypothesis-driven (e.g., chores, deps)
   - Impact: Developer friction, bypass culture
   - Mitigation: Distinguish commit types (feat/fix/chore)

3. **Audit Trail Overhead** (LOW)
   - Proposal logs JSON to CI output
   - Problem: Not queryable, gets lost in logs
   - Impact: Audit trail exists but unusable
   - Mitigation: Consider GitHub Issue comment or artifact upload

4. **Complexity Risk** (MEDIUM)
   - Proposal adds 6 new jobs
   - Current workflow already has 4 jobs
   - Impact: Slower CI, harder debugging
   - Mitigation: Consolidate overlapping checks

**Dependencies:**
- GitHub org ruleset must point to this workflow
- Workflow must exist in `.github/workflows/` (organization-wide visibility)
- Branch protection rules must NOT conflict

**Impact Analysis:**
- Developer velocity: -5% to -20% (additional CI time)
- Governance coverage: +40% to +80% (new checks)
- False negative rate: Currently HIGH (warnings only)
- False positive rate: Depends on strict vs audit mode

---

### S - STRATEGIZE (Decompose, Prioritize, Plan Sequence)

**Strategy: Phased Rollout (3 Phases)**

**Phase 1: Foundation (Audit Mode)** ← START HERE
- Keep: Existing preflight checks (repo/branch/working dir)
- Keep: Existing schema checks (Bus v3, Precondition Guards, Agents SOP)
- Integrate: Audit-mode toggle (`AIDSM_MODE: audit`)
- Integrate: Structured audit trail (JSON summary)
- Omit: Read/monetization checks (artifacts don't exist)
- Omit: Strict Hxx enforcement (too many false positives)
- Goal: Collect signal, 0 CI failures

**Phase 2: Guardrails (Hybrid Mode)** ← NEXT ITERATION
- Add: Hypothesis tag detection (warn only)
- Add: Change classification (detect DevApp vs DevAge vs Infra changes)
- Add: Platform invariant checks (prevent deletion of core docs)
- Add: Correlation/idempotency field detection (soft warnings)
- Goal: Shape behavior without blocking

**Phase 3: Enforcement (Strict Mode)** ← FUTURE STATE
- Flip: `AIDSM_MODE: strict` for production-critical paths
- Add: Read/monetization coupling (when artifacts exist)
- Add: Hard failure on missing hypothesis (for feat/* branches)
- Add: Deep policy hooks (DevAge/AiDSM engine integration)
- Goal: True gatekeeper, scientifically validated

**Sequence Priority:**
1. ✅ Preserve existing hard blocks (repo/branch identity)
2. ✅ Add audit mode toggle (enable learning)
3. ✅ Emit structured audit trail (enable analytics)
4. ⚠️  Add soft warnings for new checks (shape behavior)
5. ❌ No new hard blocks until validated (prevent regression)

---

### D - DELEGATE (Assign, Define Success Criteria)

**Delegated to:** CC (Claude Code, this session)

**Success Criteria:**
1. Workflow executes on all PRs to main
2. All existing hard blocks still active (repo/branch/working dir)
3. New checks emit warnings/notices only (audit mode)
4. Audit summary JSON emitted at end
5. CI green on current branch (no new failures)
6. PR created with H60 hypothesis tag
7. Workflow validates itself (meta-check)

---

## H0M Framework Analysis

### Hypothesis (H0)

**H60 Statement:**
"Adding structured AiDSM enforcement in audit mode will increase governance signal capture by ≥50% while maintaining 0% CI failure rate increase."

**Baseline (Current State):**
- Governance signal: Limited (only repo/branch failures logged)
- CI failure rate: ~5% (based on historical data)
- Developer complaints: Low (workflow mostly invisible)

**Predicted Outcome:**
- Governance signal: +50% to +100% (warnings for missing metadata, change type detection)
- CI failure rate: 0% (audit mode never fails)
- Developer complaints: +0% to +10% (warnings visible but ignorable)

---

### Outcome Measurement (O)

**Metrics to Collect:**

1. **Signal Capture Rate:**
   - Count: PRs with missing hypothesis tag
   - Count: PRs with missing correlation_id
   - Count: PRs touching Read/monetization
   - Baseline: 0 (not tracked)
   - Target: >0 (any data is improvement)

2. **CI Reliability:**
   - Metric: CI failure rate (failed runs / total runs)
   - Baseline: ~5%
   - Target: ≤5% (no increase)

3. **Workflow Runtime:**
   - Metric: P95 latency for aidsm_enforcement job
   - Baseline: Unknown (not measured)
   - Target: ≤2 minutes

4. **Developer Friction:**
   - Metric: Bypass requests or complaints in GitHub Issues
   - Baseline: 0 (current workflow invisible)
   - Target: ≤2 per week

**Collection Method:**
- GitHub Actions metrics API
- Manual review of PR comments
- Weekly digest of audit trail JSONs

---

### Measurement Protocol (M)

**Sample Size:** n ≥ 30 PRs (minimum for statistical validity)

**Duration:** 2 weeks (typically 15-40 PRs per week)

**Statistical Test:**
- H0 (null): Signal capture rate = 0 (no improvement)
- H1 (alternative): Signal capture rate > 0
- Test: One-sample proportion test
- Significance: α = 0.05

**Success Threshold:**
- Signal capture: ≥15 warnings across 30 PRs (50% improvement)
- CI stability: ≤5% failure rate maintained
- Runtime: P95 ≤ 2 minutes

**Decision Rule (KIO):**
- If all thresholds met → KEEP (move to Phase 2)
- If 2/3 thresholds met → INTEGRATE (tune and retry)
- If <2 thresholds met → OMIT (rollback to current state)

---

## KIO Framework Decision

### KEEP (High Value, Low Risk) ✅

**From Current Workflow:**
1. ✅ Repository identity check (Guard 1)
2. ✅ Branch existence check (Guard 3)
3. ✅ Working directory validation (Guard 2)
4. ✅ Schema documentation checks (Bus v3, Precondition Guards, Agents SOP)

**From Proposal:**
1. ✅ Audit mode toggle (`AIDSM_MODE: audit`)
2. ✅ Structured audit summary (JSON output)
3. ✅ Preflight consolidation pattern (single job for related checks)

**Rationale:**
- These checks prevent actual hallucinations (wrong repo/branch)
- Audit mode enables learning without regression
- Structured output enables future analytics
- All align with industry patterns (Google SAIF, GitHub rulesets)

---

### INTEGRATE (Needs Adaptation) ⚠️

**From Proposal (with modifications):**

1. ⚠️ **PR metadata checks → Soft detection only**
   - Original: Hard fail on missing Hxx tag
   - Adapted: Detect and warn, don't fail
   - Reason: Not all commits are hypothesis-driven (chore, deps)

2. ⚠️ **Change classification → Advisory only**
   - Original: Block Read/monetization changes without spec updates
   - Adapted: Detect changes, emit notice, no blocking
   - Reason: Specs don't exist yet, would cause immediate failures

3. ⚠️ **Deep policy hook → Placeholder only**
   - Original: Implied future DevAge/AiDSM engine integration
   - Adapted: Stub with clear "not implemented" message
   - Reason: Engine doesn't exist, but hook point valuable for future

4. ⚠️ **Audit trail → GitHub Actions summary, not just logs**
   - Original: JSON in CI output
   - Adapted: Use GitHub Actions summary markdown + JSON artifact
   - Reason: Better visibility, queryable artifacts

**Rationale:**
- High-value ideas but need de-risking
- Adapt to current constraints (missing artifacts)
- Preserve extensibility for future phases

---

### OMIT (Low Value, High Risk) ❌

**From Proposal:**

1. ❌ **Strict hypothesis tag enforcement**
   - Reason: False positives on chore/fix/deps commits
   - Alternative: Detect feat/* branches only

2. ❌ **Read/monetization coupling enforcement**
   - Reason: docs/READ_PROJECT_SPECIFICATION.md doesn't exist
   - Reason: monetization/ directory doesn't exist
   - Alternative: Wait until H59 (Read Product) creates these artifacts

3. ❌ **Correlation/idempotency hard requirements**
   - Reason: Not all PRs are agent-driven directives
   - Alternative: Detect agent commits (via branch name), warn only

4. ❌ **Complex multi-job structure (6 new jobs)**
   - Reason: Increases CI time and complexity
   - Alternative: Consolidate into 3 jobs max

5. ❌ **Branch/tag/SHA version locking**
   - Reason: Not implemented in GitHub org yet
   - Reason: Adds complexity without validated need
   - Alternative: Revisit in Phase 3

**Rationale:**
- These create immediate regression (CI failures)
- Dependencies don't exist (Read spec, monetization/)
- Complexity doesn't match current maturity level
- Can revisit after Phase 1 validated

---

## Integrated Design (Phase 1)

### Workflow Structure

```yaml
name: AiDSM Org Policy Enforcement

on:
  pull_request:
    branches: [main]

permissions:
  contents: read
  pull-requests: write  # For GitHub Actions summary

env:
  AIDSM_MODE: audit  # audit | strict

jobs:
  aidsm-preflight:
    name: "AiDSM Preflight + Guardrails"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      # KEEP: Guard 1 - Repository identity
      - name: "Guard 1: Repository Identity"
        run: |
          ORIGIN=$(git config --get remote.origin.url)
          if [[ "$ORIGIN" != *"A-iCan/AiCan_2.0"* ]]; then
            echo "::error ::Guard 1 FAILED: Wrong repository"
            exit 1
          fi
          echo "✅ Guard 1 PASSED: Repository verified"

      # KEEP: Guard 3 - Branch existence
      - name: "Guard 3: Branch Existence"
        run: |
          BRANCH="${{ github.head_ref || github.ref_name }}"
          if ! git rev-parse --verify "$BRANCH" >/dev/null 2>&1; then
            echo "::error ::Guard 3 FAILED: Branch '$BRANCH' does not exist"
            exit 1
          fi
          echo "✅ Guard 3 PASSED: Branch exists"

      # KEEP: Guard 2 - Working directory
      - name: "Guard 2: Working Directory"
        run: |
          if [[ ! -f "package.json" ]]; then
            echo "::error ::Guard 2 FAILED: Not in AiCan_2.0 root"
            exit 1
          fi
          echo "✅ Guard 2 PASSED: Working directory verified"

      # INTEGRATE: Platform invariants (soft check)
      - name: "Platform Invariants (Audit)"
        run: |
          missing=0
          for file in docs/PLATFORM_MODEL.md docs/PRECONDITION_GUARDS.md; do
            if [[ ! -f "$file" ]]; then
              echo "::warning ::Platform file missing: $file"
              missing=1
            fi
          done
          if [[ $missing -eq 1 && "$AIDSM_MODE" == "strict" ]]; then
            echo "::error ::Platform invariants failed in strict mode"
            exit 1
          fi

  aidsm-metadata:
    name: "AiDSM Metadata Detection (Audit)"
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # INTEGRATE: Hypothesis tag detection (soft)
      - name: "Detect Hypothesis Tag"
        run: |
          TITLE="${{ github.event.pull_request.title }}"
          if echo "$TITLE" | grep -Eq 'H[0-9]{2,3}'; then
            echo "✅ Hypothesis tag detected: $(echo "$TITLE" | grep -oE 'H[0-9]{2,3}')"
          else
            echo "::notice ::No hypothesis tag in PR title (recommended for feat/exp branches)"
          fi

      # INTEGRATE: Correlation/idempotency detection (soft)
      - name: "Detect Bus v3 Fields"
        run: |
          BODY="${{ github.event.pull_request.body || '' }}"
          if echo "$BODY" | grep -qi "correlation_id"; then
            echo "✅ correlation_id detected"
          else
            echo "::notice ::No correlation_id found (recommended for agent-driven PRs)"
          fi

  aidsm-audit-summary:
    name: "AiDSM Audit Trail"
    runs-on: ubuntu-latest
    needs: [aidsm-preflight, aidsm-metadata]
    steps:
      - uses: actions/checkout@v4

      - name: "Generate Audit Summary"
        run: |
          cat <<EOF | tee audit_summary.json
          {
            "aidsm_version": "v1.0.0-phase1",
            "mode": "$AIDSM_MODE",
            "repo": "${{ github.repository }}",
            "pr_number": ${{ github.event.number }},
            "base_ref": "${{ github.base_ref }}",
            "head_sha": "${{ github.sha }}",
            "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
            "preflight_status": "passed",
            "metadata_collected": true
          }
          EOF

          echo "### AiDSM Audit Summary" >> $GITHUB_STEP_SUMMARY
          echo '```json' >> $GITHUB_STEP_SUMMARY
          cat audit_summary.json >> $GITHUB_STEP_SUMMARY
          echo '```' >> $GITHUB_STEP_SUMMARY

      - name: "Upload Audit Artifact"
        uses: actions/upload-artifact@v4
        with:
          name: aidsm-audit-${{ github.event.number }}
          path: audit_summary.json
          retention-days: 90
```

---

## Comparison: Current vs Proposed vs Integrated

| Feature | Current | User Proposal | Integrated (Phase 1) | Rationale |
|---------|---------|---------------|----------------------|-----------|
| **Repo identity check** | ✅ Hard block | ✅ Hard block | ✅ Hard block | KEEP - prevents wrong repo ops |
| **Branch existence** | ✅ Hard block | ✅ Hard block | ✅ Hard block | KEEP - prevents push failures |
| **Working dir check** | ✅ Hard block | ✅ Hard block | ✅ Hard block | KEEP - prevents wrong location ops |
| **Schema docs check** | ⚠️ Soft warn | ✅ Hard block | ⚠️ Soft warn (audit) | INTEGRATE - no files deleted yet, audit first |
| **Hypothesis tag** | ❌ None | ✅ Hard block | ⚠️ Soft detect | INTEGRATE - detect first, enforce later |
| **Read/monetization** | ❌ None | ✅ Hard block | ❌ Omit | OMIT - artifacts don't exist |
| **Correlation/idempotency** | ❌ None | ⚠️ Soft warn | ⚠️ Soft detect | INTEGRATE - detect first |
| **Audit trail** | ❌ None | ✅ JSON logs | ✅ Summary + artifact | INTEGRATE - improved visibility |
| **Audit mode toggle** | ❌ None | ✅ Yes | ✅ Yes | KEEP - enables learning |
| **Deep policy hook** | ❌ None | ⚠️ Placeholder | ⚠️ Placeholder | INTEGRATE - extensibility |

---

## Scientific Validation Plan

### Experiment Design

**Control Group:** Current workflow (4 jobs, hard blocks only)
**Treatment Group:** Integrated workflow (3 jobs, hard blocks + soft detections)
**Randomization:** N/A (sequential rollout)
**Blinding:** N/A (developers aware of change)

### Data Collection

**Automated Metrics:**
- CI runtime (seconds)
- CI failure rate (%)
- Warning count per PR
- Audit artifact count

**Manual Metrics:**
- Developer complaints (GitHub Issue mentions)
- Bypass requests (N/A in audit mode)
- False positive reports

### Analysis Plan

**After n=30 PRs (2 weeks):**

1. **Descriptive Statistics:**
   - Mean/median warnings per PR
   - Distribution of warning types
   - CI runtime P50/P95/P99

2. **Hypothesis Tests:**
   - H0: Signal capture = 0 (no warnings emitted)
   - Test: One-sample proportion test
   - α = 0.05

3. **Decision:**
   - Signal > 50% PRs → KEEP, move to Phase 2
   - Signal 25-50% PRs → INTEGRATE, tune thresholds
   - Signal < 25% PRs → OMIT, rollback

---

## Risk Mitigation

### Risk 1: CI Runtime Increase
- **Mitigation:** Consolidate jobs (3 instead of 6)
- **Threshold:** P95 ≤ 2 minutes
- **Fallback:** Remove metadata detection job

### Risk 2: Developer Friction
- **Mitigation:** Audit mode only (no blocking)
- **Threshold:** ≤2 complaints per week
- **Fallback:** Add bypass instructions in warnings

### Risk 3: False Positives
- **Mitigation:** Soft warnings, not errors
- **Threshold:** ≤10% of warnings invalid
- **Fallback:** Tune regex patterns

### Risk 4: Artifact Storage Costs
- **Mitigation:** 90-day retention, JSON only (tiny files)
- **Threshold:** ≤10 MB per month
- **Fallback:** Reduce retention to 30 days

---

## Conclusion

### KEEP (Immediate Implementation)
1. ✅ Current hard blocks (repo/branch/working dir)
2. ✅ Audit mode toggle
3. ✅ Structured audit summary

### INTEGRATE (Phase 1, Soft Warnings)
1. ⚠️ Hypothesis tag detection
2. ⚠️ Platform invariant checks
3. ⚠️ Correlation/idempotency detection
4. ⚠️ GitHub Actions summary

### OMIT (Future Phases)
1. ❌ Read/monetization coupling (no artifacts)
2. ❌ Strict hypothesis enforcement (false positives)
3. ❌ Deep policy engine (not implemented)
4. ❌ Complex multi-job structure (consolidate)

### Next Steps
1. Implement integrated workflow (Phase 1)
2. Deploy to branch `claude/implement-aidsm-enforcement-workflow-01ML1wd5bVVe9PnMJpotTqzy`
3. Create PR with H60 tag
4. Collect n≥30 data points
5. Analyze and decide: Phase 2 or rollback

**Expected Outcome:**
Governance signal +50% to +100%, CI stability maintained, 0 developer complaints.

**NNP Score Prediction:** 0.75-0.85 (KEEP threshold)

---

**Document Authority:**
- SOP v25.1 (§ KASD, § H0M, § KIO)
- Industry research: Google SAIF, Salesforce Trust Layer, GitHub Rulesets
- Platform contracts: PLATFORM_MODEL.md, PRECONDITION_GUARDS.md

**Approval Required:** Human review before Phase 2/3 enforcement
