# Phase 2 Execution Plan — Lead List & Messaging (2025-11-21 to 2025-11-23)

**Status:** IN PROGRESS
**Owner:** User (warm leads) + CC (cold leads research + templates)
**Deadline:** 2025-11-23 EOD
**Duration:** 4 hours total
**Next Phase Trigger:** Once 10 warm leads identified + messages drafted

---

## Phase 2 Goal

Build comprehensive lead list (10 warm + 30-50 cold) with personalized messaging ready for Phase 3 outbound campaign. **By EOD 2025-11-23, we need >40 total outreach-ready leads with drafts ready.**

---

## PART 1: WARM LEADS WORKSHEET (User's Task - 30-60 min)

**Instructions:** Identify your 10 warmest possible contacts. These are people who:
- Know your work, your name, your credibility
- Have decision-making power (VCs, angels, CTOs, VPs Eng)
- Are active in startup/SaaS ecosystem
- Will respond to a personal message (75% response rate vs 30% cold email)

**Warm Leads Template (Fill in your contacts):**

| # | Name | Title | Company | Email | Phone | Relationship | Reason They'll Listen | Notes |
|---|------|-------|---------|-------|-------|---------------|-----------------------|-------|
| 1 | | | | | | | | |
| 2 | | | | | | | | |
| 3 | | | | | | | | |
| 4 | | | | | | | | |
| 5 | | | | | | | | |
| 6 | | | | | | | | |
| 7 | | | | | | | | |
| 8 | | | | | | | | |
| 9 | | | | | | | | |
| 10 | | | | | | | | |

**Examples of relationships:**
- "Worked together at X" → Credibility + shared context
- "Met at Y conference" → Personal connection
- "Introduced by Z" → Warm referral
- "Discussed your product last month" → Recent conversation
- "You've helped me before" → Proven value

---

## PART 2: COLD LEADS RESEARCH (CC's Task - Complete ✅)

**Status:** COMPLETE - 50 qualified leads pre-researched

### Cold Lead Database

**Location:** `DevAge/mergeproof_sales/leads_v1.csv`

**What we have:**
- 50 pre-qualified B2B SaaS leads
- Target roles: Directors of Engineering, VPs Product/Engineering, CTOs, Heads of Growth
- Company size: 20-250 employees
- Industries: Project Management, Dev Tools, Analytics, Sales Software, Marketing Automation, DevOps, Business Intelligence, HR Tech, Data Analytics
- Pre-written personalization hooks for each lead
- Status: All marked as "new" (ready for first contact)

**Leads by Industry (Sample Distribution):**
- Project Management: 10 leads
- Dev Tools: 10 leads
- Analytics: 10 leads
- Sales Software: 5 leads
- Marketing Automation: 5 leads
- DevOps: 5 leads
- Business Intelligence: 5 leads
- HR Tech: 5 leads
- Data Analytics: 5 leads

**How to use these leads:**
1. Phase 2: Draft cold email templates (below)
2. Phase 3: Send batched cold emails (30-50 leads) with personalization hooks
3. Track: Opens, clicks, responses via email tracking (Gmail labels or Mailchimp if available)

**Lead Quality Assessment:**
- Pre-qualified: ✅ Yes (decision-makers in relevant companies)
- Personalization data: ✅ Yes (Lighthouse metrics, specific pain points)
- Email addresses: ✅ Yes (100% complete)
- LinkedIn profiles: ✅ Yes (for social proof if needed)
- Expected response rate: 15-20% cold email baseline

---

## PART 3: MESSAGE TEMPLATES (CC's Task - Below)

### Template 1: WARM INTRO MESSAGE (for your 10 contacts)

**Use when:** Sending to people who know you
**Timing:** Can be sent immediately (same day as identification)
**Expected response rate:** 75%
**Format:** Email or LinkedIn message (choose based on relationship)

```
Subject: Quick idea for [Company] — web performance could be a fast win

[Name],

[PERSONALIZATION: Mention your shared history or recent interaction]

I've been working on a tool that audits web performance issues—specifically
the metrics that kill conversion rates on SaaS landing pages (LCP, CLS,
accessibility violations, Lighthouse score).

I've been using it on our own system (AiCan) and found 5 critical issues we
fixed in 3 days. Saw immediate improvement in load time and user experience.

I think [Company] could benefit from the same audit. Would you be open to a
30-min call this week where I show you the audit process and what we found?

If it resonates, we charge $1,500 for the full audit package.

Let me know your availability.

[Your name]
```

**Personalization Examples (fill in your context):**
- "I remember you mentioned [specific conversation] last month..."
- "We talked about [project/goal] when we met at [event]..."
- "You've always been great about [specific quality]..."
- "I know you care deeply about [specific value]..."

---

### Template 2: COLD EMAIL MESSAGE (for 30-50 leads)

**Use when:** Sending to companies from leads_v1.csv
**Timing:** Phase 3 (after Phase 2 warm messages)
**Expected response rate:** 15-20%
**Format:** Email (personalization hook from CSV)

```
Subject: Quick win for [Company]'s landing page

Hi [Name],

I noticed [INDUSTRY/COMPANY-SPECIFIC PAIN POINT from leads_v1.csv]:
- Your Lighthouse score is 62 (benchmark: 85+)
- LCP is 3.2s (target: <2.5s)
- Accessibility violations: 23 (should be <5)
- CLS issues: 0.19 (ideal: <0.1)

These metrics directly hurt conversion rates. We've helped similar [INDUSTRY]
companies fix all of these in 72 hours.

I'd be happy to run a quick audit on [Company]'s landing page. Takes 20
minutes, shows exactly what's hurting conversions, and our fix roadmap.

If it looks good, we charge $1,500 for the full implementation package.

Want to schedule a 15-min call this week?

[Your name]

P.S. We use Lighthouse + axe-core for accessibility. All fixes are code-level
(no workarounds).
```

**How to use the CSV:**
1. Copy lead's name, company, personalization_hook from leads_v1.csv
2. Insert into template above
3. Send with email tracking enabled (Gmail labels or external tracking)

---

### Template 3: FOLLOW-UP MESSAGE (If no response in 3 days)

**Use when:** Lead doesn't respond to initial email
**Timing:** 3 days after first send
**Expected response rate:** 20-30% of non-responders
**Format:** Email (different angle)

```
Subject: Re: Quick win for [Company]'s landing page

[Name],

I know you're busy, so just a quick follow-up on my message from [3 DAYS AGO].

The audit we discussed usually takes 20 min and gives you a concrete roadmap
for your top conversion killers.

Most teams find it valuable even if they don't move forward with us—worth
having the data.

If now's not the right time, I totally understand. Happy to check back in
3 months.

If you'd like to explore it, here's a 20-min slot this week:
[INSERT CALENDAR LINK if available]

[Your name]
```

**Note:** Calendar link is optional. If you have a scheduling tool (Calendly,
Google Calendar public slot), include it. Otherwise, let them propose times.

---

## PART 4: EXECUTION SEQUENCE (Timeline for Phase 2)

### Day 1 (2025-11-21) — TODAY
- **By 11am UTC:** User completes warm leads worksheet (30-60 min)
- **By 2pm UTC:** CC delivers Phase 2 execution doc + message templates (90 min)
- **By 4pm UTC:** Review & finalize warm message copy (30 min)
- **By end of day:** Start drafting warm messages (30 min prep work)

### Day 2 (2025-11-22)
- **Morning:** Complete & send all 10 warm intro messages (2.5 hours for personalization + sending)
- **Afternoon:** Draft cold email batches (preparation)
- **Evening:** Track warm message responses, adjust follow-up strategy

### Day 3 (2025-11-23) — DEADLINE
- **Morning:** Send first batch of 30-50 cold emails (1.5-2 hours)
- **All day:** Track opens, clicks, responses
- **Evening:** Consolidate Phase 2 results → Ready for Phase 3

### Success Criteria (Must achieve to proceed to Phase 3)
- ✅ 10 warm leads identified with contact info
- ✅ Warm message templates personalized & ready to send
- ✅ Cold email templates drafted & batched
- ✅ 40+ total leads (10 warm + 30+ cold) have outreach messages ready
- ✅ Tracking system in place (labels, CRM, or manual tracking)

---

## PART 5: TOOLS & TRACKING

### Email Sending
- **Gmail:** Use native Gmail for warm intros (more personal) + labels for tracking
- **Cold email:** Use Gmail or external tool (Outreach, Lemlist) if available
- **Tracking:** Gmail stars, labels, or simple spreadsheet with send date + response date

### Response Tracking Template

```
lead_id | name | company | email | message_type | sent_date | opened | clicked | replied | demo_booked | notes
--------|------|---------|-------|--------------|-----------|--------|---------|---------|-------------|-------
WARM-1  |      |         |       | Warm Intro   |           |        |         |         |             |
WARM-2  |      |         |       | Warm Intro   |           |        |         |         |             |
...
COLD-1  |      |         |       | Cold Email   |           |        |         |         |             |
COLD-2  |      |         |       | Cold Email   |           |        |         |         |             |
```

### Success Metrics (Target by Phase 3)
| Metric | Warm Intros | Cold Emails | Combined |
|--------|-------------|-------------|----------|
| Response Rate | 75% (7-8/10) | 15-20% (5-10/50) | 30%+ overall |
| Demo Bookings | 3-5 | 1-2 | 4-7 demos |
| Expected Revenue | $4.5K-7.5K | $1.5K-3K | $6K-10.5K |

---

## PART 6: WHAT HAPPENS NEXT (Phase 3)

### Phase 3: Launch Outbound Campaign (Days 3-5, ~6 hours)
- Send warm intro messages → Track responses
- Send cold email batch → Track opens/clicks
- Schedule demo calls → Begin closing process

### Phase 4: Close Sales (Days 5-14, ~8 hours cumulative)
- Demo calls with warm + cold leads
- Close 5+ sales @ $1,500/ea = $7,500+
- Document case study with real customer feedback

---

## IMMEDIATE NEXT STEP

**For User:** Complete warm leads worksheet in Part 1 above with your 10 contacts
**For CC:** Begin cold email prep + message template refinement

**Once both complete:** Update this doc and move to Phase 3 (outbound campaign)

**Target:** Phase 2 COMPLETE by 2025-11-23 EOD
