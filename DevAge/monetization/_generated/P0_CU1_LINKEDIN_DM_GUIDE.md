# P0 Execution Guide: CU 1 - LINKEDIN_DMS_WARM (Rank #1 EV)

## 🎯 Target: 20 Warm Contacts
## Timebox: 1.5 hours
## EV/Hour: $888

---

## LINKEDIN_DM Template (Use personal LinkedIn account)

**Template (Shorter, less formal):**

```
Hi [Name],

Love the [Project/Work] you've been doing. I noticed your team uses Storybook for component development.

We've built MergeProof to QA component libraries before merge - it catches visual regressions and CI issues before they hit production. Running a pilot this week and would love to show you one finding on your [Repo/Storybook].

Are you free for a quick 15-minute chat this week?

Best,
[Your Name]
```

---

## Execution Steps

1. **Identify 20 warm contacts** who:
   - Use Storybook in their tech stack
   - Work at companies with active PR workflows
   - Are decision-makers or technical leads

2. **Personalize each DM:**
   - Mention their specific project/work
   - Reference their Storybook usage (if visible)
   - Keep it conversational and brief

3. **Track responses:**
   - Log leads who respond
   - Schedule calls for interested parties
   - Follow up within 24 hours

---

## Logging Command (Run AFTER execution):

```bash
python3 scripts/log_outcome.py \
  --id LINKEDIN_DMS_WARM \
  --time 1.5 \
  --contacted 20 \
  --responded <NUM_RESPONSES> \
  --calls <NUM_CALLS_BOOKED> \
  --deals <NUM_DEALS_CLOSED> \
  --revenue <TOTAL_REVENUE> \
  --notes "Day 2 execution complete. CU 1 - LinkedIn DMs to warm contacts."
```

---

## Success Criteria

- ✅ 20 DMs sent to warm contacts
- ✅ At least 3-6 responses (15-30% response rate)
- ✅ 2-3 calls booked
- ✅ Outcome logged within 2 hours of execution

---

**Status:** Ready for CU 1 execution  
**Priority:** P0 (Highest EV/Hour: $888)

