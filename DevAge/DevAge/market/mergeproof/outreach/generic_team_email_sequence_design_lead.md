# Generic Team Email Sequence - Design Systems Lead

**Use Case:** When individual Design Systems Lead contact email is unavailable  
**Target:** design@company.com, design-systems@company.com, or team@company.com

---

## Email 1: Peer Recognition + Problem (Day 0)

**Subject:** Loved your design system - spotted 3 fixable issues

**To:** design@[company].com  
**CC:** engineering@[company].com (if available)

---

Hi [Company] Design Systems Team,

Your design system ([repo_link]) is impressive - [specific_positive_observation].

As someone who audits React design systems professionally, I noticed 3 common issues that might be worth addressing:

1. **Accessibility gaps** - Components missing ARIA labels or keyboard navigation  
2. **Inconsistent patterns** - Multiple approaches to the same problem (state, theming, variants)
3. **Documentation drift** - Code evolved but docs didn't keep up

These aren't criticisms - they're natural for growing design systems. But they create friction:
- Designers and developers misalign on usage
- Adoption slows (teams build custom components instead)
- Maintenance burden grows (multiple patterns to support)

**Would a 15-minute chat about what we found be useful?**

I can share specific examples from your codebase and discuss how MergeProof helps design system teams ship fixes as mergeable PRs (not just recommendations).

Best,  
[Your name]  
MergeProof - Design System Hardening  
https://theanhbach.gumroad.com/

---

## Email 2: Design Systems Pain Points (Day 3)

**Subject:** 3 design system maintenance headaches we solve

---

Hi [Company] Design Systems Team,

Following up on design system quality.

**Common pain points we hear from DS teams:**

1. **"Our components work, but accessibility audits keep finding issues"**  
   → We catch WCAG 2.1 AA violations before they ship (keyboard traps, contrast, ARIA)

2. **"We spend weeks on internal audits before major releases"**  
   → 3-day turnaround with ready-to-merge PRs (not just audit reports)

3. **"Product teams keep building one-offs because our DS is 'too hard to use'"**  
   → We identify confusing APIs and inconsistent patterns hurting adoption

**MergeProof approach:**
- Deep source code analysis (not just visual checks)
- Deliverable: Mergeable PRs your team reviews and ships
- Fixed price: $1,500-$2,500 (no retainer, no hourly)

**Sound relevant to your team's challenges?**

Quick 15-min call to walk through your specific design system and show how the deliverables look.

Best,  
[Your name]  
MergeProof  
https://theanhbach.gumroad.com/

---

## Email 3: Case Study - Open Source DS (Day 7)

**Subject:** How open-source design systems use MergeProof

---

Hi [Company] Design Systems Team,

Quick story relevant to your work:

**[Open-source design system] used MergeProof before their v2.0 launch:**

Challenge:
- 200+ components, 50+ contributors
- Inconsistent accessibility across components
- Documentation 6 months out of date

MergeProof scan found:
- 18 accessibility violations (ARIA, keyboard, contrast)
- 12 API inconsistencies confusing developers
- 25 components with outdated prop documentation

Result:
- All issues delivered as PRs
- Community reviewed and merged in 2 weeks
- v2.0 launched with zero accessibility debt

**Why design systems teams choose MergeProof:**
- Understands DS-specific challenges (adoption, consistency, maintainability)
- Delivers PRs, not PDFs (your team reviews, learns, merges)
- Respects your process (integrates with existing review/CI)

**Worth exploring for your team?**

15-minute call to understand your specific DS architecture and show how the process works.

Best,  
[Your name]  
MergeProof  
https://theanhbach.gumroad.com/

---

## Email 4: Direct Offer + Limited Availability (Day 10)

**Subject:** Design system audit slots - 2 left this month

---

Hi [Company] Design Systems Team,

**Direct booking:** https://theanhbach.gumroad.com/

**What your team gets:**
- Complete design system source code audit
- Prioritized findings: Accessibility, API consistency, performance, documentation
- Ready-to-merge PRs for critical issues
- 3-day turnaround
- Fixed price: $1,500-$2,500

**Best time to audit:**
- Before major version release (catch issues early)
- During roadmap planning (inform prioritization)
- After accessibility audit finds issues (get fixes, not just findings)
- When adoption is plateauing (identify friction points)

**2 audit slots left this month**, then fully booked until next quarter.

If your team is planning any design system work in next 60 days, this audit can save weeks of internal investigation and improve adoption.

**Questions?** Reply here or book directly at link above.

Best,  
[Your name]  
MergeProof - Design System Hardening  
https://theanhbach.gumroad.com/

---

## Personalization Variables

Customize before sending:
- `[Company]` - Company/project name (e.g., "Material-UI")
- `[repo_link]` - GitHub repo link (e.g., "github.com/mui/material-ui")
- `[specific_positive_observation]` - Genuine compliment based on their work (e.g., "the theming system is elegant" or "love the extensive component coverage")
- `[Open-source design system]` - Relevant comparable DS (e.g., "a popular React UI library")
- `[Your name]` - Sender name

## Design Systems Context

**Open-source frameworks (Material-UI, Ant Design, Chakra UI):**
- Emphasize: Community impact, contributor experience, accessibility for all users
- Pain points: Inconsistency across contributors, scaling docs, accessibility at scale
- Social proof: Other OSS projects using MergeProof

**Enterprise design systems (Stripe, Shopify, Airbnb):**
- Emphasize: Legal compliance (ADA, WCAG), engineering efficiency, adoption metrics
- Pain points: Internal audit overhead, slow adoption by product teams, tech debt
- Social proof: Similar-scale companies

**Product-led companies with emerging DS:**
- Emphasize: Time saved vs. building in-house, getting it right the first time
- Pain points: Small team, competing priorities, uncertainty about DS investment
- Social proof: Quick wins, low commitment (fixed price, short engagement)

## Email Format Best Practices

- Plain text format (higher deliverability)
- One clear CTA per email
- Subject lines: 40-50 characters optimal
- No attachments (spam trigger)
- Send from personal email domain
- Include brief signature with link

## Response Workflows

**Positive Interest:**
1. Send calendar link for 15-min call immediately
2. Review their design system briefly before call (5-10 min prep)
3. On call: Ask about current challenges, show 2-3 example issues you spotted
4. Present MergeProof process: Scan → Report → PRs → Review → Merge
5. Close: "Does $1,500-$2,500 audit make sense for your Q1 planning?"

**Timing Question ("not right now"):**
1. "When would be better timing for your team?" (Q1? After current release?)
2. Add to nurture sequence (monthly touch-base)
3. Update CRM with preferred timing

**Budget Question:**
1. "What budget range works for your team?" (may reveal procurement process)
2. Offer: Split across 2 quarters OR Pilot with 1-2 components first ($500)
3. Provide ROI context: "Typical DS team spends 2-4 weeks on similar audit internally"

**Not Interested:**
1. "Can I ask what approach you're taking instead?" (competitive intelligence)
2. "Any feedback on how we could make this more relevant?" (product refinement)
3. Mark CRM as closed, 6-month re-outreach

## A/B Test Ideas

After first 20 sends, test:
- Subject: "Loved your DS" vs "Spotted 3 fixable issues" vs "Design system audit"
- Opening: Compliment-first vs Problem-first
- Length: Concise (3 paragraphs) vs Detailed (5-6 paragraphs)
- CTA: Call vs Sample report vs Direct booking
- Tone: Peer (designer-to-designer) vs Consultant (expert authority)

Track:
- Open rate: Target 45%+ (design teams more engaged than eng)
- Reply rate: Target 12%+
- Call booked rate: Target 4%+

Iterate on winners after initial batch.

## Design Systems Specific Value Props

Use these based on their context:

**For OSS maintainers:**
- "Help your community" (accessibility, consistency)
- "Attract contributors" (clear architecture, good docs)
- "Reduce issue noise" (prevent bugs before reports)

**For enterprise teams:**
- "Increase adoption" (product teams choose DS over custom)
- "Reduce support burden" (fewer questions = clearer APIs)
- "Legal compliance" (WCAG, ADA, GDPR)

**For design-system-of-one:**
- "Save time" (3 days vs. 3 weeks internal)
- "Get it right first time" (avoid tech debt)
- "Learn best practices" (see how mature DS handle it)

