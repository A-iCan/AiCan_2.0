# MergeProof Outreach Email Template

**Purpose:** Direct, honest email for reaching out to potential clients  
**Tone:** Scientific, professional, no hype  
**Version:** v0.1  
**Last Updated:** 2025-11-23

---

## Email Template

**Subject:** Quick safety check on your main repo

---

Hi [Name],

I'm working on a small tool called **MergeProof** that runs structured "red-flag" audits on repos.

Instead of just saying "CI passed", MergeProof:
- pins the audit to a specific commit,
- runs your existing tests under a hardened harness,
- and returns a numeric **risk score** plus an **ALLOW / NEEDS_REVIEW / BLOCK** verdict, with a short Red-Flag report.

I'm offering a limited number of **v0.1 Red-Flag Audits** at **$1,500** for teams with at least a minimal test suite on their main repo. The deliverables are:
- a research-grade audit (commit, engine version, and logs captured),
- a 5–10 page report on the top red flags,
- and a 60-minute call to walk through the findings.

**Real example:** On our own internal repo, MergeProof flagged a 0.65 risk (BLOCK) with 9 high-severity findings — mostly potential credential leaks we hadn't caught. We apply the same rigor to your code.

Would you be open to letting me run one on your main repo in the next 1–2 weeks?

If you're interested, just reply with a repo link (or we can hop on a quick call first).

– [Your Name]

**P.S.** I have an MD-PhD background and treat code audits with the same scientific rigor as research trials. Every audit is reproducible and defensible.

---

## LinkedIn DM Template (Shorter)

Hi [Name],

I built a small tool called MergeProof that does structured "red-flag" audits on repos. Instead of just "CI passed", it gives you a risk score + ALLOW/BLOCK verdict with a reproducible audit trail.

I'm offering v0.1 audits at $1,500 for teams with at least a minimal test suite. Real example: on our own repo, it flagged 0.65 risk (BLOCK) with 9 high-severity findings.

Would you be open to a quick chat about running one on your main repo?

– [Your Name]

---

## Customization Notes

### Personalization

- **Mention specific context:** If you know their tech stack, recent incidents, or challenges, reference them
- **Keep it short:** This template is intentionally brief; don't add hype
- **Be honest:** If you're still in early stages, say so

### Pricing

- **Standard:** $1,500 (3-5 days)
- **Rush:** $2,500 (24 hours)

Adjust based on:
- Repo size/complexity
- Urgency
- Relationship (early clients might get a discount)

### Follow-Up

**If no response after 3-5 days:**
- Send a brief follow-up: "Just wanted to make sure this didn't get buried. Still interested in a quick chat?"
- If still no response after 7 days, move on

**If they respond positively:**
- Send the one-pager (`MERGEPROOF_RED_FLAG_AUDIT_ONEPAGER.md`)
- Schedule a 15-minute intake call
- Confirm repo access and timeline

---

## What NOT to Include

- Claims about GDPR/CCPA compliance audits
- Web performance optimization promises
- "Merge-ready PRs" automation
- Generic AI marketing clichés
- Unproven outcome numbers
- Self-serve SaaS promises

---

## Success Metrics

Track:
- **Response rate:** % of emails that get a reply
- **Conversion rate:** % of responses that become paid audits
- **Time to close:** Days from first contact to signed engagement
- **Client feedback:** What resonated, what didn't

---

## Sample Follow-Up (If They Ask Questions)

**Q: "How is this different from just running CI?"**

**A:** CI tells you whether your tests passed. MergeProof asks: *do your tests actually give you confidence to merge this commit?* We add a risk score and ALLOW/BLOCK verdict on top of your existing tests, and we capture enough metadata for you to reproduce and compare audits over time.

**Q: "What if we don't have many tests?"**

**A:** MergeProof works best with at least a minimal test suite. If you don't have automated tests yet, we're happy to point you to partners who can help set that up first. MergeProof is focused on repos that already have some test coverage.

**Q: "Can you do this for multiple repos?"**

**A:** Each audit is focused on one repo and one branch. We can do multiple repos as separate engagements. This keeps each audit reproducible and focused.

---

**Keep it simple, honest, and focused on code & test integrity audits.**

