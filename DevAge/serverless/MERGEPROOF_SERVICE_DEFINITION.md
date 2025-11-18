# MergeProof Service Definition
**Version:** 2.0
**Last Updated:** 2025-11-18
**Owner:** DevAge
**Legacy Name:** Ultra Audit (rebranded Nov 2025)

---

## Service Overview

**MergeProof** is a professional Storybook analysis service that delivers actionable insights for privacy compliance, UX performance, and technical quality. Designed for teams launching Chrome extensions, component libraries, or design systems built on Storybook.

---

## Scope of Work

### 1. Lighthouse Performance Audit
- **Core Web Vitals Analysis:**
  - Largest Contentful Paint (LCP) — Target: <2.5s
  - Cumulative Layout Shift (CLS) — Target: <0.1
  - Interaction to Next Paint (INP) — Target: <200ms
- **Accessibility Compliance:** WCAG 2.1 Level AA
- **Best Practices:** HTTPS, console errors, deprecated APIs
- **SEO:** Meta tags, structured data, crawlability
- **PWA Readiness:** Manifest, service worker, offline capability

**Deliverable:** PDF section with scores, failing audits, and specific line-by-line fixes.

---

### 2. Privacy Compliance Review
- **Chrome Web Store Policy Alignment:**
  - Permission justification mapping (each permission → specific use case)
  - Data collection disclosure accuracy
  - Third-party service documentation
  - Remote code execution check
- **GDPR/CCPA Compliance:**
  - Data minimization assessment
  - User consent mechanisms
  - Data retention policies
  - Right to deletion implementation
- **Privacy Policy Review:**
  - Required disclosures present
  - Plain-language readability
  - Contact information accuracy
  - Policy hosting & accessibility

**Deliverable:** Privacy compliance checklist, policy template (if needed), and CWS submission notes.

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

3. **PR-Ready Code Snippets**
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

| Tier | Price | Delivery | Use Case |
|------|-------|----------|----------|
| **Standard** | $1,500 | 3 business days | Planned launches, roadmap improvements |
| **Rush** | $2,500 | 24 hours | Blocking CWS rejection, critical launch dates |

**Payment:** Gumroad (credit card, PayPal). Invoice provided upon completion.  
**Refund Policy:** 100% refund if delivery exceeds SLA by >24 hours (Standard) or >6 hours (Rush).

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
4. **Compliance confidence** — Privacy policy and permissions aligned with policies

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

## Contact

**Questions or custom requests?**  
Email: [theanhbach@gmail.com](mailto:theanhbach@gmail.com)  
Typical response time: <4 hours (business days)

**Book now:**
- Standard (3 days): https://devage.gumroad.com/l/mergeproof
- Rush (24 hours): https://devage.gumroad.com/l/mergeproof-rush

---

## Changelog

- **v2.0 (2025-11-18):** Rebranded from "Ultra Audit" to "MergeProof"
- **v1.0 (2025-10-25):** Initial service definition (as Ultra Audit)


