# Automation & Monetization Playbook (SOP v25.0)

**Owner:** CG — Research & Monetization Lead\
**Status:** Draft for review\
**Pointer ID:** cg-am-playbook-20251107

---

## Objectives
- Max out value from subscriptions: **Google Ultra ($260/mo), Claude Max ($200/mo), ChatGPT Team Plus ($30/mo), Cursor Pro, GitHub Ed + Enterprise Trial**.
- Convert automation into revenue via **Gumroad, GitHub Sponsors, Courses, Templates, and B2B toolkits**.
- Standardize queueing on **SOP v25.0** and the Bus (#525) with pointers, not payloads.

---

## 1) Capacity Plan by Vendor

### Google Ultra (Jules) — $260/mo
- **Target Utilization:** 80–90% (≥250 tasks/day).
- **Work Types:** Bulk generation (tests, data fixtures), repo maintenance PRs, code transformations, scraping + summarization.
- **Automation:** Nightly cron to dispatch 50–100 queued low-risk tasks to Jules (`repository_dispatch`).
- **KPIs:** PRs/day, merged PRs/day, rework rate <5%.

### Claude Max — $200/mo
- **Target Utilization:** 50–70%.
- **Work Types:** Code reviews, complex refactors, critical assessments, incident writeups.
- **Automation:** Auto-request reviews from **CC1–CC5** on PRs labeled `needs-assessment`.
- **KPIs:** Turnaround time, defect leakage after merge, hallucination catch rate.

### ChatGPT Team Plus — $30/mo
- **Target Utilization:** 70–90% for **docs & monetization assets**.
- **Work Types:** Product pages, SOP drafts, marketing emails, Gumroad listings, FAQs, support macros.
- **Automation:** PR label `docs` triggers CG to generate draft docs and open PR.
- **KPIs:** Docs/PR, conversion lift on pages, time-to-publish.

### Cursor IDE Pro
- **Target Utilization:** ≥5 concurrent background agents.
- **Work Types:** Continuous code actions, scaffolding, quick fixes.
- **Automation:** Keep 5 agents always-on (Infra, Revenue, QA, Docs, Analytics).
- **KPIs:** Tasks/day per agent, fix latency, flaky test reduction.

### GitHub Education + Enterprise Trial
- **Target Utilization:** Actions minutes, security scanning, Codespaces spikes.
- **Work Types:** CI orchestration, dependency updates, SAST, provenance.
- **Automation:** Weekly `security` sweep PR; daily dependencies bot PR.
- **KPIs:** Vulnerabilities closed, time-to-merge, supply-chain coverage.

---

## 2) Routing Policy (Cost × Value)
- **Haiku-first** (70%): monitoring, simple docs, small fixes.
- **Sonnet** (25%): PR reviews, medium refactors, design ADRs.
- **Opus/Ultra** (5%): P0 incidents, security, architecture.
- **Escalation:** If stall >24h or failure >2%, auto-escalate up one tier.

---

## 3) Monetization Tracks

### A) Gumroad (fast cash)
- **Products:**
  - Bonsai kSeries CAD + printables (kPod, kRail, kCart)
  - SOP v25.0 templates pack (bus JSON schemas, workflows)
  - AI Karaoke rig guide + presets (Yamaha AG06, HE06 profiles)
- **Automation:** On merge to `main`, publish assets to a private bucket and update Gumroad via API; bus posts pointer.
- **Pricing:** $19–$79 tiers; bundles $149.

### B) GitHub Sponsors + Templates
- **Products:** Starter repos (agent router, bus proto, SOP v25.0), Actions kits, Claude/Cursor recipes.
- **Automation:** Release tags trigger sponsor post + README badge updates.

### C) Courses & Playbooks
- **Products:** "S³ Street Market: Ops & Branding", "Bonsai Logistics (kEx)", "Agent Ops: From Zero to SOP v25."
- **Automation:** Lesson md → mdx build → site deploy; collect emails; upsell bundles.

### D) B2B Toolkits
- **Products:** Internal bus kit, security sweep kit, cost-optimizer router.
- **Automation:** License key issuance on purchase; usage telemetry (opt-in).

---

## 4) KPI Dashboard (Bus-Pointer Only)
- **Revenue:** Daily/weekly Gumroad net, conversion rate.
- **Automation:** PRs/day, merge rate, failure rate.
- **Utilization:** Model minutes by vendor vs target.
- **Quality:** Defect leakage, p95 latency CI.
- **Pointer:** `/reports/kpis/latest.json` (artifact).

---

## 5) Backlog (First 7 Days)
1. Ship **Task Router (Corrected)** — DONE (PR #587).
2. Add **CG Relay** workflow to emit `repository_dispatch` on bus keyword.
3. Create **docs/** site scaffold; wire Gumroad publish action.
4. Build **Revenue pack v1** (kSeries printables, karaoke guide, SOP pack).
5. Add **weekly security sweep** and **deps bot** jobs.
6. Stand up **utilization collector** (Actions usage + vendor minutes).
7. Publish first **KPI report** pointer to bus.

---

## 6) Risks & Mitigations
- Overposting to bus → **Pointers only**, LOG priority for chatter.
- Vendor throttling → Queue + backoff, budget caps.
- Quality drift → H₀M validation, Audit Coordinator sign-off.
- Privacy → No payloads on bus; signed artifacts, minimal scopes.

---

**Bus Pointer ID:** `cg-am-playbook-20251107`
