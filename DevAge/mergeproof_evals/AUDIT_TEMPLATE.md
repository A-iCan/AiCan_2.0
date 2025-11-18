# MergeProof Audit Evaluation Template
**Purpose:** Standardized logging for internal validation audits  
**Use:** Fill this out for each test audit to build empirical dataset

---

## Audit Metadata

**Audit ID:** MP-AUDIT-001  
**Date Started:** YYYY-MM-DD HH:MM  
**Date Completed:** YYYY-MM-DD HH:MM  
**Total Time:** X days, Y hours  
**Target Repo:** [Repo name/URL]  
**Target Surface:** [Specific pages/components audited]  
**Auditor:** [Your name]  
**Scope:** Standard (3-day) / Rush (24-hour) / Test

---

## Baseline Metrics (Pre-Audit)

### Lighthouse Scores

**Page 1:** [URL]
- Performance: XX
- Accessibility: XX
- Best Practices: XX
- SEO: XX

**Page 2:** [URL]
- Performance: XX
- Accessibility: XX
- Best Practices: XX
- SEO: XX

**Page 3:** [URL]
- Performance: XX
- Accessibility: XX
- Best Practices: XX
- SEO: XX

**Average:**
- Performance: XX
- Accessibility: XX
- Best Practices: XX
- SEO: XX

### Accessibility (WCAG 2.1)

**Tool Used:** [axe / Lighthouse / WAVE / Other]

**Violations Found:**
- Critical: XX
- Serious: XX
- Moderate: XX
- Minor: XX
- **Total: XX**

**Sample Issues:**
1. [Issue description]
2. [Issue description]
3. [Issue description]

### Privacy & Compliance

**Cookie Consent:**
- Present: Yes/No
- Implementation: [Description]
- Issues: [List]

**Privacy Headers:**
- GDPR compliance: Yes/No/Partial
- CCPA compliance: Yes/No/Partial
- Missing headers: [List]

**Third-Party Tracking:**
- Trackers found: [List]
- Consent required: Yes/No

---

## Post-Audit Metrics

### Lighthouse Scores (After Fixes)

**Page 1:** [URL]
- Performance: YY (+XX)
- Accessibility: YY (+XX)
- Best Practices: YY (+XX)
- SEO: YY (+XX)

**Page 2:** [URL]
- Performance: YY (+XX)
- Accessibility: YY (+XX)
- Best Practices: YY (+XX)
- SEO: YY (+XX)

**Page 3:** [URL]
- Performance: YY (+XX)
- Accessibility: YY (+XX)
- Best Practices: YY (+XX)
- SEO: YY (+XX)

**Average:**
- Performance: YY (+XX)
- Accessibility: YY (+XX)
- Best Practices: YY (+XX)
- SEO: YY (+XX)

### Accessibility (WCAG 2.1)

**Violations After Fixes:**
- Critical: YY (-XX fixed)
- Serious: YY (-XX fixed)
- Moderate: YY (-XX fixed)
- Minor: YY (-XX fixed)
- **Total: YY (-XX fixed)**

**Issues Fixed:**
1. [Issue → Fix description]
2. [Issue → Fix description]
3. [Issue → Fix description]

### Privacy & Compliance (After Fixes)

**Cookie Consent:**
- Present: Yes/No
- Implementation: [Description]
- Issues Fixed: [List]

**Privacy Headers:**
- GDPR compliance: Yes/No/Partial
- CCPA compliance: Yes/No/Partial
- Headers Added: [List]

**Third-Party Tracking:**
- Trackers: [Status]
- Consent: [Status]

---

## Pull Request

**PR URL:** [GitHub PR link]  
**Branch:** [Branch name]  
**Files Changed:** XX files, YY insertions(+), ZZ deletions(-)

**Key Changes:**
1. [Change description]
2. [Change description]
3. [Change description]

**Review Status:**
- [ ] Submitted
- [ ] Under Review
- [ ] Approved
- [ ] Merged
- [ ] Rejected (reason: [Notes])

**Reviewer Feedback:**
- [Notes from maintainers/reviewers]

---

## Deliverables

**PR Status:** [Ready-to-merge / Needs changes / Rejected]  
**Report Created:** Yes/No  
**Report URL:** [Link if published]  
**Loom Walkthrough:** Yes/No  
**Loom URL:** [Link if created]

---

## Time Breakdown

**Analysis:** X hours  
**Implementation:** X hours  
**Testing:** X hours  
**Documentation:** X hours  
**Review/Revisions:** X hours  
**Total:** X days, Y hours

**SLA Target:** 3 days (Standard) / 24 hours (Rush)  
**Actual:** X days, Y hours  
**On Time:** Yes/No

---

## Learnings & Adjustments

**What Worked:**
- [Notes]

**What Didn't Work:**
- [Notes]

**Process Improvements:**
- [Notes]

**Tooling Gaps:**
- [Notes]

---

## Statistical Summary

**Performance Improvement:**
- Baseline: XX
- Post-Audit: YY
- Delta: +ZZ (+XX%)

**Accessibility Improvement:**
- Baseline Violations: XX
- Post-Audit Violations: YY
- Fixed: ZZ (-XX%)

**Privacy Compliance:**
- Baseline: [Status]
- Post-Audit: [Status]
- Improvements: [List]

---

## Notes

[Any additional context, edge cases, or observations]

