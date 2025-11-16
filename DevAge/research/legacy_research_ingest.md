# Legacy Research Artifact Ingestion

**Purpose:** Preserve and formally integrate high-value research from previous Claude Code sessions while maintaining ADSM governance.

## 1. KEEP: Validated Platform Baseline (P0/P1)

- ✅ **GCP Migration Complete:** Cloud Build, Secret Manager, IAM fully configured
- ✅ **CD Pipeline Stable:** Proven production deployment path
- ✅ **DevApp/DevAge Structure:** Canonical governance model  
- ✅ **Bus v3 Protocol:** Standard coordination framework

## 2. INTEGRATE: Valued Research Artifacts

| Artifact | Previous Location | New ADSM Location | Status |
|----------|-------------------|-------------------|--------|
| Deep Research (MCP/A2A/ADK) | Session notes | DevAge/research/ | Formalize as H→E specs |
| Agent Specifications | Draft designs | DevAge/agents/ | Code review & metrics |
| Architectural Analysis | Documentation | DevAge/research/phase3/ | Map to ADSM states |

## 3. OMIT: Failed Processes

- ❌ **Zombie Branches:** Any non-existent reference (enforce with pre-flight checks)
- ❌ **Speculative Scripts:** git push --force, unsupervised resets
- ❌ **Path Hallucinations:** Mismatched working directories
- ❌ **Obsolete Directives:** Pre-ADSM V0 activation messages

## 4. Guardrails Preventing Recurrence

**Pre-Flight Validation:**
```bash
git remote get-url origin  # Verify repo identity
git rev-parse origin/BRANCH  # Verify branch exists
git status --porcelain  # Check for uncommitted changes
```

**ADSM Enforcement:**
- All work must be under DevAge/ or DevApp/
- All PRs must reference experiments in DevAge/experiments/
- All experiments must include H/E/X/V/S/P/R metrics
- No git operations without idempotency keys (bus schema)

## Conclusion

The platform has transitioned from chaos to governance. All future work proceeds under ADSM discipline. Legacy research is secured. The immediate operational priority is H58 Evaluation (V) phase.
