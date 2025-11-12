Title: Proposal: Measurable Performance and Privacy Hardening (Consent-First) for Carbon's Storybook

Hello Carbon maintainers,

We'd like to contribute two small, high-signal improvements to your Storybook-based workflows in a consent-first, value-first way. We will not open any PRs without your explicit approval.

Why this helps
- Performance: measurable CLS/LCP/INP improvements that reduce layout shifts and improve perceived speed.
- Privacy/Compliance posture: eliminate unnecessary tracking, mask PII at source, and tighten CSP where applicable.

Proposed scope (two separate, minimal PRs)
1) Performance PR (targeted, reversible)
   - Examples: add explicit image/video dimensions to eliminate CLS; font-display swap + preconnect/preload for fonts; lightweight image optimizations; deferred non-critical JS.
   - Evidence: before/after Lighthouse JSON and Web Vitals deltas; reproducible steps (CLI + URLs).

2) Privacy PR (defense-in-depth, no breaking changes)
   - Examples: remove unused trackers; mask or hash PII in logs; refine CSP; document data-flow boundaries.
   - Evidence: config diffs + privacy verification checklist.

How we execute (professional protocol)
- Small diffs; clear commit messages; PR body includes machine-readable AGENT_META with experiment details (H0M).
- Exact reproduction steps and artifacts (Lighthouse runs, Storybook index sample).
- Rollback plan documented in each PR.
- No secrets; no intrusive changes; strictly avoid workflow/security-critical paths.

Your consent
If you're open to these contributions, please let us know:
- Approved scope (Y/N) and any constraints (paths, perf/privacy priorities).
- Preferred URLs/targets for measurement.
- Any acceptance criteria or policy requirements we must meet.

We appreciate your time and stewardship. If not a fit now, we completely understand and will not proceed without consent.

Thank you!
