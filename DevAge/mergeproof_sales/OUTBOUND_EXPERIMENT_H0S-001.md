# Outbound Experiment H0S-001: Founder-Led Manual Cold Outbound for MergeProof

**Date**: 2025-01-27  
**Status**: ACTIVE - Manual Phase  
**Method**: AiCan Dev Scientific Method applied to sales

---

## Hypothesis

**H0 (Null)**: Manual, hyper-personalized cold outbound to 10-20 highly targeted prospects yields <5% reply rate.

**H1 (Alternative)**: Manual, hyper-personalized cold outbound yields ≥5% reply rate with ≥1 positive reply (interest/call booked) in first 10-20 sends.

---

## Experimental Design

### Phase 1: Manual 10-20 (Current)

**Target**: 10-20 highly targeted prospects

**Distribution**:
- 5 CEOs (Template: broken_window)
- 5 CTO/Eng Leads (Template: peer_review)
- 5-10 "Short & Brusque" tests (Template: short_brusque)

**Selection Criteria**:
- SaaS companies with JS frontend
- Visible performance/a11y issues on homepage
- Bootstrapped or early-stage (faster decision-making)
- Clear contact info (email or LinkedIn)

### Metrics

**Primary Metrics**:
- Open rate (if trackable)
- Reply rate (Y/N)
- Positive reply rate (interest / call booked)

**Guardrails**:
- No spammy behavior (no links in first email)
- Comply with anti-spam laws (CAN-SPAM, GDPR)
- Single CTA per email
- One-to-one, personalized (not bulk blast)

### Tracking

**Log File**: `DevAge/mergeproof_sales/mergeproof_outbound_log.csv`

**Columns**:
- `date_sent`
- `prospect_name`
- `company`
- `role` (CEO/CTO/Eng Lead)
- `email`
- `template_used` (broken_window / peer_review / short_brusque)
- `personalization_hook` (what was referenced)
- `reply` (Y/N)
- `reply_type` (positive / neutral / negative)
- `next_step` (call booked, requested info, etc.)
- `notes`

---

## Benchmarks (2025 B2B Data)

**Realistic Expectations**:
- Cold email reply rate: 1-5% (average)
- Top campaigns: 8-12%+ replies, 2-7% bookings
- First replies: 1-3 days after initial outreach
- Multiple touches needed: 4-8 emails/channels for conversion

**Conversion Math**:
- 0.5-1% realistic conversion (email → paying audit)
- 1.5% optimistic (if hyper-targeted, high-ticket, technical founder selling)

**For 6 sales this month**:
- Realistic: 600-1,200 highly targeted emails over 2-3 weeks
- Optimistic: 400 emails (if 1.5% conversion holds)

---

## Phase 2: Automation (After Validation)

**Trigger**: After ≥20 manual sends with promising replies

**Automation Level**:
- Read CSV of leads
- Generate personalized drafts (using validated templates)
- **DO NOT auto-send** - still manual review and send
- Log to tracking CSV

**Purpose**: Accelerate validated experiment, not replace it.

---

## Success Criteria

**Phase 1 Success**:
- ≥1 positive reply (interest/call booked) in first 10-20 sends
- Reply rate ≥5% (validates messaging)
- Clear signal on which template/persona works best

**Phase 2 Success**:
- Scale to 20-40 high-quality emails/day
- Maintain ≥5% reply rate
- Book 2-3 calls per week
- Convert 1-2 calls to sales per month

---

## Next Actions

1. **TODAY**: Fill `leads_seed.csv` with 10-20 highly targeted prospects
2. **TODAY**: Manually send first 10 emails using best judgment
3. **Next 3-5 days**: Track replies in `mergeproof_outbound_log.csv`
4. **After signals**: Analyze which template/persona works, then scale

---

## References

- **Outbound Log**: `DevAge/mergeproof_sales/mergeproof_outbound_log.csv`
- **Leads Seed**: `DevAge/mergeproof_sales/leads_seed.csv`
- **Draft Generator**: `scripts/mergeproof_daily.sh`
- **Benchmarks**: See user query (Bridgely, NukeSend, HubSpot data)

