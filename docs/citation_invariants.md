# Citation Invariants (cite-primary)

**Date:** 2025-11-21  
**Status:** Production  
**Authority:** SOP v25.2 § Anti-Hallucination Protocol  
**Enforcement:** `scripts/enforce_citation.py` + CI Gate

---

## Goal

Every research-style agent that uses external sources must:

- Emit at least one `cite-primary[...]` call in its answer when it claims to use external evidence.
- Never *remove* an existing `cite-primary` invariant from its system prompt without an explicit decision doc.

---

## Invariant Pattern

**System Prompt Requirement:**
- System prompt must contain the token `cite-primary`.
- When generating answers that rely on external sources, the agent must include at least one `cite-primary[...]` markup block.

**Enforcement:**
- Enforced by `scripts/enforce_citation.py`
- Wired into `offline_scientific_gate.py` and CI workflows
- Blocks merges if invariant is missing or removed

---

## Scope

**Agents Requiring Citation Invariants:**
- Research agents (`*research*.yaml`, `*tutor*.yaml`, `*coach*.yaml`)
- Agents that make claims about external sources
- Agents that reference documentation, APIs, or third-party data

**Agents Exempt:**
- Pure execution agents (deployment, infrastructure)
- Agents that only work with internal codebase
- Agents with no external source dependencies

---

## Implementation

**Enforcement Script:** `scripts/enforce_citation.py`

**Integration Points:**
- `scripts/offline_scientific_gate.py` (local CI)
- `.github/workflows/aican-scientific-gate.yml` (CI/CD)
- Pre-push hooks (optional but recommended)

**Failure Mode:**
- Script returns non-zero exit code if invariant missing
- CI Gate fails if citation enforcement fails
- Merge blocked until invariant restored

---

## Examples

**Valid System Prompt:**
```yaml
system_prompt: |
  You are a research agent. When making claims about external sources,
  you must use cite-primary[...] markup. Never remove this invariant.
```

**Invalid (Missing Invariant):**
```yaml
system_prompt: |
  You are a research agent. Provide accurate information.
  # ❌ Missing cite-primary token
```

---

## Maintenance

**Adding New Research Agents:**
- Must include `cite-primary` in system prompt
- Must pass `enforce_citation.py` check
- Must be documented in agent manifest

**Removing Invariant:**
- Requires explicit decision doc
- Must be approved via Team Bus
- Must update this document

---

**Status:** ACTIVE — Enforcement script created, CI integration pending

