# MergeProof Outbound Execution Plan

**Date:** 2025-11-21  
**Status:** Ready for execution (pending PR #2421 merge)  
**Authority:** SOP v25.2 - Monetization Loop

---

## Prerequisites

- ✅ PR #2421 merged to `main`
- ✅ Sales materials verified (`docs/MERGEPROOF_SALES_ONEPAGER.md`, `docs/MERGEPROOF_OUTBOUND_TEMPLATE.md`)
- ✅ Service definition available (`docs/MERGEPROOF_SERVICE_DEFINITION.md`)
- ✅ Claims hygiene enforced via CI

---

## Execution Steps

### Phase 1: Prospect Identification (Day 1)

**Target Profile:**
- Small to mid-size engineering teams (2-20 engineers)
- Active GitHub repos with:
  - Existing CI (GitHub Actions, CircleCI, etc.)
  - Some test coverage (even if flaky)
  - Frequent PRs to `main` (several per week)
- Pain points: Flaky tests, slow CI, merge anxiety

**Sources:**
- GitHub trending repos (filter by CI usage)
- LinkedIn engineering groups
- Dev communities (HackerNews, Reddit r/programming)
- Personal network referrals

**Output:** List of 10-20 qualified prospects

---

### Phase 2: Outreach (Day 2-3)

**Materials:**
- `docs/MERGEPROOF_SALES_ONEPAGER.md` (attach or link)
- `docs/MERGEPROOF_OUTBOUND_TEMPLATE.md` (Template 1 for warm, Template 2 for cold)

**Process:**
1. Personalize template with prospect context
2. Verify copy with `scripts/verify_claim.py`:
   ```bash
   python3 scripts/verify_claim.py personalized_email.txt
   ```
3. Send via LinkedIn DM or email
4. Track in CRM/spreadsheet:
   - Prospect name, company, repo URL
   - Outreach date
   - Response status

**Target:** 10-15 personalized outreaches

---

### Phase 3: Follow-up & Qualification (Day 4-7)

**For Responders:**
1. Schedule 15-min discovery call
2. Use service definition to set expectations:
   - "Guided CI test-hardening sprint"
   - "2-4 week engagement"
   - "Before/after CI health report"
3. Qualify:
   - Repo access
   - CI system type
   - Pain points (flaky tests, slow CI, etc.)
   - Budget/timeline

**For Non-Responders:**
- Follow-up email (Template 3) after 3-5 days
- Max 2 follow-ups, then archive

**Target:** 2-3 qualified prospects

---

### Phase 4: Pilot Engagement (Week 2-4)

**For Qualified Prospects:**

1. **Intake & Baseline (Day 1-3)**
   - Connect to GitHub repo
   - Gather baseline metrics:
     - CI pass/fail rate
     - Test runtime
     - Flake rate (if available)
     - PR throughput
   - Confirm "definition of done"

2. **Harness & Guardrail Setup (Day 3-7)**
   - Install Scientific Gate workflow (if appropriate)
   - Configure MergeProof harness scripts
   - Wire telemetry hooks
   - Run dry-runs

3. **Test Hardening (Day 7-21)**
   - Identify flaky/high-value tests
   - Implement fixes:
     - Flake reduction (timeouts, retries, isolation)
     - Small new tests around critical paths
     - Minimal refactors for reliability
   - Keep changes small and reversible

4. **Measurement & Report (Final 3-5 days)**
   - Compare baseline vs post-sprint metrics
   - Generate MergeProof Sprint Report
   - Deliver to customer

**Deliverables:**
- Before/after CI metrics
- Summary of changes
- Recommendations

---

## Tracking & Metrics

### Use Existing Monetization Loop

**Log Outcomes:**
```bash
python3 scripts/log_outcome.py \
  --experiment-id OUTBOUND_001 \
  --prospect-name "Company Name" \
  --outcome "responded" \
  --notes "Interested in pilot"
```

**Track Metrics:**
- Outreach count
- Response rate
- Qualification rate
- Pilot conversion rate
- Revenue per pilot

---

## Success Criteria

**Phase 1-2 (Outreach):**
- 10-15 outreaches sent
- 20-30% response rate
- 2-3 qualified prospects

**Phase 3-4 (Pilots):**
- 1-2 pilots completed
- Before/after metrics documented
- Customer satisfaction positive

**Revenue Target:**
- 1-2 pilots × $1,500-$3,000 = $1,500-$6,000

---

## Risk Mitigation

**Over-claiming:**
- ✅ All materials verified with `verify_claim.py`
- ✅ Service definition sets conservative expectations
- ✅ CI enforces claims hygiene

**Scope Creep:**
- ✅ Service definition clearly defines deliverables
- ✅ "Best effort" framing in contracts
- ✅ Customer maintains veto power

**Technical Issues:**
- ✅ Scientific Gate ensures no regressions
- ✅ All changes go through PR review
- ✅ Customer approval required

---

## Next Actions

1. **Wait for PR #2421 merge**
2. **Pull latest `main` branch**
3. **Execute Phase 1 (Prospect Identification)**
4. **Begin Phase 2 (Outreach)**

---

**Status:** Ready for execution (pending PR merge)

