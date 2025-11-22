# M-20251121-001: MergeProof Warm Outreach Experiment

**Experiment ID:** `M-20251121-001`  
**Owner:** CU1 (Sales Execution)  
**Status:** `running`  
**Created:** 2025-11-21  
**Type:** `outbound`

---

## Hypothesis

**Primary Hypothesis:**
Warm contacts (founders, CTOs, VP Engineering) are willing to pay for a MergeProof pilot sprint if we show concrete, harness-based improvements (test coverage deltas, CI health metrics).

**Secondary Hypothesis:**
Personalized outreach referencing specific pain points (flaky tests, CI failures, technical debt) will achieve ≥10% booked-call rate from 20-30 warm contacts.

---

## Target Audience

- **Primary:** Founders/CTOs/VP Engineering at seed-to-Series B startups
- **Secondary:** Engineering leads at companies with active CI/CD pipelines
- **Criteria:**
  - Public GitHub repos with test suites
  - Evidence of CI/CD usage (GitHub Actions, CircleCI, etc.)
  - Company size: 10-100 engineers

---

## Channels & Messaging

### Channel 1: LinkedIn DMs
- **Template:** Personalized message referencing:
  - Their public repo/test suite
  - Specific CI pain points (if visible)
  - MergeProof pilot offer (paid sprint, concrete metrics)
- **Personalization tokens:**
  - `{company_name}`
  - `{repo_name}`
  - `{specific_ci_issue}` (if visible)

### Channel 2: Warm Email
- **Template:** Similar to LinkedIn, but with:
  - Case study reference (M-20251121-002 results)
  - Clear CTA: "15-min call to discuss pilot sprint"
- **Personalization tokens:** Same as LinkedIn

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

## Expected Value (EV)

**Assumptions:**
- Pilot sprint price: $1,500
- Conversion rate: 10% booked calls → 30% paid sprints = 3% overall
- Time per contact: 15 minutes
- Batch size: 20-30 contacts

**Calculation:**
- Expected revenue: 20 contacts × 3% × $1,500 = $900
- Time investment: 20 contacts × 15 min = 5 hours
- **EV per hour: $900 / 5 hours = $180/hour**

**Conservative estimate:** $100-200/hour (accounting for lower conversion)

---

## Execution Plan

### Phase 1: Preparation (Day 1)
1. Create experiment file (this document)
2. Run sanity checks:
   - `pytest tests/mergeproof/test_lead_bus_event.py`
   - `python scripts/monetization_experiment_check.py`
   - `python scripts/mergeproof_test_harness.py --summary`
3. Identify 20-30 warm contacts (LinkedIn + email)
4. Prepare personalized templates

### Phase 2: Execution (Day 1-3)
1. Send outreach (LinkedIn DMs + emails)
2. Log each send via `scripts/api/leads_mergeproof.py`
3. Track responses in CRM/notes
4. Update bus events: `LEAD_REPLIED`, `CALL_BOOKED`

### Phase 3: Measurement (Day 4-7)
1. Parse `bus/events.jsonl` for experiment ID `M-20251121-001`
2. Compute metrics:
   - Reply rate = replies / sends
   - Booked-call rate = calls / sends
   - Conversion rate = paid sprints / calls
3. Update experiment doc with results
4. Decision: `double_down | refine | kill`

---

## Success Criteria

**Minimum Viable Success:**
- ≥2 booked calls from 20-30 contacts (≥6.7% booked-call rate)
- ≥1 paid sprint conversion (≥50% of calls)

**Target Success:**
- ≥3 booked calls (≥10% booked-call rate)
- ≥2 paid sprints (≥66% of calls)
- EV per hour ≥$100

**Kill Criteria:**
- <1 booked call from 30+ contacts
- <10% reply rate
- EV per hour <$50

---

## Results

**Status:** `running`  
**Last Updated:** 2025-11-21

### Outcomes
- **Sends:** TBD
- **Replies:** TBD
- **Booked Calls:** TBD
- **Paid Sprints:** TBD
- **Revenue:** TBD
- **Time Spent:** TBD
- **EV per Hour:** TBD

### Analysis
_To be filled after measurement phase_

### Decision
_To be filled after measurement phase: `double_down | refine | kill`_

---

## Notes

- This experiment focuses on **paid pilot sprints**, not recurring SaaS
- Success metric is **booked calls** that convert to **paid test-hardening sprints**
- All sends must be logged via MergeProof lead API to maintain scientific rigor

