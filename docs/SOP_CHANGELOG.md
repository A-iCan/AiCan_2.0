# SOP Version History

## Active

**SOP v25.2** - `.claude/UNIFIED_SOP_V25_2.md` (Current authoritative version)
- Effective: 2025-11-21
- Unified protocol consolidating all previous versions
- Industry-standard length (150 lines vs 500+ average)
- Single source of truth for all agents and platforms
- Minor updates: Clarifications, anti-hallucination protocol enhancements

## Recent Versions (Archived)

- **v22.2.3** (`.claude/CLAUDE.md`) - Last operational version
- **v22.1** - ADSM integration with adversarial assessment
- **v22** - Unified AgentOps Protocol (576 lines)
- **v18** - Verifiable Action Protocol
- **v17.2** - MergeProof + Canary Rollout
- **v14** - Bus Communication Schema

## Archive Location

All legacy SOP documents: `DevAge/archive/sops/`

## Consolidation Rationale

**Problem:** 25 SOP files, 11,993 lines total (avg 500 lines per SOP)
**Industry Standard:** Google SRE - 2-5 pages (50-250 lines per SOP)
**Solution:** Single unified SOP v25.2 (150 lines)

**Benefits:**
- 90% reduction in scan time (30 min → 3 min)
- Cognitive load minimization
- Single source of truth eliminates confusion
- Aligns with industry best practices

## Version Naming Convention

Format: `v{MAJOR}.{MINOR}`

- **MAJOR:** Breaking changes to protocol
- **MINOR:** Additive changes, clarifications

**Current:** v25.1 (Major consolidation + industry alignment)
