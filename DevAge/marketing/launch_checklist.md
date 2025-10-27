# Ultra Audit Launch Checklist (P0)

## Pre-Launch (Complete Before Posting)

### Technical Readiness
- [x] Landing page live and returning 200
  - URL: https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html
  - Verify: `curl -I https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html`
- [x] Payment links present (Gumroad/Stripe test keys set)
  - Verify: `gh secret list --repo teano-uTTu-9788/AiCan_2.0 | grep STRIPE`
- [x] Primary CTA instrumented with UTM
  - Check landing page source for utm parameters
- [ ] Test purchase flow (end-to-end)
  - Use Stripe test card: 4242 4242 4242 4242
  - Verify webhook fires
  - Check message_bus.jsonl for event

### Content Readiness
- [x] HN post drafted and reviewed
  - Location: marketing/ultra_audit_hn_post.md
- [x] Social assets drafted
  - Location: marketing/social_posts.md
- [ ] Response templates prepared
  - Review marketing/ultra_audit_hn_post.md "Response Templates" section
- [ ] One-pager PDF created (optional)
  - Location: marketing/one_pager.pdf

### Team Readiness
- [ ] Assign war-room roles:
  - **GG (Governor):** Final sign-off and strategic decisions
  - **CU (Cursor):** Monitoring, ops, immediate fixes
  - **CC (Claude Code):** Agent coordination, automation
  - **Tu (User):** Marketing execution, community engagement
- [ ] Set up monitoring dashboard
  - Message bus tail: `tail -f /Users/nguythe/DevAge/bus/message_bus.jsonl`
  - Stripe dashboard: https://dashboard.stripe.com/test/payments
  - Analytics: landing page traffic

---

## Launch Day (Execute in Order)

### Morning (9:00 AM - 12:00 PM PT)

**9:00 AM PT - Hacker News**
- [ ] Post Show HN using text from marketing/ultra_audit_hn_post.md
- [ ] Monitor for first 30 minutes
- [ ] Respond to early comments (be technical, helpful)
- [ ] Track submission URL for later reference

**9:30 AM PT - Twitter**
- [ ] Post thread (all 5 tweets from marketing/social_posts.md)
- [ ] Add UTM: `?utm_source=twitter&utm_campaign=launch`
- [ ] Pin first tweet to profile

**10:00 AM PT - LinkedIn**
- [ ] Post professional update from marketing/social_posts.md
- [ ] Add UTM: `?utm_source=linkedin&utm_campaign=launch`
- [ ] Share to relevant groups (if applicable)

**10:30 AM PT - Reddit r/webdev**
- [ ] Post using template from marketing/social_posts.md
- [ ] Add UTM: `?utm_source=reddit-webdev&utm_campaign=launch`
- [ ] Monitor for first 60 minutes

**11:00 AM PT - Reddit r/reactjs**
- [ ] Post using template from marketing/social_posts.md
- [ ] Add UTM: `?utm_source=reddit-reactjs&utm_campaign=launch`

**11:30 AM PT - Reddit r/storybook**
- [ ] Post using template from marketing/social_posts.md
- [ ] Add UTM: `?utm_source=reddit-storybook&utm_campaign=launch`

---

## Monitoring & Metrics (First 72 Hours)

### Continuous Monitoring (Every 2-4 Hours)

**Message Bus**
```bash
# Check for purchase events
tail -n 50 /Users/nguythe/DevAge/bus/message_bus.jsonl | grep -E "purchase|inquiry"

# Monitor all recent activity
./scripts/agent_monitor.sh
```

**Stripe Dashboard**
```bash
# Test payments
open https://dashboard.stripe.com/test/payments

# Live payments (after test validation)
open https://dashboard.stripe.com/payments
```

**Landing Page Traffic**
- Check UTM parameters to see which source drives traffic
- Expected: 100-500 visits in first 24h
- Expected: 1-5 inquiries in first 24h
- Expected: 0-2 purchases in first 72h

**Social Engagement**
- HN: Aim for front page (top 30)
- Reddit: Upvote ratio >80%
- Twitter: Monitor replies, RT, engagement
- LinkedIn: Track views, reactions, comments

### Key Metrics to Track

| Metric | Target (24h) | Target (72h) | How to Measure |
|--------|-------------|--------------|----------------|
| Landing page visits | 100-500 | 500-2000 | Analytics |
| HN upvotes | 20-50 | 50-100 | HN page |
| Inquiries (email/form) | 1-5 | 5-15 | Message bus + inbox |
| Demo requests | 0-2 | 2-5 | CTA clicks |
| Purchases | 0-1 | 1-3 | Stripe dashboard |
| Reddit upvotes | 10-30 | 30-80 | Reddit |
| Twitter engagement | 20-50 | 50-150 | Twitter analytics |

### Alert Thresholds

**Immediate Action Required:**
- Payment processing fails (Stripe error rate >10%)
- Landing page returns 404 or 500
- Legal/compliance complaint
- Negative viral response (>50 negative comments)

**Investigate Within 2 Hours:**
- Zero traffic after 2 hours
- Zero inquiries after 8 hours
- Payment webhook not firing
- CTA clicks but no conversion tracking

---

## Emergency Procedures

### Disable Payment Links (If Needed)

```bash
# Remove Stripe keys (reversible)
gh secret remove STRIPE_TEST_KEY --repo teano-uTTu-9788/AiCan_2.0
gh secret remove STRIPE_LIVE_KEY --repo teano-uTTu-9788/AiCan_2.0

# Restore later
gh secret set STRIPE_TEST_KEY --repo teano-uTTu-9788/AiCan_2.0 --body "sk_test_..."
```

### Emergency Landing Page Fix

```bash
# Create hotfix branch
cd /Users/nguythe/DevAge
git checkout -b hotfix/landing-page main

# Make changes to landing page
# ... edit files ...

# Commit and push
git add .
git commit -m "hotfix: landing page emergency fix"
git push origin hotfix/landing-page

# Create and merge PR immediately
gh pr create --repo teano-uTTu-9788/AiCan_2.0 --head hotfix/landing-page --base main --title "hotfix: landing page" --body "Emergency fix"
gh pr merge --repo teano-uTTu-9788/AiCan_2.0 --head hotfix/landing-page --squash
```

### Rollback Landing Page (Nuclear Option)

```bash
# Find previous working commit
git log --oneline | grep "landing page"

# Revert to specific commit
git revert <commit-hash>
git push origin main
```

### Communication Template (If Issues)

**For HN/Reddit:**
```
Quick update: We're experiencing [issue]. Working on a fix now. 
For anyone interested, we'll honor launch pricing once resolved. 
Drop your email here: [contact]
```

**For Twitter:**
```
Temporarily pausing new orders while we fix [issue]. 
Launch pricing extended for 24h. Thanks for your patience!
```

---

## Post-Launch (Day 3-7)

### Day 3 Review
- [ ] Review conversion funnel
  - Visits → CTA clicks → purchases
  - Calculate conversion rate
- [ ] Analyze which sources drove conversions
  - UTM breakdown (HN vs Reddit vs Twitter)
- [ ] Identify top questions/objections from comments
- [ ] Create FAQ section for landing page

### Day 7 Review
- [ ] Complete metrics analysis
  - Total visits, inquiries, purchases
  - Cost per acquisition (if any paid promotion)
- [ ] Customer feedback from first buyers
  - Survey: What convinced you?
  - Survey: What concerns did you have?
- [ ] Iterate on messaging/positioning
  - Update copy based on resonant themes
  - Add case studies or testimonials
- [ ] Plan next marketing push (if needed)
  - Product Hunt
  - Newsletter partnerships
  - Indie Hackers

### Ongoing (Week 2+)
- [ ] Set up customer onboarding flow
  - Email sequence for new purchases
  - Audit intake form
  - Deliverable template
- [ ] Build case study from first audit
  - Before/after metrics
  - Customer testimonial
- [ ] Optimize landing page based on data
  - Heatmaps, scroll depth
  - A/B test headlines/CTA
- [ ] Plan content marketing
  - Blog posts on component auditing
  - Technical deep-dives
  - Guest posts

---

## War Room Roles & Contact

### GG (Governor) — Final Sign-Off
- **Responsibility:** Strategic decisions, legal/compliance, go/no-go
- **Availability:** On-call first 72 hours
- **Escalation:** Payment issues, legal complaints, major pivots

### CU (Cursor) — Ops & Monitoring
- **Responsibility:** Landing page, monitoring, immediate fixes
- **Availability:** Active first 24 hours
- **Tools:** agent_monitor.sh, message bus, Stripe dashboard
- **Escalation:** Technical failures, page errors

### CC (Claude Code) — Automation & Coordination
- **Responsibility:** Agent coordination, workflow automation
- **Availability:** On-call first 72 hours
- **Tools:** Bus coordination, workflow triggers
- **Escalation:** Agent failures, coordination issues

### Tu (User) — Marketing Execution
- **Responsibility:** Post to platforms, respond to comments, community engagement
- **Availability:** Active first 72 hours
- **Platforms:** HN, Reddit, Twitter, LinkedIn
- **Escalation:** Viral issues, PR opportunities

---

## Success Criteria

### Minimum Viable Launch (P0)
- ✅ Landing page live (200 OK)
- ✅ Payment flow functional (test + live)
- ✅ Posted to HN, Reddit, Twitter, LinkedIn
- ✅ Monitoring active
- ✅ War room assigned

### Successful Launch (P1)
- 100+ landing page visits in 24h
- 5+ inquiries in 72h
- 1+ purchase in week 1
- Front page on HN (top 30) OR top 5 on subreddit

### Exceptional Launch (P2)
- 500+ landing page visits in 24h
- 15+ inquiries in 72h
- 3+ purchases in week 1
- Top 10 on HN OR trending on multiple subreddits

---

## Concise Endpoint

**Stop expanding marketing when:**
1. ✅ Stable conversion funnel (visits → purchases)
2. ✅ 5+ paying customers with successful audits delivered
3. ✅ Positive ROI (revenue > cost)
4. ✅ Customer onboarding automated

Then focus on delivery excellence and word-of-mouth growth.

---

## Next Steps After Launch

1. **Immediate (Week 1):** Execute launch, monitor, respond
2. **Short-term (Week 2-4):** Deliver first audits, gather testimonials
3. **Medium-term (Month 2-3):** Build case studies, optimize funnel
4. **Long-term (Month 4+):** Scale delivery, explore partnerships

---

## Quick Reference Commands

```bash
# Monitor landing page
curl -I https://teano-uttu-9788.github.io/AiCan_2.0/ultra-audit.html

# Monitor message bus
tail -f /Users/nguythe/DevAge/bus/message_bus.jsonl | grep -E "purchase|inquiry"

# Monitor all systems
./scripts/agent_monitor.sh

# Check Stripe payments
open https://dashboard.stripe.com/test/payments

# Emergency: disable payments
gh secret remove STRIPE_TEST_KEY --repo teano-uTTu-9788/AiCan_2.0
```

