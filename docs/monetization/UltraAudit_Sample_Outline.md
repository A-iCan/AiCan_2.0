## Ultra Audit: Sample Audit Outline (Redacted)

### 1. Executive Summary & Impact
- Finding: **[CRITICAL] PII Leakage Risk via unmanaged external scripts.**
- Metric: **LCP Regression** (Before: 4.5s; After fix: 2.2s).
- Estimated Financial Impact: **$50k/year** in lost conversion + compliance risk.

### 2. Critical Findings & Code Examples (3-5 pages)
1. **Compliance / PII Risk (GTM)**
   - *Symptom:* Unsanitized `dataLayer.push` exposing hashed emails.
   - *Code Example:* `window.dataLayer.push({ user_email: window.user.email });`
   - *Remediation:* Introduce `piiSanitize()` helper + server-side hashing.

2. **Performance Debt (Render-blocking CSS)**
   - *Symptom:* 480KB legacy CSS loaded globally on every route.
   - *Code Example:* `<link rel="stylesheet" href="/static/legacy.css" />`
   - *Remediation:* Split critical CSS + lazy-load marketing-only bundle.

3. **Security Invariant (Admin API Leakage)**
   - *Symptom:* `/api/admin/reports` accessible with viewer token.
   - *Code Example:* Missing `requireRole('admin')` guard in handler.
   - *Remediation:* Centralize RBAC decorator + regression tests.

### 3. Recommended Remediation Timeline
| Priority | Workstream | ETA | Owner |
|----------|------------|-----|-------|
| P0 | Data layer sanitization + consent logging | 48h | Eng Lead |
| P1 | CSS segmentation + CDN cache policy | 5d | Perf Pod |
| P1 | RBAC hardening + monitoring alerts | 5d | Security |

### 4. Reporting Package
- Redacted PDF (15 pages) with before/after metrics.
- Loom walkthrough (7 min) showing measurable uplift.
- GitHub-ready PR templates for all three fixes.
