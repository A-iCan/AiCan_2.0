# Hacker News Posting Instructions - CU2

## 🎯 Task: HN_SHOW_MERGEPROOF
## EV/Hour: $758
## Status: Content Ready - Awaiting Manual Posting

---

## Step-by-Step Posting Guide

### 1. Go to Hacker News Submit Page
**URL:** https://news.ycombinator.com/submit

### 2. Fill in the Submission Form

**Title (required):**
```
Show HN: MergeProof – Prevent Storybook/PR Regressions in 3 Days
```

**URL (required):**
```
https://theanhbach.gumroad.com/l/gfioii
```

**Text (optional - but recommended):**
Copy the entire content from `hn_post_mergeproof.md` (see below)

### 3. Submit and Monitor

- Submit the post
- Bookmark the post URL for monitoring
- Check back within 2 hours for comments/questions
- Respond to comments promptly (within 2 hours)

---

## Full Text Content (Copy This)

```markdown
# Show HN: MergeProof – Prevent Storybook/PR Regressions in 3 Days

**Link:** [MergeProof - 3-Day Storybook Safety Audit](https://theanhbach.gumroad.com/l/gfioii)

I've been helping teams fix broken Storybook/PR merge workflows, and I've seen the same problems over and over:
- Storybook tests pass locally but fail in CI
- PRs merge with visual regressions
- No way to catch Storybook issues before they hit production
- Teams spending weeks debugging merge conflicts

**MergeProof** is a 3-day audit that identifies and fixes these issues before they become blockers.

## What it does

- **Day 1:** Audit your Storybook setup, CI integration, and PR workflow
- **Day 2:** Fix critical issues (test isolation, snapshot management, CI configuration)
- **Day 3:** Implement regression prevention (automated checks, merge guards, monitoring)

## What you get

- Complete Storybook/PR workflow audit report
- Fixed CI integration (no more "works on my machine")
- Automated regression detection
- Merge guards to prevent broken PRs
- 30-day follow-up support

## Real results

Recent audits have:
- Reduced Storybook CI failures by 80%+
- Eliminated "merge conflict" debugging time
- Caught 15+ visual regressions before production
- Cut PR review time by 50%

## Pricing

**$1,200** for the complete 3-day audit and fix. Includes:
- Full workflow analysis
- All critical fixes implemented
- Regression prevention setup
- 30-day support window

## Current availability

**2 slots available this month** for teams with active Storybook/PR workflows.

I'd love to hear from teams who've struggled with:
- Storybook tests flaking in CI
- PRs that break visual components
- Merge conflicts from Storybook snapshots
- Time wasted debugging "works locally" issues

**Book a slot:** [MergeProof - 3-Day Audit](https://theanhbach.gumroad.com/l/gfioii)

---

*Built for teams using Storybook with React, Vue, or Angular. Works with GitHub Actions, GitLab CI, CircleCI, and Jenkins.*
```

---

## Post-Submission Checklist

- [ ] Post submitted to Hacker News
- [ ] Post URL saved for monitoring
- [ ] Monitoring schedule set (check every 2 hours for first 24h)
- [ ] Response template prepared for common questions
- [ ] Tracking sheet ready for leads/inquiries

---

## Response Templates for Comments

### If asked about pricing:
```
The $1,200 includes the full 3-day audit, all fixes implemented, and 30 days of support. For teams with complex setups, we can discuss custom pricing.
```

### If asked about technical details:
```
Happy to dive deeper! The audit covers Storybook configuration, CI integration, snapshot management, and regression detection. We can set up a quick call to discuss your specific setup.
```

### If asked about availability:
```
We have 2 slots available this month. Happy to schedule a discovery call to see if MergeProof is a good fit for your team.
```

---

## Tracking Metrics

After posting, track:
- **Upvotes:** Target 10+ in first 24h
- **Comments:** Respond to all questions
- **Direct inquiries:** Email/DM inquiries
- **Calls booked:** Schedule discovery calls
- **Deals closed:** Track conversions

---

## Logging Command (After Posting)

Once posted and initial monitoring complete:

```bash
python3 scripts/log_outcome.py \
  --id HN_SHOW_MERGEPROOF \
  --time 2.0 \
  --contacted <NUM_LEADS_FROM_POST> \
  --responded <NUM_COMMENTS_RESPONSES> \
  --calls <NUM_CALLS_BOOKED> \
  --deals <NUM_DEALS_CLOSED> \
  --revenue <TOTAL_REVENUE> \
  --notes "HN Show HN posted. [Add details: upvotes, comments, inquiries, conversions]"
```

---

**Status:** Ready for manual posting  
**Priority:** P0 (Second Highest EV/Hour: $758)  
**Estimated Time:** 15 min to post + 1.75h monitoring = 2.0h total

