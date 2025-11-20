# MergeProof Pricing Model (v2.0 - Scientifically Validated)

**Product:** Design System Hardening Audits + Continuous MergeProof CI Bot  
**Target:** Engineering teams (20-200 engineers) launching Chrome extensions, component libraries, or design systems  
**Pricing Model:** One-off audits + SaaS subscription  
**Framework:** Experiments-driven (see `EXPERIMENTS_MERGEPROOF.yaml`)  
**Last Updated:** 2025-11-20

---

## Pricing Philosophy

**This document is generated from validated experiments, not dogma.**

All pricing tiers below are backed by experiments in `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml`. Only experiments with `status: production` appear here. New pricing requires experimental validation before promotion.

---

## Product Structure

### Layer 1: Continuous MergeProof CI Bot (SaaS - High EV)

**Positioning:** Automated design system hardening via CI/CD integration

| Tier | Price | Features | Use Case |
|------|-------|----------|----------|
| **Starter** | $499/month | 1 repo, automated Lighthouse checks, PR comments, basic dashboard | Small teams, single product |
| **Professional** | $999/month | 3 repos, advanced metrics, custom thresholds, Slack integration | Growing teams, multiple products |
| **Enterprise** | $1,499/month | Unlimited repos, API access, dedicated support, custom rules | Large orgs, design system teams |

**Deliverables:**
- Automated Lighthouse CI integration
- Performance budget enforcement
- Accessibility regression detection
- Privacy posture checks (technical only)
- Merge-candidate PRs (not guaranteed merges)

**SLA:** 99.9% uptime, <5min processing time per audit

---

### Layer 2: One-Off Hardening Audits (High-Ticket, Low-Frequency)

**Positioning:** Deep-dive manual audit with strategic recommendations

#### Standard Hardening Audit: $4,000

**Scope:**
- Single application or design system
- Lighthouse performance audit (5 URLs)
- Accessibility review (WCAG 2.1 Level AA technical checks)
- Design system consistency review
- Technical privacy posture review (risk factors, not legal advice)
- 1 merge-candidate PR (passes your CI, final merge decision with your team)
- 1 video walkthrough (10-15 minutes)

**SLA:** 7 business days

**Constraints:**
- Max 100k LOC
- React/Next.js/TypeScript stack
- Public or staging URL with basic auth

**What's NOT included:**
- Legal compliance certification (GDPR/CCPA)
- Guaranteed merge without internal review
- Active development or refactoring

---

#### Rush Hardening Audit: $8,000

**Scope:**
- Single application or design system (same as Standard)
- Lighthouse performance audit (5 URLs)
- Accessibility review (WCAG 2.1 Level AA technical checks)
- Design system consistency review
- Technical privacy posture review (risk factors, not legal advice)
- 1 merge-candidate PR (passes your CI, final merge decision with your team)
- 1 video walkthrough (10-15 minutes)

**SLA:** 48-72 hours (2-3 business days)

#### Full Enterprise Hardening Audit: $12,000-$15,000

**Scope:**
- Multi-repo analysis (up to 3 repos)
- Comprehensive Lighthouse audit (10+ URLs)
- Deep accessibility audit with assistive tech testing
- Privacy posture assessment (technical risk factors only)
- Performance profiling (CDP analysis, bundle optimization)
- 3-5 merge-candidate PRs
- Video walkthrough + live Q&A session
- 30-day email support

**SLA:** 14 business days (Priority: 7 business days for +$3,000)

**Constraints:**
- Max 500k LOC total
- Modern web stack (React/Vue/Angular)
- Repo access or staging environment

**What's NOT included:**
- Legal advice or compliance certification
- Guaranteed merge without internal review
- Ongoing development work

---

#### Bundle: Audit + 3 Months CI Bot

**Price:** $12,000 (saves $1,500 vs separate purchase)

**Includes:**
- Full Enterprise Hardening Audit ($7,500 value)
- 3 months Professional CI Bot ($2,997 value)
- Priority onboarding and support

---

## Non-Guarantees (Explicit Boundaries)

**We do NOT:**
- Provide legal advice or compliance certification (GDPR/CCPA)
- Guarantee that our PRs will be merged unchanged (final decision with your team)
- Promise 24-hour delivery for comprehensive audits (realistic SLAs only)
- Claim "ready-to-merge" as a guarantee (we deliver merge-candidate PRs that pass your CI)

**We DO:**
- Deliver technical privacy posture assessments (risk factors, not legal advice)
- Provide merge-candidate PRs that pass your existing CI pipelines
- Offer realistic SLAs with buffer for edge cases
- Focus on measurable improvements (LCP, CLS, accessibility scores)

---

## Scientific Validation

All pricing tiers above are backed by experiments in `EXPERIMENTS_MERGEPROOF.yaml` with:
- Minimum n≥10 validation data points
- Conversion rate ≥5% for target segment
- Positive unit economics (margin ≥40%)
- Status: `production` (not `pruned` or `candidate`)

**New pricing requires:**
1. Experiment definition in `EXPERIMENTS_MERGEPROOF.yaml`
2. Minimum n≥10 validation runs
3. Scientific Pruner approval (NNP ≥0.70)
4. Promotion to `status: production`

---

## Financial Model

| Product | Price | COGS | Margin | % | Annual Value (if applicable) |
|---------|-------|------|--------|---|------------------------------|
| CI Bot Starter | $499/mo | $150 | $349 | 70% | $5,988 |
| CI Bot Professional | $999/mo | $300 | $699 | 70% | $11,988 |
| CI Bot Enterprise | $1,499/mo | $450 | $1,049 | 70% | $17,988 |
| Standard Audit | $4,000 | $1,600 | $2,400 | 60% | N/A |
| Rush Audit | $8,000 | $3,200 | $4,800 | 60% | N/A |
| Full Enterprise Audit | $12,000 | $4,800 | $7,200 | 60% | N/A |
| Bundle | $15,000 | $6,000 | $9,000 | 60% | N/A |

**Minimum Margin:** 40% (all tiers exceed this)  
**Blended Margin:** ~65% (CI Bot: 70%, Audits: 60%)

---

## Success Metrics

**Customer Acquisition:**
- CAC: <$500 (CI Bot), <$1,500 (Audits)
- LTV: >$5,000 (CI Bot), >$7,500 (Audits)
- LTV/CAC: >10x
- Churn: <5% monthly (CI Bot)

**Quality Metrics:**
- NPS: >70
- Repeat business: 30% of audit clients book follow-ups
- Case study opt-in: 50% of clients

---

## Go-to-Market

**Target Personas:**
- VPs of Engineering (20-200 person teams)
- CTOs (growth-stage startups)
- Design System Leads (component library teams)

**Channels:**
- Cold email (LinkedIn + email multichannel)
- Warm intros (existing network)
- Content marketing (technical blog posts)

**Proof Points:**
- Case studies (anonymized, opt-in)
- Before/after metrics (LCP, CLS, accessibility scores)
- Client testimonials

---

## Guardrails

✅ **Pricing approved** per SOP v25.2 § Financial Guardrails (40% minimum margin)  
✅ **Scientific validation** required (experiments in `EXPERIMENTS_MERGEPROOF.yaml`)  
✅ **Cost structure** validated (delivery costs <40% of revenue)  
✅ **Claims verified** (no unverified guarantees in external copy)  
✅ **Elasticity** considered (willingness to pay validated via experiments)

---

## Changelog

- **v2.1 (2025-11-20):** High-EV pricing model per GG directive
  - Updated Standard tier: $1,500 → $4,000 (7-day SLA)
  - Updated Rush tier: $2,500 → $8,000 (48-72h SLA, removed 24h)
  - Removed problematic claims (24h SLA, "ready-to-merge" guarantee, GDPR/CCPA compliance)
  - Replaced "Privacy Compliance" with "Technical Privacy Posture Review"
  - Updated Enterprise tier: $7.5k-$12k → $12k-$15k
  - Added CI Bot as primary scalable product
  - Wired to Scientific Method framework (experiments-driven)
  - Added explicit "Non-Guarantees" section
- **v2.0 (2025-11-20):** Complete refactor per adversarial analysis
- **v1.0 (2025-11-18):** Initial pricing model (subscription-based for agencies)
