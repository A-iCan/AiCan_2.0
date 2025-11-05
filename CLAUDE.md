# Claude.md — CONTEXT Contract (Global)

**Repository:** AiCan 2.0
**Effective Date:** 2025-11-05
**Standard Operating Procedure Authority:** v24.0
**No Abbreviations:** All agent names and coordination terms use full terminology.

---

## Clear and Concise Instructions

- **Primary Outcome:** Deploy Autonomous Validation Engine infrastructure with Phase 0 baseline collection and 100% integration test pass rate.
- **Success Criteria:**
  - All integration tests passing (12/12 minimum).
  - Phase 0 baseline established with n ≥ 300 tasks.
  - Statistical validation demonstrating zero regression (Section 2.3 of Standard Operating Procedure v24.0).
  - Code deployed to GitHub with clean merge status.

- **Acceptance:** Must pass Standard Operating Procedure v24.0 gates in Sections 2.1 (Pre-Execution), 2.2 (Security), and 2.3 (Performance).

---

## Operational Processes

1. **Before Task:** Read and acknowledge this Claude.md file. Generate correlation identifier (Section 4.2, Standard Operating Procedure v24.0).
2. **During Task:** Follow Standard Operating Procedure v24.0 Section 1 Communicate-Coordinate-Collaborate steps.
3. **After Task:** Post evidence-based results with exact metrics, timestamps, and sample sizes.

---

## Naming and Standards

- Use naming rules from Section 4 of Standard Operating Procedure v24.0.
- **No abbreviations** for agent identifiers or coordination terms.
- **Correlation Identifier Pattern:** `<agent-name>-<origin>-<action>-<timestamp>`

---

## Testing and Quality Gates

**Mandatory Gates (Standard Operating Procedure v24.0):**

- Pre-Execution Gate (Section 2.1): Correlation ID, intent documented, security audit passed
- Security Gate (Section 2.2): No secrets, no unsafe patterns
- Performance Gate (Section 2.3): n≥300, p<0.01, effect size≥0.00
- Quality Gate (Section 2.4): For improvements, effect size>0.50 at p<0.01

---

## Examples and References

### Good Example (Passes Section 2.3)

Phase 0: 300 tasks, 98.3% success, p<0.01, effect size=0.02 → PASS (zero regression)

### Reject Example (Fails Section 2.3)

No baseline (n=0), no statistical test → REJECT

**Further Reading:** `/SOP_V24.md`, `/docs/architecture/AUTONOMOUS_VALIDATION_ENGINE.md`

---

## Xpectations and Boundaries

### Must Do
- Follow Communicate-Coordinate-Collaborate cycle
- Emit telemetry with correlation identifier
- Report exact metrics (not approximations)
- Document failures explicitly

### Must NOT Do
- Direct commits to main without pull request
- Hardcoded secrets or API keys
- File writes outside designated paths
- Claim success without evidence
- Use abbreviations in bus communications

### Escalation Path
Follow Section 6 (Decision Tree) of Standard Operating Procedure v24.0.

---

## Tools and Dependencies

### Required Tools (Section 5.1, Standard Operating Procedure v24.0)

1. **Google "Jules" command line interface**
   - Validation: `jules --version` and `jules auth status` exit zero

2. **Google "Gemini" command line interface**
   - Validation: `gemini --help` and `gemini whoami` exit zero

3. **Git, Python ≥3.10, container runtime**
   - Validation: Standard commands exit zero

### Fallback Behavior
If Required Tool unavailable: HALT with clear error message and remediation path.

---

**Authority:** Standard Operating Procedure v24.0
**Last Updated:** 2025-11-05
