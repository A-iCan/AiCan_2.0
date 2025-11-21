# MergeProof Production Protocol

**Status:** PILOT / BETA - Data collection phase  
**Last Updated:** 2025-11-21  
**Authority:** CG (Production Lead)

---

## Executive Summary

This protocol enables **immediate revenue generation** using the existing EV/monetization engine while building the validation pipeline in parallel.

**Key Principle:** Start selling now with honest pilot framing. Build automation as we go.

---

## Phase 1: Use What Exists (NOW)

### 1.1 Choose Highest EV/Hour Experiment

```bash
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy

# Validate monetization config
python3 scripts/check_monetization_config.py || {
  echo "[ERROR] Fix EXPERIMENTS_MERGEPROOF.yaml / PROJECTS.yaml first"
  exit 1
}

# Review experiments and pick highest EV/hour
cat DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml | grep -A 10 "ev_per_hour"
```

**Decision Criteria:**
- Highest `ev_per_hour` from validated config
- Can be executed manually (no infra dependencies)
- Target: Founders/CTOs who can say "yes" quickly

### 1.2 Outbound Protocol (Per Target)

**Step 1: Prospect Audit (Manual)**
- Visit target's live site
- Use Chrome DevTools Performance tab
- Capture 1-2 specific, obvious issues (CLS, slow LCP, layout shifts)
- Document: Screenshot + brief note

**Step 2: Outreach (Template-Based)**
- Subject: "Quick performance fix for [their site]"
- Body (2-4 sentences):
  ```
  I noticed [specific issue] on [their site]. 
  I can ship a merge-ready PR that fixes this within 3 days.
  I'll show you before/after Lighthouse metrics in a short report.
  Interested?
  ```

**Step 3: On "Yes" - Tracked Engagement**
- Timebox: 4-6 hours max
- Create branch: `customer/[customer_name]`
- **Before changes:**
  - Run manual Lighthouse audit (Chrome DevTools → Lighthouse tab)
  - Save baseline metrics (screenshot or export JSON)
- **Make changes:**
  - Focus on high-ROI fixes (render-blocking, image optimization, layout shifts)
  - Keep scope limited (don't gold-plate)
- **After changes:**
  - Run after Lighthouse audit
  - Log time spent accurately

**Step 4: Manual Logging (Structured Data)**
Create file: `DevAge/monetization/logs/manual_engagements.csv`

```csv
customer,repo,url,baseline_perf,after_perf,time_hours,fixes_applied,accepted,date
customer1,customer1/repo,https://customer1.com,0.75,0.92,4.5,"render-blocking,cls",yes,2025-11-21
```

**This is money now, data later.** As long as you're honest in presentation, it's scientifically acceptable.

---

## Phase 2: Build Automation (Parallel)

### 2.1 Implementation Tasks (Delegation)

**CC1 (Core Dev Agent) - Harness R&D:**
- [ ] Implement `scripts/audit_wrapper.py` (Lighthouse wrapper)
- [ ] Implement `scripts/validate_mergeproof_claims.py` (Claim validation)
- [ ] Enhance `scripts/append_science_notebook.py` (JSONL writer - already exists, verify)
- [ ] Add minimal pytest tests for each script
- [ ] Document CLI usage in each script's docstring

**CC2 (Infra Agent) - CI/Guardrails:**
- [ ] Extend `.github/workflows/aican-scientific-gate.yml` with Guardrail 11 (artifact checks)
- [ ] Add notebook sanity check (JSONL format validation)
- [ ] Optional: Add EV/NNP dashboard generator

**Constraints:**
- No breaking existing tools
- Keep scripts small and testable
- Follow existing patterns (see `scripts/check_monetization_config.py`)

### 2.2 Integration Checklist

Once scripts are implemented:

- [ ] Test `audit_wrapper.py` with a real URL
- [ ] Test `validate_mergeproof_claims.py` with sample baseline/after JSONs
- [ ] Test `append_science_notebook.py` with sample data
- [ ] Verify Scientific Gate passes with Guardrail 11
- [ ] Run end-to-end: baseline → changes → after → validate → append notebook

---

## Phase 3: Promotion (After 2-3 Case Studies)

**Criteria for Promotion:**
- At least 2-3 logged engagements with before/after metrics
- All metrics logged in JSONL science notebook
- Validation pipeline automated (all scripts working)
- Scientific Gate passing with Guardrail 11

**Then:**
- Update sales copy: "Scientifically validated for these use cases"
- Update pricing based on actual EV/hour realized
- Create case study summaries from science notebook data

---

## File Structure

```
DevAge/
├── monetization/
│   ├── PROJECTS.yaml                    # ✅ EXISTS - Project portfolio
│   ├── EXPERIMENTS_MERGEPROOF.yaml      # ✅ EXISTS - EV engine
│   ├── logs/
│   │   ├── manual_engagements.csv       # Manual logging (Phase 1)
│   │   └── mergeproof_experiments.jsonl # Auto-generated (Phase 2+)
│   └── science_notebook/
│       └── P001_MERGEPROOF.jsonl        # ✅ EXISTS - Science notebook path
├── mergeproof_evals/
│   └── [customer_name]/
│       ├── baseline.json                # Full Lighthouse report
│       ├── baseline_compact.json         # Compact metrics
│       ├── after.json
│       └── after_compact.json
└── coordination/
    ├── MERGEPROOF_CLAIMS_SPEC.yaml      # Claims spec (optional, uses defaults)
    └── MERGEPROOF_PRODUCTION_PROTOCOL.md # This file

scripts/
├── audit_wrapper.py                     # ⚠️ TO IMPLEMENT (CC1)
├── validate_mergeproof_claims.py         # ⚠️ TO IMPLEMENT (CC1)
├── append_science_notebook.py            # ✅ EXISTS - Verify/enhance
└── check_monetization_config.py         # ✅ EXISTS - EV validation
```

---

## Quick Reference

### Run Baseline Audit (Manual - Phase 1)
1. Open Chrome DevTools
2. Go to Lighthouse tab
3. Select "Performance" + "Accessibility"
4. Click "Generate report"
5. Export JSON or screenshot metrics

### Run Baseline Audit (Automated - Phase 2+)
```bash
python -m scripts.audit_wrapper \
  --url https://customer.com \
  --repo-name customer_repo \
  --phase baseline \
  --out DevAge/mergeproof_evals/customer_repo/baseline.json
```

### Validate Claims (Phase 2+)
```bash
python -m scripts.validate_mergeproof_claims \
  --baseline DevAge/mergeproof_evals/customer_repo/baseline_compact.json \
  --after DevAge/mergeproof_evals/customer_repo/after_compact.json \
  --strict
```

### Append to Science Notebook (Phase 2+)
```bash
python -m scripts.append_science_notebook \
  --project-id P001_MERGEPROOF \
  --experiment-id HN_SHOW_MERGEPROOF \
  --repo customer/repo \
  --url https://customer.com \
  --baseline-metrics '{"scores":{"performance":0.85}}' \
  --after-metrics '{"scores":{"performance":0.95}}' \
  --time-hours 4.5
```

---

## Status Tracking

**Current Status:**
- ✅ EV engine operational
- ✅ Monetization config validated
- ✅ Science notebook path configured
- ⚠️ Validation scripts need implementation (CC1)
- ⚠️ CI guardrails need extension (CC2)

**Next Actions:**
1. Start outbound experiments using Phase 1 protocol
2. Delegate CC1 to implement validation scripts
3. Delegate CC2 to extend Scientific Gate
4. Log 2-3 engagements manually
5. Promote to "validated" once automation is complete

---

**Authority:** CG (Production Lead)  
**Delegation:** CC1 (Harness R&D), CC2 (CI/Guardrails)

