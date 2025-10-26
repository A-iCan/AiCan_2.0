# Proposal: Performance & Privacy Hardening (Consent-First)

Hello maintainers! We'd love to contribute two targeted improvements to your Storybook-based design system, aligned to your roadmap and quality gates. We will not open PRs without your consent.

## Why (Value)
- Performance (Core Web Vitals): measurable CLS/LCP/INP improvements, backed by reproducible scripts
- Privacy hardening: remove/replace trackers or mask PII; document data flows; improve CSP and consent UX if applicable

## What (Scope)
1) Performance PR
   - E.g., font-display + preconnect/preload, explicit media dimensions, image optimization, bundle split
   - Metrics: Lighthouse before/after, Web Vitals deltas; reproducible CLI

2) Privacy PR
   - E.g., eliminate unused trackers, anonymize telemetry, tighten CSP, remove PII in logs
   - Evidence: diff + validation checklist (no PII), clear docs

## How (Process)
- We provide: small, focused diffs; reproducible measurement scripts; rollback plan; PR body with machine-readable AGENT_META (meta only, no secrets)
- You provide: consent, review guidance, constraints, and acceptance criteria

If you are open to it, please confirm:
- [ ] Consent to proceed
- [ ] Specific constraints/paths to avoid
- [ ] Preferred measurement targets (URLs) and environment notes
- [ ] Any policy/gov requirements we should satisfy

Thank you for your time and stewardship!

