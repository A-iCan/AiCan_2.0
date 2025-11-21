# Experiment: M-20251121-001 – MergeProof CI Pilot (Warm Outbound)

**Experiment ID:** M-20251121-001  
**Date:** 2025-11-21  
**Status:** READY_FOR_AGENT  
**Owner:** CG/CU1  
**Profile:** monetization  
**Experiment Type:** outbound

## Hypothesis

If we send 10 highly targeted warm messages (5 LinkedIn DMs + 5 warm emails) to founders/CTOs
of small, actively maintained GitHub repos that already care about CI, at least 1 will agree
to a paid MergeProof CI pilot within 14 days.

## Expected Value (EV)

- **Baseline reply rate**: 5% (1 in 20)
- **Expected relative uplift**: +100% (we aim for 10%+ due to warm targeting)
- **Audience size**: 10 sends
- **Value per success**: $300 (one-month MergeProof CI pilot for a single repo)
- **Cost of experiment**: 3 hours of focused founder time
- **Downside cost**: $0–$100 (opportunity cost + minor brand risk)
- **EV/hour**: ~$100/hour (1 pilot expected × $300 / 3 hours)

## Method

1. **Prospect Selection**:
   - Identify 10 high-fit founders/CTOs (5 LinkedIn contacts, 5 warm email contacts)
   - Criteria: Maintain repos with CI, have experienced CI pain (flaky tests, slow merges)

2. **Outreach Execution**:
   - FINALIZE copy templates using honest "pilot service" language
   - Send 5 LinkedIn DMs and 5 warm emails over 2-3 days
   - Each message includes specific MergeProof CI pilot offer ($300/month)

3. **Lead Capture**:
   - For each interested reply, create lead via `scripts/api/leads_mergeproof.py`
   - Log all sends and replies via `LEAD_CREATED` events in `bus/events.jsonl`

4. **Payment Tracking**:
   - For any paying customer, record `PAYMENT_COMPLETED` event (Stripe)
   - Track in `bus/events.jsonl` and `DevAge/monetization/logs/manual_engagements.csv`

5. **Results Collection**:
   - After 14 days, compute: reply rate, pilot bookings, revenue
   - Update experiment file with results

## Experiment Design

- **Channel**:
  - LinkedIn DMs (5)
  - Warm emails (5)

- **Audience**:
  - Existing warm contacts and second-degree connections who:
    - Maintain a repo with CI
    - Have felt CI pain (flaky tests, slow merges, "no one owns tests")

- **Offer**:
  - 1-month MergeProof CI pilot:
    - Install MergeProof test harness + monitoring in their repo
    - Weekly summary and recommendation report
    - Priced at $300 pilot rate

## Metrics

- **Primary**:
  - Booked paid pilot count / 10 sends

- **Secondary**:
  - Replies / 10 sends
  - Stripe-confirmed payments

- **Success criteria**:
  - ≥1 paid pilot within 14 days
  - ≥20% reply rate OR strong qualitative "not now, but interested later" feedback.

## Instrumentation

- `scripts/api/leads_mergeproof.py` writes `LEAD_CREATED` events to `bus/events.jsonl`.
- Stripe webhook creates `PAYMENT_COMPLETED` events (internal ledger).
- Daily summary by a simple rollup script (TBD).

## Copy Template (Warm LinkedIn DM)

```
Subject: Quick MergeProof CI pilot offer for [their repo]

Hi [Name],

I noticed [their repo] uses CI and likely deals with flaky tests or slow merges.

I run MergeProof, a CI optimization service. I can ship a 1-month pilot that:
- Installs our test harness + monitoring in your repo
- Delivers a weekly report with actionable recommendations

Priced at $300 for the pilot. If interested, I can set it up this week.

[Your Name]
```

## Copy Template (Warm Email)

```
Subject: MergeProof CI pilot for [their repo]

Hi [Name],

I saw [their repo] and noticed [specific CI issue if known].

I'm offering a 1-month MergeProof CI pilot that includes:
- Test harness installation
- Weekly performance reports
- Actionable recommendations

Pilot rate: $300. If this sounds useful, happy to discuss.

Best,
[Your Name]
```

## Results

**Status**: PENDING_EXECUTION

- **Started**: TBD
- **Completed**: TBD
- **Replies**: TBD
- **Pilots booked**: TBD
- **Revenue**: TBD
- **Outcome**: TBD

**Metrics:**
- Reply rate: TBD / 10 sends
- Pilot bookings: TBD
- Revenue: TBD

## Conclusion

**Status**: ⏳ **PENDING EXECUTION**

**Next Action:** Execute 10 warm outreaches (5 LinkedIn, 5 email), log all leads via `scripts/api/leads_mergeproof.py`, track results for 14 days.

**Verdict:** TBD (will update after execution)

---

**Last Updated**: 2025-11-21  
**Status**: READY_FOR_AGENT

