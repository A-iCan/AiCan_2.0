# Carbon Design System - Consent-First Issue Submission

## Terminal C: Submit Consent-First Issue

### Step 1: Confirm Target Repository

The Carbon Design System has multiple repositories. Confirm the correct target:

**Options:**
- `carbon-design-system/carbon` - Main Carbon components
- `carbon-design-system/carbon-website` - Documentation site
- `carbon-design-system/carbon-for-ibm-dotcom` - IBM.com specific

**Recommended:** `carbon-design-system/carbon` (for Storybook improvements)

### Step 2: Review Contribution Guidelines

Before submission, review:
```bash
gh repo view carbon-design-system/carbon --web
# Navigate to CONTRIBUTING.md
```

### Step 3: Submit Issue

```bash
# Set the target repo
export CARBON_REPO="carbon-design-system/carbon"

# Submit the consent-first issue
gh issue create --repo "$CARBON_REPO" \
  --title "Proposal: Measurable Performance and Privacy Hardening (Consent-First) for Carbon's Storybook" \
  --body-file marketing/CARBON_DESIGN_SYSTEM_ISSUE_DRAFT.md

# Save issue number for tracking
echo "Issue created - awaiting maintainer consent"
```

### Step 4: Monitor Response

```bash
# List issues to get the number
gh issue list --repo "$CARBON_REPO" --author "@me" --limit 5

# View specific issue
gh issue view [ISSUE_NUMBER] --repo "$CARBON_REPO"

# Watch for comments
gh issue view [ISSUE_NUMBER] --repo "$CARBON_REPO" --comments
```

## Next Steps After Consent

Once maintainers approve:

1. **Fork the repository**
2. **Run baseline measurements** (Lighthouse, Web Vitals)
3. **Create proof PRs** (one for performance, one for privacy)
4. **Include AGENT_META** with H0M fields in PR bodies
5. **Attach reproducible artifacts** (Lighthouse JSON, before/after screenshots)
6. **Document rollback plans** in each PR

## Safety Gates

- ✅ **Consent-first:** No PRs without explicit approval
- ✅ **Small scope:** Minimal, reversible changes only
- ✅ **Evidence-based:** Measurable improvements with artifacts
- ✅ **Professional:** Clear communication, respect maintainer time
- ✅ **Zero intrusion:** Avoid security/workflow-critical paths

## Proof PR Template (After Consent)

### Performance PR Body:
```markdown
## Measurable Performance Improvement

<!--AGENT_META
confidence: 0.95
h0m_hypothesis: performance_improvement_cls_lcp
kasd_phase: execute
svc_target: web_vitals_improvement
blast_radius: storybook_assets_only
rollback_plan: revert_commit_or_pr
-->

### Changes
- [Specific optimization, e.g., "Add explicit dimensions to hero images"]

### Evidence
- **Before:** CLS: 0.15, LCP: 3.2s (Lighthouse JSON attached)
- **After:** CLS: 0.05, LCP: 2.1s (Lighthouse JSON attached)
- **Delta:** -67% CLS, -34% LCP

### Reproduction
```bash
# Baseline
lighthouse https://[carbon-storybook-url] --output json --output-path before.json

# After PR merge
lighthouse https://[carbon-storybook-url] --output json --output-path after.json
```

### Rollback
Revert this commit: `git revert [SHA]`
```

### Privacy PR Body:
```markdown
## Privacy Hardening (Defense-in-Depth)

<!--AGENT_META
confidence: 0.95
h0m_hypothesis: privacy_compliance_improvement
kasd_phase: execute
svc_target: eliminate_unnecessary_tracking
blast_radius: config_only
rollback_plan: revert_commit_or_pr
-->

### Changes
- [Specific hardening, e.g., "Remove unused analytics tracker"]

### Evidence
- **Before:** [List tracking calls/PII exposure]
- **After:** [Verification checklist]
- **Config diff:** [Attach before/after config]

### Verification
- ✅ No breaking changes
- ✅ Storybook functional
- ✅ Zero production impact

### Rollback
Revert this commit: `git revert [SHA]`
```

## Contact

**Agent:** CU3  
**SOP:** v17.2  
**GTM:** MergeProof (consent-first OSS engagement)

