# M-20251121-001: MergeProof Lead Capture Experiment

**Experiment ID:** M-20251121-001  
**Owner:** CU1  
**Status:** running  
**Created:** 2025-11-21  
**Type:** outbound

---

## Hypothesis

**Primary Hypothesis:**
Warm contacts (founders, CTOs, VP Engineering) are willing to pay for a MergeProof pilot sprint if we show concrete, harness-based improvements (test coverage deltas, CI health metrics).

**Secondary Hypothesis:**
Personalized outreach referencing specific pain points (flaky tests, CI failures, technical debt) will achieve ≥10% booked-call rate from 20-30 warm contacts.

---

## Expected Value

**Low Estimate:**
- 10 contacts × 5% conversion × $399 = $199.50
- Time: 2 hours
- **EV: $99.75/hour**

**Expected Estimate:**
- 20 contacts × 10% conversion × $1,500 = $3,000
- Time: 5 hours
- **EV: $600/hour**

**High Estimate:**
- 30 contacts × 15% conversion × $1,500 = $6,750
- Time: 8 hours
- **EV: $843.75/hour**

**Target EV:** ≥$500/hour

---

## Metrics

### Primary Metrics
- **Booked calls per outreach:** Target ≥10% (2-3 calls from 20-30 contacts)
- **Reply rate:** Target ≥20% (4-6 replies from 20-30 contacts)
- **Conversion to paid sprint:** Target ≥30% of booked calls (1-2 paid sprints)

### Secondary Metrics
- **Time per contact:** Target ≤15 minutes (research + personalization + send)
- **EV per hour:** Target ≥$500/hour (assuming $1,500 pilot sprint, 3 hours total time)

### Measurement
- All sends logged via `scripts/api/leads_mergeproof.py` → `bus/events.jsonl`
- Event types: `LEAD_CREATED`, `LEAD_REPLIED`, `CALL_BOOKED`, `DEAL_WON`
- Experiment ID: `M-20251121-001` in event metadata

---

## Design

### Target Audience
- **Primary:** Founders/CTOs/VP Engineering at seed-to-Series B startups
- **Secondary:** Engineering leads at companies with active CI/CD pipelines
- **Criteria:**
  - Public GitHub repos with test suites
  - Evidence of CI/CD usage (GitHub Actions, CircleCI, etc.)
  - Company size: 10-100 engineers

### Channels
- **LinkedIn DMs:** 5-10 warm contacts
- **Warm Email:** 5-10 warm contacts
- **Total:** 10-20 contacts

### Messaging
- Personalized reference to their public repo/test suite
- Specific CI pain points (if visible)
- MergeProof pilot offer (paid sprint, concrete metrics)
- Clear CTA: "15-min call to discuss pilot sprint"

---

## Instrumentation

### Lead Logging
- All leads logged via `scripts/api/leads_mergeproof.py` or `bus/events_mergeproof_writer.py`
- Event type: `CAP:MERGEPROOF_MONETIZATION:LEAD_CREATED`
- Metadata includes:
  - `experiment_id: "M-001"`
  - `channel: "linkedin_dm" | "email"`
  - `note: "..."` (optional context)

### Metrics Collection
- Parse `bus/events.jsonl` for `CAP:MERGEPROOF_MONETIZATION` events
- Filter by `metadata.experiment_id == "M-001"`
- Count: sends, replies, booked calls, paid sprints

---

## Status

**Current Phase:** Execution

**Outcomes (as of 2025-11-21):**
- **Sends:** 11 exposures logged
  - 5 LinkedIn DMs
  - 5 warm emails
  - 1 additional (test/validation)
- **Replies:** TBD (awaiting responses)
- **Booked Calls:** TBD
- **Paid Sprints:** TBD
- **Revenue:** $0 (no conversions yet)
- **Time Spent:** ~2 hours (estimated)
- **EV per Hour:** $0 (no revenue yet)

**Statistical Validity:**
- **Current n:** 11 exposures
- **Target n:** ≥30 exposures
- **Remaining:** 19 exposures needed
- **Status:** ⚠️ Below statistical validity threshold (n≥30)

**Last Updated:** 2025-11-21, 3:15 PM PST

---

## Claims & Constraints

### What We Can Claim
- ✅ "Pilot CI + advisory service"
- ✅ "Instrumented lead capture & monetization experiments"
- ✅ "Structured bus for follow-up"
- ✅ "Human-curated report"

### What We Do NOT Claim
We do NOT claim or imply:
- ❌ "Fully automated SaaS"
- ❌ "Self-service UI"
- ❌ "Integrated billing"
- ❌ "Automated EV optimization"
- ❌ "Production-ready product" (without qualification)

### Positioning
**MergeProof is a pilot CI + advisory service that:**
1. Inspects your repo/PRs
2. Instruments lead capture & monetization experiments
3. Logs every lead into a structured bus for follow-up
4. Delivers a human-curated report

---

## Next Steps

1. Execute warm outreach (10-20 contacts)
2. Log each lead via bus writer
3. Track outcomes (replies, calls, sprints)
4. Update this doc with real results
5. Iterate on messaging/pricing based on feedback

