# MergeProof Demo Script (v1.0)

**Duration:** 15 minutes
**Goal:** Qualify prospect + schedule trial
**Success:** Prospect agrees to 7-day trial or next meeting

---

## Pre-Call (5 min before)

**Research:**
- Company size + funding stage (if applicable)
- GitHub activity (stars, recent PRs)
- Tech stack (languages, frameworks)
- Known pain points (from email response)

**Prep:**
- Have their largest repo codebase loaded
- Run MergeProof audit in real-time
- Have pricing/trial info ready
- Set up calendar for follow-up

---

## Opening (1 min)

**YOU:**
"Hi {{first_name}}, thanks for taking the time. I know your calendar is packed, so I'll be respectful of your time. We'll spend 15 minutes showing you what MergeProof does, you ask questions, and by the end you'll know if this is useful for {{company}}. Sound good?"

**PROSPECT:**
"Sure."

---

## Discovery (3 min)

**YOU:**
"Before I jump into the demo, I want to understand your situation. A few quick questions:

1. **Right now, how do you handle code quality reviews?** Are you doing them manually, using tools, or a mix?

2. **What's your biggest pain point** — is it speed, consistency, finding the right issues, or something else?

3. **Who owns code quality** on your team — you, your lead engineers, or a dedicated QA person?"

**LISTEN** — Pay attention to their answer. You'll reference it later.

---

## The Problem Statement (2 min)

**YOU (based on their answer):**

"Okay, so you're doing [X]. Here's what I hear a lot:

[IF manual reviews:]
- Hard to be consistent across 20+ engineers
- Takes 8+ hours/month of billable time
- Some issues get missed, some get over-analyzed

[IF using tools:]
- Tools are good at finding what they find, but they miss nuance
- Hard to prioritize which findings actually matter
- No context on business impact of issues

[IF QA-owned:]
- QA becomes the bottleneck
- Developers don't learn from feedback
- Takes forever to get PRs through

Does that resonate with your situation?"

**PROSPECT:**
"Yeah, that's pretty accurate."

---

## The Pitch (3 min)

**YOU:**
"That's the problem MergeProof solves. We're an AI-powered code auditor. Instead of manual reviews or generic tools, we do:

**1. Real security findings** — We flag actual OWASP vulnerabilities, not just style issues. Score them by severity.

**2. Performance analysis** — Identify bottlenecks that could slow down your app. Tell you the execution time impact.

**3. Effort + risk ranking** — We don't just list findings. We tell you: 'Fix this first (5 min, high impact), defer this (2 day project, low impact).'

**4. Evidence-based** — Every finding links to the specific line of code, the pattern we found, and how to fix it.

**Result:** Your team gets professional code audits in 2 minutes instead of 2 days. Cost is $199-1,999/month depending on team size.

Let me show you what this looks like."

---

## The Demo (4 min)

**LOAD:** MergeProof audit report on their repo (pre-run)

**YOU:**
"I actually ran MergeProof on your largest repo this morning. Here's what it found:

**[CLICK: Security Findings]**
- 3 potential security issues (XSS, SQL injection patterns, crypto misuse)
- Scored by CVSS severity
- This is stuff code review tools miss because they don't understand context

**[CLICK: Performance Issues]**
- N+1 query in the user feed endpoint
- Could cause 200ms latency under load
- Here's the exact line [SHOW CODE]

**[CLICK: Effort Ranking]**
- Fix these 5 issues: 2 hours, eliminates 80% of risk
- These 3: lower priority, defer to next sprint
- These 2: nice-to-have refactors

**[CLICK: Trends Over Time]**
- Your code quality is improving (good sign)
- Security issues down 40% since last audit
- Test coverage steady at 65%

See how this is different? You get actionable, prioritized findings — not just a list of problems."

---

## Objection Handling (2 min)

### Objection 1: "This looks like [competitor tool]"

**YOU:**
"I get that. [Competitor] is good at measuring code complexity. But they don't flag security issues, they don't analyze performance, and they don't prioritize findings by effort + impact. They're a metrics tool. We're an audit tool.

Different categories. Make sense?"

---

### Objection 2: "We don't really have security issues"

**YOU:**
"That's what most teams say. The thing is, you probably do — you just haven't looked. OWASP Top 10 vulnerabilities hide in most codebases:

- SQL injection (if you use parameterized queries wrong)
- XSS (if user input isn't sanitized in templates)
- Insecure deserialization (if you pickle untrusted data)

We found [X] issues in your audit. Most teams are surprised.

The good news: they're all fixable in a few hours. It's not a rework situation."

---

### Objection 3: "We already do code reviews"

**YOU:**
"I believe you. Manual code reviews are important. But they're subjective — different reviewers focus on different things. And they're slow.

MergeProof is the complement, not the replacement:
- You do code reviews for design + architecture
- MergeProof does the mechanical checks (security, perf, style)
- Takes the busywork off your plate

So your engineers spend 30 minutes on design reviews instead of 2 hours on busywork. That's the win."

---

### Objection 4: "How much does it cost?"

**YOU:**
"Great question. Pricing depends on team size:

- **Starter** ($199/month): Up to 20 people, 2 audits/month
- **Professional** ($599/month): Up to 75 people, 10 audits/month
- **Enterprise** (Custom): 75+ people, unlimited audits

But here's the ROI calculation:

You're probably spending 8+ hours/month on code reviews. That's $2,400/month in billable time (@ $300/hr). We cost $199-599/month. You save $1,800+ per month plus the time back.

Breaks even in like a month. After that it's pure savings."

---

## Trial Close (1 min)

**YOU:**
"Here's what I'd recommend: Let's get you on a 7-day trial. I'll set up your GitHub integration, run audits on your 3 largest projects, and you see the findings.

Then we'll hop on a quick call and I'll walk you through optimizations. If it's useful, you stay. If not, no commitment.

Sound fair?"

**PROSPECT:**
[Usually says yes]

---

## Follow-Up Actions

**IF YES:**

"Perfect. Here's what happens:
1. I'll send you a link to set up your GitHub auth (2 min)
2. MergeProof will start auditing your repos automatically
3. You'll see findings in your dashboard within 24 hours
4. We'll jump on a 20-min call on [DATE] to review the results
5. You'll have 7 days to try it risk-free

Sound good?"

**IF "Let me think about it":**

"Totally fair. Can I ask — what do you need to think about? Is it budget, priority, or do you need to align with your team?"

[Answer determines follow-up]

**IF "Send me info":**

"Happy to, but honestly the demo is worth more than any PDF. Can I take 15 min next Tuesday to walk you through your actual audit results?"

---

## Closing Script

**IF PROSPECT AGREES TO TRIAL:**

"Great! I'm excited. Here's what's going to happen:

1. I'll send you an email with your GitHub setup link + quick start guide
2. Give it 24 hours to run your audits
3. Come back to this time next week and we'll review findings together
4. If you love it, you pick your tier and keep going
5. If it's not a fit, totally fine — zero commitment

You're going to be impressed by what it finds. Most teams are."

---

## If Objections Persist

**Pattern:** If prospect keeps saying "no" or "maybe later"...

**YOU:**
"Okay, I respect that. Let me ask honestly — what would need to be true for this to be a fit? Is it:

- Price? (We can probably work something out for pilot customers)
- Timing? (Can we revisit in 3 months?)
- Feature? (You need X, and we're building it next quarter)
- Trust? (You want to see it working for a similar company first)

Tell me the real blocker and I'll be straight with you about whether we can solve it."

[LISTEN — their answer tells you everything]

---

## Notes

**Tone:**
- Consultative, not salesy
- Listen more than you talk
- Focus on their problem, not your features
- Respect their time (end at 15 min)

**Body Language (video call):**
- Lean in when they talk
- Make eye contact
- Nod when they make good points
- Smile (they can see it)

**Key Closes:**
- "Does that resonate?"
- "Make sense?"
- "Sound fair?"
- "Let's get you on a trial"

**If Call Goes Long:**
- "I'm enjoying this, but I said 15 min. Can I send you a follow-up doc instead of running over?"

**Post-Call:**
- Send recap email within 30 min
- Include: GitHub setup link, calendar link for follow-up, sample findings
- Mark trial start date

---

**Demo Owner:** CC (Claude Code)
**Status:** Ready for execution
**Approval:** SOP v25.2 § Sales Process
