# MergeProof Service Definition
**Version:** 3.1 (Experiment-Linked, Pre-Production)
**Last Updated:** 2025-11-20
**Owner:** DevAge
**Legacy Name:** Ultra Audit (rebranded Nov 2025)
**Products:** MergeProof Hardening Audit (Consulting – pilot-ready), MergeProof CI Bot (SaaS – experimental / design-partner only)

---

## Service Overview

**MergeProof** is a professional design system hardening service that delivers actionable technical insights for performance, accessibility, and privacy posture. Designed for engineering teams launching Chrome extensions, component libraries, or design systems built on Storybook or similar frameworks.

**Positioning:** Technical risk reduction, not legal compliance certification.

---

## What We Do (Deliverables)

### 1. Lighthouse Performance Audit
- **Core Web Vitals Analysis:**
  - Largest Contentful Paint (LCP) — Target: <2.5s
  - Cumulative Layout Shift (CLS) — Target: <0.1
  - Interaction to Next Paint (INP) — Target: <200ms
- **Accessibility Compliance:** WCAG 2.1 Level AA (technical checks only)
- **Best Practices:** HTTPS, console errors, deprecated APIs
- **SEO:** Meta tags, structured data, crawlability
- **PWA Readiness:** Manifest, service worker, offline capability

**Deliverable:** PDF section with scores, failing audits, and specific line-by-line fixes.

---

### 2. Technical Privacy Posture Review
- **Chrome Web Store Policy Alignment:**
  - Permission justification mapping (each permission → specific use case)
  - Data collection disclosure accuracy
  - Third-party service documentation
  - Remote code execution check
- **Technical Privacy Risk Factors:**
  - Data minimization assessment (what's collected vs. what's needed)
  - User consent mechanisms (technical implementation review)
  - Data retention policies (code-level review)
  - Right to deletion implementation (API endpoint review)
- **Privacy Policy Review (Technical Only):**
  - Required disclosures present (checklist)
  - Plain-language readability (technical assessment)
  - Contact information accuracy
  - Policy hosting & accessibility

**Deliverable:** Technical privacy posture checklist, policy template (if needed), and CWS submission notes.

**Important:** This is a **technical assessment**, not legal advice. Final compliance certification requires review by your legal/compliance team.

---

### 3. DevTools Protocol (CDP) Analysis
- **Network Optimization:**
  - Waterfall analysis (request sequencing)
  - Bundle size breakdown (JS, CSS, assets)
  - Cache strategy recommendations
  - Third-party request audit
- **Console Diagnostics:**
  - Error categorization (blocking vs. warnings)
  - Source mapping verification
  - Deprecation warnings resolution
- **Performance Profiling:**
  - JavaScript execution time
  - Render-blocking resources
  - Memory leak detection (heap snapshots)
  - Long tasks identification (>50ms)

**Deliverable:** Annotated screenshots, flamegraphs, and prioritized fix list.

---

## What We Do NOT Do (Explicit Boundaries)

**Legal & Compliance:**
- ❌ We do NOT provide legal advice
- ❌ We do NOT certify GDPR/CCPA compliance
- ❌ We do NOT guarantee legal compliance outcomes
- ✅ We DO provide technical privacy posture assessments (risk factors your legal team can review)

**Code Guarantees:**
- ❌ We do NOT guarantee that our PRs will be merged unchanged
- ❌ We do NOT claim "ready-to-merge" as a guarantee
- ✅ We DO deliver merge-candidate PRs that pass your existing CI pipelines
- ✅ Final merge decision remains with your team

**SLA Guarantees:**
- ❌ We do NOT promise 24-hour delivery for comprehensive audits
- ✅ We DO offer realistic SLAs (7-14 business days) with buffer for edge cases

**Scope Boundaries:**
- ❌ We do NOT perform active development or refactoring
- ❌ We do NOT debug unrelated issues
- ✅ We DO provide recommendations + code snippets for identified issues

---

## Deliverables

### Primary Artifacts

1. **Comprehensive PDF Report (20-40 pages)**
   - Executive summary (1 page)
   - Issue inventory (ranked P0/P1/P2 by severity)
   - Before/after metrics table
   - Detailed findings with screenshots
   - Recommended action plan with timeline

2. **Screen Recording Walkthrough (10-15 minutes)**
   - Narrated explanation of top 5 issues
   - Live demonstration of fixes
   - Tool recommendations (Lighthouse CI, bundle analyzers)
   - Q&A preview (anticipated questions)

3. **Merge-Candidate Code Snippets**
   - GitHub Gist or ZIP archive
   - Fixes for common issues:
     - Lazy-loading images (`loading="lazy"`)
     - Preconnect hints for third-party origins
     - Meta tag additions for SEO
     - Service worker template (if PWA audit)
   - Configuration files:
     - `.lighthouserc.json` (CI thresholds)
     - `vercel.json` or `netlify.toml` headers
     - `.gitignore` additions (if secrets exposed)

   **Important:** These are merge-candidate PRs that pass your CI. Final merge decision and any modifications remain with your team.

4. **Privacy Policy Template** (if applicable)
   - CWS-compliant HTML page
   - Markdown version for README
   - Required sections: data collection, permissions, user rights, contact

5. **Lighthouse CI GitHub Action**
   - `.github/workflows/lighthouse-audit.yml`
   - Automated audits on PR creation
   - Badge for README
   - Performance budgets configured

### Support
- **30-Day Email/Slack Support**
  - Implementation questions
  - Clarification on findings
  - Follow-up measurements (if you share updated URLs)
  - **Not included:** Active development, debugging unrelated issues

---

## Pricing

See `DevAge/monetization/MERGEPROOF_PRICING.md` for current pricing tiers.

**All pricing is experiments-driven:**
- Pricing tiers are backed by experiments in `EXPERIMENTS_MERGEPROOF.yaml`
- Only experiments with `status: production` appear in pricing docs (currently none)
- New pricing requires experimental validation before promotion

**Current Status:** ⚠️ Pricing tiers are defined as experiments in `status: "idea"` phase. They will be promoted to `production` after:
- n≥30 validation data points collected
- NNP ≥0.70 (Scientific Pruner approval)
- Metrics logged in validation reports
- Customer validation (NPS, outcomes) documented

---

## Process

### Step 1: Intake (5 minutes)
**Client provides:**
- Storybook URL (public or staging with basic auth)
- Target Chrome extension (if applicable) — ZIP or CWS link
- Specific concerns (optional): "CWS rejected for privacy", "slow LCP on mobile"
- Preferred communication (email or Slack)

**Deliverable:** Confirmation email with estimated completion date.

---

### Step 2: Audit Execution (2-4 hours)
**Automated:**
- Lighthouse CI run (5 URLs: homepage, 2 stories, /docs, /settings)
- Puppeteer + CDP capture (network, console, performance traces)
- Bundle analyzer (Webpack Bundle Analyzer or Vite Rollup plugin)

**Manual:**
- Privacy policy cross-reference with manifest permissions
- CWS policy checklist (18 criteria)
- Accessibility keyboard navigation test (5 key flows)
- Visual regression check (if baseline provided)

---

### Step 3: Report Assembly (1-2 hours)
- Generate PDF with Playwright (headless Chrome → PDF)
- Record walkthrough video (Loom or OBS)
- Package code snippets (GitHub Gist)
- Upload to private Google Drive folder (shared with client)

---

### Step 4: Delivery & Handoff (30 minutes)
- Email with Drive link
- Loom video walkthrough
- Gumroad delivery confirmation
- Calendar invite for optional 15-min Q&A (within 7 days)

---

## Success Criteria

**Client outcomes:**
1. **Clear action plan** — Know exactly what to fix, in what order
2. **Faster time-to-launch** — Avoid CWS rejection loops or performance bottlenecks
3. **Improved metrics** — Measurable LCP/CLS/INP improvements (target: 20%+)
4. **Technical privacy confidence** — Privacy policy and permissions aligned with technical best practices (legal review still required)

**DevAge outcomes:**
1. **High NPS** — Net Promoter Score >70 (would you recommend?)
2. **Repeat business** — 30% of clients book follow-up audits (quarterly cadence)
3. **Case study potential** — Permission to anonymize and publish findings (opt-in)

---

## FAQ

### Q: Do you provide fixes, or just recommendations?
**A:** Recommendations + code snippets. We don't perform active development (refactoring, feature builds), but all suggestions include copy-paste fixes where applicable.

### Q: What if my Storybook is private (behind auth)?
**A:** Share basic auth credentials (we use 1Password for secure storage) or a temporary staging URL. We delete credentials within 7 days post-delivery.

### Q: Can I book multiple audits (quarterly)?
**A:** Yes! Volume discount: 3 audits = 10% off, 6 audits = 20% off. Contact for retainer terms.

### Q: What if I disagree with a finding?
**A:** We welcome feedback! Email us within 7 days, and we'll revise the report (or provide additional context). Our goal is accuracy, not volume.

### Q: Do you provide GDPR/CCPA compliance certification?
**A:** No. We provide technical privacy posture assessments (risk factors, code-level reviews). Final compliance certification requires review by your legal/compliance team. We help you identify technical risk factors that your legal team can evaluate. We do NOT provide legal advice or compliance guarantees.

### Q: Are your PRs guaranteed to merge?
**A:** No. We deliver merge-candidate PRs that pass your existing CI pipelines. Final merge decision and any modifications remain with your team. We focus on delivering high-quality, well-tested code that aligns with your standards.

---

## Technical Stack

**Tools used for audits:**
- **Lighthouse CI** — Core Web Vitals, accessibility, SEO
- **Puppeteer + CDP** — Network, console, performance traces
- **Webpack Bundle Analyzer / Vite Rollup** — Bundle size breakdown
- **axe DevTools** — Accessibility deep-dive (WCAG 2.1)
- **Chrome DevTools** — Memory profiling, render performance
- **Manual review** — Privacy policy, CWS compliance checklist

**Report generation:**
- **Playwright** — Headless Chrome → PDF export
- **Loom** — Video walkthroughs
- **GitHub Gist** — Code snippet hosting
- **Google Drive** — Secure delivery

---

## Scientific Validation

This service definition is wired into the experiments in `DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml` and the AiCan Scientific Gate, but **MergeProof-specific experiments are currently pre-validation**.

**Current state (2025-11-20):**
- All MergeProof experiments in `EXPERIMENTS_MERGEPROOF.yaml` are `status: "idea"` (no `running` or `production` experiments yet).
- SLAs in this document are **hypotheses**, not promises backed by n≥10 validation samples for MergeProof.
- The Scientific Gate (`.github/workflows/aican-scientific-gate.yml` + `scripts/scientific_pruner.py`) is implemented, but we have not yet completed a full H₀M cycle for any MergeProof experiment.

**Target guardrails (post-validation):**
- All deliverables MUST match at least one experiment with `status: "production"`.
- All SLAs MUST be backed by validation data (n≥10) with NNP ≥ 0.70.
- All public claims MUST be verified via the Scientific Gate (`scripts/verify_claim.py`), with CI failing on overclaims.

**Changes to this document should follow this path once we have data:**
1. Add or update an experiment definition in `EXPERIMENTS_MERGEPROOF.yaml`.
2. Collect validation data (n≥10) and compute NNP.
3. Obtain Scientific Pruner approval (NNP ≥ 0.70).
4. Promote the corresponding experiment to `status: "production"` and then update this document.

---

## Contact

**Questions or custom requests?**  
Email: [theanhbach@gmail.com](mailto:theanhbach@gmail.com)  
Typical response time: <4 hours (business days)

**Book now:**
- See `DevAge/monetization/MERGEPROOF_PRICING.md` for current pricing and Gumroad links

---

## Changelog

- **v3.1 (2025-11-20):** Claims hygiene per CG adversarial analysis
  - Changed version from "Scientifically Validated" to "Beta - In Scientific Validation"
  - Updated Scientific Validation section to reflect actual status (experiments in `idea` phase)
  - Clarified that SLAs are "under active validation" not "backed by validation data"
  - Removed false claims about production status and verified claims
  - Added explicit status requirements for production promotion
  - Updated pricing section to reflect `idea` status, not `CANDIDATE`/`READY`
- **v3.0 (2025-11-20):** Complete refactor per adversarial analysis
  - Added explicit "What We Do NOT Do" section
  - Removed problematic claims (GDPR/CCPA compliance guarantee, removed "ready-to-merge" guarantee, removed 24h SLA)
  - Reframed privacy review as "technical posture assessment"
  - Reframed PRs as "merge-candidate" instead of previous guarantee language
  - Wired to Scientific Method framework (experiments-driven)
  - Added Scientific Validation section (overstated - fixed in v3.1)
- **v2.0 (2025-11-18):** Rebranded from "Ultra Audit" to "MergeProof"
- **v1.0 (2025-10-25):** Initial service definition (as Ultra Audit)
