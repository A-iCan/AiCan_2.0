# SOP v22 Activation Guide

This guide explains how to activate and use the SOP v22 Unified AgentOps Protocol.

## Quick Start

### 1. Verify Infrastructure

Run the activation script to verify all SOP v22 components are in place:

```bash
bash scripts/activate-sop-v22.sh
```

This will check for:
- ✅ SOP v22 Protocol Document (docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- ✅ P0 Initiatives Document (docs/SOP_V22_P0_INITIATIVES.md)
- ✅ Conformance Workflow (.github/workflows/sop-v22-conformance.yml)

### 2. Review Documentation

Read the comprehensive SOP v22 documentation:

- **[SOP v22: Unified AgentOps Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)** - The complete protocol specification
- **[SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md)** - Mapping to previous SOPs
- **[P0 Initiatives Tracking](./SOP_V22_P0_INITIATIVES.md)** - Master Orchestrator & Google Search fix

### 3. Create Tracking Issue

Create a GitHub issue using the content from `docs/SOP_V22_P0_INITIATIVES.md`:

**Title:** `[P0][SOP-V22] Activate Master Orchestrator & Remediate Critical Tooling`

**Labels:** `P0`, `sop-v22`, `enhancement`

**Body:** Copy the entire content from `docs/SOP_V22_P0_INITIATIVES.md`

### 4. Begin P0 Initiatives

#### Track 1: Master Orchestrator Activation
- **Lead:** CC (Code Orchestrator)
- **Framework:** LangGraph + Student Pack Credits
- **Timeline:** Week 2 of migration
- **Checklist:** See Phase 1-5 in P0 Initiatives document

#### Track 2: Google Search Tool Remediation
- **Lead:** CU (Code Review - Red Team)
- **Objective:** Fix FailedParseError permanently
- **Timeline:** Week 1 of migration
- **Checklist:** See Phase 1-5 in P0 Initiatives document

## Testing

### Test SOP v22 Conformance

```bash
bash scripts/test-sop-v22-conformance.sh
```

This will validate:
- SOP v22 declaration in PR body
- AGENT_META JSON structure
- Canonical SOP file existence

### Test Workflow Locally

Before pushing changes, ensure your PR will pass conformance checks:

1. Ensure your PR description includes:
   ```yaml
   sop: "v22.0"
   correlation_id: your-unique-id
   ```

2. Include AGENT_META block:
   ```html
   <!--AGENT_META
   {
     "sop": "v22.0",
     "correlation_id": "your-unique-id",
     "agent_id": "CC"
   }
   -->
   ```

## Workflow Integration

### Automatic Checks

When you create a PR, the following checks run automatically:

1. **SOP v22 Conformance** - Validates SOP declaration and AGENT_META
2. **VAP Validation** - Verifies Verifiable Action Records
3. **CodeQL Security** - Scans for security vulnerabilities
4. **Codecov** - Ensures no coverage regression

### Required Status Checks

All checks must pass before merge. If a check fails:

1. Review the error message in the workflow logs
2. Fix the issue based on the error
3. Push the fix (checks will re-run automatically)

### Exemptions

To bypass conformance checks (use sparingly):

Add the label `sop-v22-exempt` to your PR for:
- Emergency hotfixes
- Documentation-only changes
- Non-agent PRs

## Migration Timeline

### Week 1: Core Agents
- [ ] Update directive logic to emit to Orchestrator
- [ ] Link provenance in AGENT_META
- [ ] Adopt Thinking/Non-Thinking routing

### Week 2: Subagents + Orchestrator
- [ ] Deploy Orchestrator with Phase 1-5 lifecycle
- [ ] Migrate Subagents to emit VARs
- [ ] Enable conformance workflow

### Week 3: Integration
- [ ] Add GitHub App secrets
- [ ] Add Trusted Bridge secrets
- [ ] Run smoke tests

### Week 4: Enforcement
- [ ] Enable conformance as required status check
- [ ] Monitor SVC metrics
- [ ] Quarterly governance review

## Troubleshooting

### Conformance Check Failed

**Error:** "Missing correlation_id"
- **Fix:** Add `correlation_id: [unique-id]` to your PR description

**Error:** "Missing sop v22.x"
- **Fix:** Add `sop: "v22.0"` to your PR description

**Error:** "Invalid AGENT_META JSON"
- **Fix:** Validate your JSON using `jq` or an online validator

### Workflow Not Running

**Issue:** Workflow doesn't trigger on PR
- **Check:** Ensure you modified files in the trigger paths:
  - `.github/workflows/**`
  - `DevAge/bus/**`
  - `DevAge/scripts/**`
  - `docs/SOP_V22_*`

## Resources

### Documentation
- [SOP v22 Protocol](./SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- [SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md)
- [P0 Initiatives](./SOP_V22_P0_INITIATIVES.md)
- [SOP v18: Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- [SOP v17.2: MergeProof](./MERGEPROOF_SOP_V17_2.md)

### Scripts
- `scripts/activate-sop-v22.sh` - Verify and activate SOP v22
- `scripts/test-sop-v22-conformance.sh` - Test conformance locally
- `scripts/sopv22_repo_guard.sh` - Workflow whitelist enforcement

### Workflows
- `.github/workflows/sop-v22-conformance.yml` - Conformance checks
- `.github/workflows/sopv22-repo-guard.yml` - Workflow guardrails

## Support

For questions or issues with SOP v22:

1. Check the [SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md) FAQ section
2. Review the [P0 Initiatives document](./SOP_V22_P0_INITIATIVES.md)
3. Create an issue with label `sop-v22` and `question`

---

**Last Updated:** 2025-10-28  
**Maintained by:** AiCan DSM Governance Team
