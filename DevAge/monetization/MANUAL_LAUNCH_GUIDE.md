# MergeProof Manual Launch Guide

**Purpose:** Step-by-step guide for legal, ToS-compliant manual launching of MergeProof monetization experiments.

**Framework:** H0M + KIO + F²S²
**SOP:** v25.1 compliant
**Last Updated:** 2025-11-18

---

## Why Manual Launching?

**Automated posting violates platform ToS:**
- ❌ Hacker News: Automated submissions explicitly prohibited
- ❌ Reddit: Automated promotional posting violates content policy
- ❌ Account ban risk: High probability of permanent suspension

**Manual launching with tooling is the solution:**
- ✅ Legal and compliant (100% ToS-safe)
- ✅ 80% productivity boost (copy generation + tab opening)
- ✅ Maintains accountability (you confirm each post)
- ✅ Real lead tracking (CRM integration)

---

## Quick Start

### Option 1: Interactive Assistant (Recommended)

```bash
# Run the interactive manual launch assistant
python scripts/manual_launch_assistant.py
```

This will:
1. Run sprint engine to rank experiments by EV/hour
2. Open browser tabs for selected channels
3. Copy templates to clipboard automatically
4. Log your manual posts to CRM

### Option 2: Manual Execution

Follow the steps below if you prefer manual control.

---

## Step-by-Step Manual Launch

### Step 1: Run Sprint Engine (2 minutes)

```bash
# Generate prioritized experiment plan
python scripts/monetization_sprint.py
```

**Output:**
- `DevAge/monetization/_generated/monetization_plan_*.json` - Ranked experiments
- `DevAge/monetization/_generated/monetization_log_*.csv` - Logging template

**View top experiments:**
```bash
cat DevAge/monetization/_generated/monetization_plan_*.json | \
  jq -r '.experiments_ranked[] | "[\(.channel)] EV: $\(.ev_per_hour)/hr"' | head -5
```

---

### Step 2: Select Top 3 Experiments (1 minute)

**Typical Priority (based on EV/hour):**
1. **LinkedIn DMs – warm contacts** ($720/hr)
2. **Hacker News – Show HN** ($567/hr)
3. **Email – warm leads with proof** ($500/hr)

**Today's Focus:** Pick 1-3 experiments you can execute in the next 2-4 hours.

---

### Step 3: Execute Experiments (2-4 hours)

#### E1: Hacker News (Show HN)

**Time:** 2 hours (including monitoring)

**Steps:**
1. Open https://news.ycombinator.com/submit
2. Copy title from `DevAge/monetization/UltraAudit_Channel_Copies.md` (or use assistant)
3. Copy body (HN Show post template)
4. Submit
5. Monitor for first 2 hours, respond to all comments
6. Log submission to CRM:
   ```bash
   python DevAge/tools/ultra_audit_crm.py add \
     --source "E1_HN_MANUAL" \
     --name "HN_ShowMergeProof_20251118" \
     --email "hn_leads@devage.ai" \
     --status "NEW" \
     --notes "Posted Show HN on 2025-11-18 at 9am PT"
   ```

**Success Threshold:**
- ≥ 3 meaningful comments OR
- ≥ 1 lead request (email/DM)

**Hard Stop:**
- If downvoted to oblivion in first hour, pivot to E2

---

#### E2: Reddit (r/webdev, r/reactjs, r/frontend)

**Time:** 1.5 hours per subreddit

**Steps:**
1. Open https://reddit.com/r/webdev/submit
2. Copy title and body from channel copies
3. Submit
4. Monitor for upvotes/DMs
5. Log to CRM:
   ```bash
   python DevAge/tools/ultra_audit_crm.py add \
     --source "E2_REDDIT_MANUAL" \
     --name "Reddit_r_webdev_20251118" \
     --email "reddit_leads@devage.ai" \
     --status "NEW" \
     --notes "Posted to r/webdev on 2025-11-18"
   ```

**Success Threshold:**
- ≥ 10 upvotes OR
- ≥ 2 DMs per post

**Hard Stop:**
- If removed as spam, do NOT repost

**Multi-Subreddit Strategy:**
- Post to r/webdev first
- Wait 12 hours
- Post to r/reactjs
- Wait 12 hours
- Post to r/frontend

---

#### E3: Twitter/X (Tech Thread)

**Time:** 1 hour

**Steps:**
1. Open https://twitter.com/compose/tweet
2. Copy tweet thread from channel copies
3. Post as thread (5-7 tweets)
4. Monitor engagement
5. Log to CRM:
   ```bash
   python DevAge/tools/ultra_audit_crm.py add \
     --source "E3_TWITTER_MANUAL" \
     --name "Twitter_Thread_20251118" \
     --email "twitter_leads@devage.ai" \
     --status "NEW" \
     --notes "Posted tech thread on 2025-11-18"
   ```

**Success Threshold:**
- ≥ 50 impressions OR
- ≥ 1 DM

---

#### E4: LinkedIn (Professional Post)

**Time:** 1 hour

**Steps:**
1. Open https://www.linkedin.com/feed/
2. Create new post
3. Copy LinkedIn template from channel copies
4. Post
5. Monitor engagement
6. Log to CRM:
   ```bash
   python DevAge/tools/ultra_audit_crm.py add \
     --source "E4_LINKEDIN_MANUAL" \
     --name "LinkedIn_Post_20251118" \
     --email "linkedin_leads@devage.ai" \
     --status "NEW" \
     --notes "Posted to LinkedIn feed on 2025-11-18"
   ```

**Success Threshold:**
- ≥ 20 impressions OR
- ≥ 1 DM

---

#### E5: Warm Email (High-Value Targets)

**Time:** 2 hours (batch 10 emails)

**Steps:**
1. Research 10 companies with public Storybooks
2. Identify 2-3 specific issues per Storybook
3. Copy email template
4. Customize with {{name}}, {{storybook_url}}, {{issue_1/2/3}}
5. Send batch
6. Log each to CRM:
   ```bash
   python DevAge/tools/ultra_audit_crm.py add \
     --source "E5_EMAIL_WARM_MANUAL" \
     --name "John Doe - Acme Corp" \
     --email "john@acmecorp.com" \
     --status "NEW" \
     --notes "Sent warm email on 2025-11-18 re: Storybook privacy issues"
   ```

**Success Threshold:**
- ≥ 2 responses per batch (20% response rate)

**Hard Stop:**
- If <10% response rate after first batch, refine messaging

---

### Step 4: Monitor & Respond (Continuous)

**<4 Hour Response SLA:**
- Set up email/Slack notifications
- Respond to all DMs/comments immediately
- Book calls with qualified leads (use Calendly)

**Track in CRM:**
```bash
# List all leads
python DevAge/tools/ultra_audit_crm.py list

# List only NEW leads
python DevAge/tools/ultra_audit_crm.py list --status NEW

# Update lead status after contact
python DevAge/tools/ultra_audit_crm.py update \
  --id lead_20251118... \
  --status CONTACTED \
  --notes "Had 15min call, sending proposal"
```

---

### Step 5: Close Deals (Day 3-7)

**Qualification Criteria:**
- Has Storybook deployed publicly
- Team size ≥ 3 (can pay $1,500)
- Launch timeline <3 months (urgency)
- Budget approved (not "checking with boss")

**Pricing Strategy:**
- **First 3 customers:** $1,200 (20% discount for case study)
- **Standard:** $1,500 (3-day delivery)
- **Rush:** $2,500 (24-hour delivery)

**Payment Flow:**
1. Send Gumroad link: https://devage.gumroad.com/l/mergeproof
2. After payment received, confirm delivery date
3. Execute audit (use service definition as checklist)
4. Deliver on time (SLA: 3 days Standard, 24h Rush)
5. Update CRM:
   ```bash
   python DevAge/tools/ultra_audit_crm.py update \
     --id lead_20251118... \
     --status WON \
     --notes "Deal closed for $1500. Audit delivered on time."
   ```

---

### Step 6: Measure & Update (After n≥30 Samples)

**Collect Data:**
- CSV log in `DevAge/monetization/_generated/monetization_log_*.csv`
- Log each experiment: date, channel, time spent, leads, responses, calls, deals, revenue

**Calculate Actual Conversion Rates:**
```bash
python scripts/measure_monetization_experiments.py
```

**Update EXPERIMENTS_MERGEPROOF.yaml:**
- Replace hypothesized probabilities with actual data
- Re-run sprint engine to get updated rankings

---

## Daily Operating Loop

### Morning (30 min)
1. Run sprint engine: `python scripts/monetization_sprint.py`
2. Review top 3 EV/hour experiments
3. Block off time (2-4 hours) for execution

### Midday (2-4 hours)
4. Execute 1-3 experiments
5. Log all posts to CRM immediately

### Afternoon (1-2 hours)
6. Respond to all leads <4 hour SLA
7. Book calls with qualified leads

### Evening (30 min)
8. Update CRM with call outcomes
9. Review daily revenue: `python DevAge/tools/ultra_audit_crm.py report`

---

## Pivot Triggers (from URGENT_RENT_PLAN.md)

### Trigger 1: Zero Leads After 3 Days
**Action:**
- Activate warm outreach (E5) more aggressively
- Post to additional Reddit subs (r/SideProject, r/startups)

### Trigger 2: Leads But Zero Conversions After 5 Days
**Action:**
- Offer steeper discount ($1,000 for next 2 customers)
- Create sample audit (mock report) to build trust

### Trigger 3: Time Running Out (<5 Days Left, <$1,500 Revenue)
**Action:**
- Pivot to Freelance (P1 backup) – higher $ per deal
- Reach out to 3 past clients for emergency project

---

## CRM Cheat Sheet

### Add Lead
```bash
python DevAge/tools/ultra_audit_crm.py add \
  --source "E1_HN" \
  --name "John Doe" \
  --email "john@example.com" \
  --status "NEW" \
  --notes "Interested in privacy audit"
```

### List Leads
```bash
# All leads
python DevAge/tools/ultra_audit_crm.py list

# Filter by status
python DevAge/tools/ultra_audit_crm.py list --status QUALIFIED
```

### Update Lead
```bash
python DevAge/tools/ultra_audit_crm.py update \
  --id lead_20251118... \
  --status "PROPOSAL_SENT" \
  --notes "Sent proposal, waiting for approval"
```

### Generate Report
```bash
python DevAge/tools/ultra_audit_crm.py report
```

**Output:**
- Total leads
- Won deals
- Total revenue
- Conversion rates by status and source

---

## Success Metrics (from URGENT_RENT_PLAN.md)

### Primary Metrics
- **Total Revenue:** Target ≥ $3,000 USD
- **Deals Closed:** Target ≥ 2 Standard OR 1 Rush + 1 Standard
- **Time to First Cash:** Target ≤ 5 days

### Secondary Metrics
- **Lead Volume:** Track by channel (HN, Reddit, Twitter, LinkedIn, Email)
- **Conversion Rate:** Leads → Paid Customers (target ≥ 5%)
- **Channel ROI:** Revenue per channel ÷ Time spent

---

## Troubleshooting

### "Sprint engine fails to run"
**Solution:**
```bash
# Check EXPERIMENTS_MERGEPROOF.yaml exists
ls DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml

# Validate YAML structure
python scripts/check_monetization_config.py

# Run manually and check output
python scripts/monetization_sprint.py
```

### "CRM script not found"
**Solution:**
```bash
# Check CRM tool exists
ls DevAge/tools/ultra_audit_crm.py

# Run directly
python DevAge/tools/ultra_audit_crm.py --help
```

### "No leads after posting"
**Possible Causes:**
1. **Timing:** Posted outside peak hours (9am-12pm PT for HN)
2. **Messaging:** Too salesy, not enough value
3. **Channel:** Wrong audience (pivot to different subreddit)

**Action:**
- Refine messaging (lead with problem, not solution)
- Post during peak hours
- Try different channels

### "Leads but no conversions"
**Possible Causes:**
1. **Price too high:** $1,500 is steep without proof
2. **No trust:** No case studies or sample audit
3. **Wrong qualification:** Leads don't have budget/authority

**Action:**
- Offer $1,200 discount for first 3 customers
- Create sample audit (mock report)
- Better qualify leads (ask budget upfront)

---

## Appendix: Channel Copy Reference

**All templates available in:**
- `DevAge/monetization/UltraAudit_Channel_Copies.md` (needs renaming to MergeProof)
- OR: Run `python scripts/manual_launch_assistant.py` for clipboard-ready copy

**Landing Page:**
- Primary: https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html
- Legacy (redirects): https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html

**Gumroad:**
- Standard (3 days): https://devage.gumroad.com/l/mergeproof
- Rush (24 hours): https://devage.gumroad.com/l/mergeproof-rush

---

**Document Version:** 1.0
**Status:** ✅ Production-Ready
**Next Review:** After first sprint execution (Nov 24, 2025)
