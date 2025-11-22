# Warm Email Execution Script - CU2

## ⚡ Quick Start: Execute in 2 Hours

### Phase 1: Research (30 minutes)

**Step 1: Find Public Storybooks (15 min)**
```bash
# Use these search strategies:
1. GitHub: Search "storybook" + "deploy" + language:javascript
2. Netlify: Search site:netlify.app storybook
3. Vercel: Search site:vercel.app storybook
4. Design System directories: Check public design system showcases
```

**Step 2: Identify Issues (10 min)**
- Open each Storybook in browser
- Check browser console for errors
- Look for visual inconsistencies
- Check load times (performance)
- Note broken components

**Step 3: Find Contacts (5 min)**
- LinkedIn: Search "Engineering Lead" + company name
- GitHub: Check repo contributors
- Company website: Find team pages
- Email format: Try common patterns (first.last@company.com)

---

### Phase 2: Personalization (45 minutes)

**For each target (3 min per email):**
1. Open `WARM_EMAIL_DRAFTS.md`
2. Choose appropriate template (Visual/Performance/Error)
3. Personalize:
   - Replace placeholders
   - Add specific issue found
   - Add company/project reference
   - Verify contact name
4. Save to email draft or tracking sheet

**Target:** 15 emails personalized

---

### Phase 3: Sending (45 minutes)

**Batch 1: Send 5 emails (15 min)**
- Send at 9:00 AM (or appropriate time)
- Space out by 2-3 minutes
- Track in tracking sheet

**Batch 2: Send 5 emails (15 min)**
- Send at 10:00 AM
- Space out by 2-3 minutes
- Track in tracking sheet

**Batch 3: Send 5 emails (15 min)**
- Send at 11:00 AM
- Space out by 2-3 minutes
- Track in tracking sheet

---

### Phase 4: Logging (Immediate)

**After sending all emails:**

```bash
cd /Users/nguythe/AiCan_2.0

python3 scripts/log_outcome.py \
  --id WARM_EMAIL_PROOF \
  --time 2.0 \
  --contacted <NUM_EMAILS_SENT> \
  --responded 0 \
  --calls 0 \
  --deals 0 \
  --revenue 0.0 \
  --notes "Day 2 execution complete. CU 2 - Warm emails sent. [Add: number sent, companies targeted, issues identified]"
```

**Update after responses (within 24-48 hours):**

```bash
python3 scripts/log_outcome.py \
  --id WARM_EMAIL_PROOF \
  --time 2.0 \
  --contacted <NUM_EMAILS_SENT> \
  --responded <NUM_RESPONSES> \
  --calls <NUM_CALLS_BOOKED> \
  --deals <NUM_DEALS_CLOSED> \
  --revenue <TOTAL_REVENUE> \
  --notes "Updated: [Add response details, calls booked, deals closed]"
```

---

## Success Metrics

- ✅ 15-20 emails sent
- ✅ Each email includes 1-2 concrete proof points
- ✅ 3-5 responses expected (20-30% response rate)
- ✅ 1-2 calls booked
- ✅ Outcome logged

---

## Time Breakdown

| Phase | Time | Activity |
|-------|------|----------|
| Research | 30 min | Find targets, identify issues, find contacts |
| Personalization | 45 min | Draft 15 personalized emails |
| Sending | 45 min | Send in 3 batches (5 each) |
| **Total** | **2.0h** | **Complete execution** |

---

## Files Reference

- **Targets:** `WARM_EMAIL_TARGETS.md`
- **Drafts:** `WARM_EMAIL_DRAFTS.md`
- **Guide:** `P0_CU2_WARM_EMAIL_GUIDE.md`
- **This Script:** `WARM_EMAIL_EXECUTION_SCRIPT.md`

---

**Status:** Ready for immediate execution  
**Priority:** P0 (Rank #3, EV: $617/hr)  
**Start Time:** Now

