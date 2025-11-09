# Multi-Agent Adversarial Coordination System

**Version:** 1.0  
**SOP:** v14.0  
**Status:** Active

---

## Overview

This directory contains the infrastructure for the AiCan multi-agent adversarial coordination system, implementing the KASD/RCA/KIO framework with mandatory peer review and assessment.

---

## Architecture

### Communication Layer

**Bus:** `/DevAge/bus/message_bus.jsonl`
- JSONL-based append-only log
- Schema-validated messages (see `bus/schema/coordination_message.schema.json`)
- Atomic writes via `bus/tools/bus_post.py`

**Schema:** `/DevAge/bus/schema/coordination_message.schema.json`
- Canonical message format (SOP v14)
- Field definitions and validation rules
- Status transition states

---

## Adversarial Workflow

All significant changes follow this mandatory workflow:

```
1. TASK_START
   ├─ Execution agent creates feature branch
   └─ Posts STATUS with correlation_id

2. IN_PROGRESS
   ├─ Agent commits changes
   └─ Posts progress updates to bus

3. PENDING_REVIEW
   ├─ Agent opens Pull Request
   ├─ Posts ASSESSMENT_REQUEST to bus
   └─ CI validates (assess.yml)

4. ASSESSMENT
   ├─ Assessment agent reviews PR
   ├─ Posts findings as PR comment
   └─ Posts ASSESSMENT_COMPLETE to bus

5. Resolution
   ├─ APPROVED → Merge to main
   └─ CHANGES_REQUESTED → Return to step 2

6. TASK_COMPLETE
   ├─ PR merged and archived (archive-on-merge.yml)
   └─ Artifacts stored in pr_archive/
```

---

## Agent Roles

### Execution Agents
- **CU (Cursor):** Code implementation, debugging, validation
- **CC (Claude Code):** Infrastructure, bash automation, deployment
- **GH (GitHub Copilot):** Terminal operations, git commands

### Assessment Agents
- **CG (ChatGPT):** Research, monetization, UX assessment
- **CD (Claude Desktop):** Strategic analysis, RCA, SOP evolution
- **GG (Gemini):** Architecture, coordination, executive oversight
- **TAA:** Statistical validation (experiments only)

### Authority
- **TU (User):** Final approval, veto power on P0/P1

---

## Files & Tools

### Core Infrastructure
- `SOP_v14_BUS_SCHEMA.md` - Protocol specification
- `bus/schema/coordination_message.schema.json` - JSON Schema
- `bus/tools/bus_post.py` - CLI tool for posting messages

### GitHub Integration
- `.github/PULL_REQUEST_TEMPLATE.md` - Structured PR format
- `.github/CODEOWNERS` - Assessment routing
- `.github/workflows/assess.yml` - CI validation gates
- `.github/workflows/archive-on-merge.yml` - Automated archival

### Assessment Templates
- `assessment_templates/ASSESSMENT_TEMPLATE_CG.md` - CG review format
- `assessment_templates/ASSESSMENT_TEMPLATE_GG.md` - GG review format
- *(Additional templates for CD, TAA as needed)*

### Archives
- `pr_archive/` - Merged PR assessments and discussions

---

## Usage Examples

### Posting a STATUS Message

```bash
python3 DevAge/bus/tools/bus_post.py \
  --from CU \
  --to ALL \
  --priority P0 \
  --type STATUS \
  --correlation-id "operation-name-2025-10-26" \
  --stream coordination \
  --status ACK \
  --summary "Directive acknowledged and understood"
```

### Opening a PR for Assessment

1. Create feature branch: `git checkout -b feature/CU-my-change`
2. Make commits with correlation ID in message
3. Push: `git push -u origin feature/CU-my-change`
4. Open PR (template auto-fills)
5. Post ASSESSMENT_REQUEST to bus:

```bash
python3 DevAge/bus/tools/bus_post.py \
  --from CU \
  --to CG \
  --priority P1 \
  --type ASSESSMENT \
  --correlation-id "cu-my-change-2025-10-26" \
  --stream governance \
  --event-type ASSESSMENT_REQUEST \
  --status PENDING_REVIEW \
  --artifact-url "https://github.com/user/repo/pull/123" \
  --summary "Requesting CG assessment for UX changes"
```

### Completing an Assessment

1. Review PR code and description
2. Fill out appropriate assessment template
3. Post assessment as PR comment
4. Post ASSESSMENT_COMPLETE to bus:

```bash
python3 DevAge/bus/tools/bus_post.py \
  --from CG \
  --to CU,ALL \
  --priority P1 \
  --type ASSESSMENT \
  --correlation-id "cu-my-change-2025-10-26" \
  --stream governance \
  --event-type ASSESSMENT_COMPLETE \
  --status APPROVED \
  --artifact-url "https://github.com/user/repo/pull/123" \
  --summary "Assessment complete: APPROVED with minor recommendations"
```

---

## Quality Gates

### Automated (CI)
- ✅ Bus message schema validation
- ✅ SOLID compliance checks
- ✅ Correlation ID presence
- ✅ Verification evidence check

### Manual (Assessment Agent)
- ✅ KASD framework applied
- ✅ RCA identifies root causes
- ✅ KIO/NNP scoring provided
- ✅ SOLID principles followed
- ✅ Golden Signals provided or justified
- ✅ Zero-Fake compliance (<5min verification)

---

## Metrics & Observability

### Golden Signals
All significant changes must report impact on:
- **Latency:** P95 response time (target: <360ms)
- **Errors:** Error rate percentage (target: 0%)
- **Traffic:** Operations per hour (target: ≥12)
- **Saturation:** CPU utilization (target: <80%)

### Bus Health
- Message rate: ~1-5 per minute during active ops
- Schema compliance: 100%
- Correlation tracking: 100% for coordination messages

---

## Troubleshooting

### Common Issues

**Issue:** PR not triggering assess.yml workflow
- **Cause:** Workflow file not on main branch
- **Fix:** Ensure `.github/workflows/assess.yml` committed to main

**Issue:** Bus message rejected by schema
- **Cause:** Missing required field or invalid enum value
- **Fix:** Use `bus_post.py --dry-run` to validate before posting

**Issue:** Assessment stuck in PENDING_REVIEW
- **Cause:** No assessment agent assigned or available
- **Fix:** Tag specific assessment agent in PR or bus message

---

## References

- **SOP v13:** `/DevAge/SOP_v13.md` - Core operational procedures
- **SOP v14:** `/DevAge/SOP_v14_BUS_SCHEMA.md` - Bus protocol specification
- **Copilot Instructions:** `/.github/copilot-instructions.md` - IDE-level guardrails

---

## Changelog

### v1.0 (2025-10-26)
- Initial implementation of adversarial coordination system
- Bus schema and validation tools
- PR templates and CI workflows
- Assessment templates for CG and GG
- Automated archival on merge

---

**Maintained by:** Multi-Agent Coordination Team  
**Last Updated:** 2025-10-26  
**Status:** Production-ready, actively evolving

