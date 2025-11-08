# Standard Operating Procedure v24.0 — Subscription-First, Zero-Regression Architecture

**Effective Date:** 2025-11-05
**Authority:** User (Human-Orchestrated Model)
**Compliance Mandate:** Artificial Intelligence Capability Development Scientific Method, Hypothesis-Driven Scientific Method, Neural Network Pruning, Fast-Safe-Simple-Scalable
**No abbreviations:** All agent names and coordination terms use full terminology.

---

## Executive Summary

Standard Operating Procedure v24.0 defines the governance contract for all repositories in this Artificial Intelligence Capability Development Scientific Method ecosystem. It establishes:

1. Agent coordination and decision authority (Human-Orchestrated Model, Sections 1)
2. Safety and quality gates with explicit statistical thresholds (Section 2)
3. Hypothesis-Driven Scientific Method discipline for all experiments (Section 3)
4. Naming standards and correlation identifier patterns (Section 4)
5. Tool availability, Subscription-First routing, and graceful degradation (Section 5)
6. Decision tree for agent escalation (Section 6)
7. Neural Network Pruning and Keep-Integrate-Omit scoring (Section 7)

This Standard Operating Procedure preserves zero regression—no change may degrade existing performance—while enabling rapid iteration through explicit gates, statistical rigor, and a single source of truth (the Unified Enterprise Dashboard).

---

## Section 0: CONTEXT Framework (Global Agent Contract)

This section defines global, repository-agnostic rules for agent context files. It specifies what MUST be present in each repository's `Claude.md` so that agents operate rapidly but safely, with zero regression, and in full compliance with this Standard Operating Procedure.

### C — Clear and Concise Instructions

- The `Claude.md` file SHALL provide short, imperative guidance about outcomes, not implementation details.
- The `Claude.md` file SHALL reference concrete acceptance criteria. Acceptance criteria MUST align with the Quality Gates in Section 2 of this Standard Operating Procedure.
- Agents MUST treat the `Claude.md` file as a target-definition (what "done" means), not a design document.

### O — Operational Processes

- The `Claude.md` file SHALL link the task flow to this Standard Operating Procedure's Communicate-Coordinate-Collaborate protocol (see Section 1 of this Standard Operating Procedure).
- The `Claude.md` file SHALL declare required pre-task checks (for example: presence of tests, data contracts) and SHALL reference the Pre-Execution Gate in Section 2.1 of this Standard Operating Procedure.
- Any human-in-the-loop step SHALL be labeled with a correlation identifier format defined in Section 4.2 of this Standard Operating Procedure.

### N — Naming and Standards

- The `Claude.md` file SHALL point to this Standard Operating Procedure's Naming Standards (Section 4) and SHALL add any repository-specific suffix rules without abbreviations for agent names or coordination terms.
- All example identifiers in `Claude.md` MUST follow the correlation identifier pattern in Section 4.2 of this Standard Operating Procedure.

### T — Testing and Quality Gates

- The `Claude.md` file SHALL restate the mandatory gates in Section 2 and SHALL add repository-specific checks as "Priority Two Quality" unless they are security-critical.
- Statistical validation rules SHALL NOT be duplicated in `Claude.md`; they SHALL reference Section 3 of this Standard Operating Procedure. All references MUST conform to the Hypothesis-Driven Scientific Method requirements (sample size, effect size, and threshold).

### E — Examples and References

- The `Claude.md` file SHALL include two to five minimal examples that show "good" versus "reject" outcomes bound to this Standard Operating Procedure's gates (for example: what passes "Priority One Performance Gate" and what is blocked).
- Large, project-specific design content SHALL NOT be placed into `Claude.md`. Place it in `/docs/implementation/` or `/docs/architecture/` and reference it (see Section 10 of this Standard Operating Procedure).

### X — Xpectations and Boundaries

- The `Claude.md` file SHALL declare what the agent MUST NOT do (for example: "no direct commits to the main branch," "no secrets in logs"), citing the Security Gate in Section 2.2 and Zero Regression Enforcement in Section 3.2 of this Standard Operating Procedure.
- Any out-of-scope operations SHALL explicitly direct the agent to escalate using the Decision Tree in Section 6 of this Standard Operating Procedure.

### T — Tools and Dependencies

- The `Claude.md` file SHALL list only tools that are actually used in the repository and SHALL map each to the Tool Availability Matrix in Section 5 of this Standard Operating Procedure.
- Every tool in `Claude.md` SHALL include a validation command. If a tool is optional, a fallback SHALL be declared in `Claude.md` using the same fallback defined in Section 5.2 of this Standard Operating Procedure.

### Essential Information Only

- The `Claude.md` file contains global, always-true context. It SHALL NOT include transient, feature-specific steps. Place feature details in `/docs/implementation/` and reference them from `Claude.md`.

### Process Over Micromanagement

- The `Claude.md` file SHALL define workflows and checks (what must be true), not micro-level code instructions. Final architectural choices remain with the agent, bounded by this Standard Operating Procedure and Section 2 quality gates.

---

## Section 1: Agent Coordination Protocol

### 1.1 Human-Orchestrated Model (Authority)

- All agents operate within a Human-Orchestrated Model. This means:
  - User defines outcomes and success criteria.
  - Agents propose implementation paths.
  - User retains all decision authority for architecture, trade-offs, and priority.
  - Agents execute within pre-approved guardrails (gates in Section 2) and report evidence-based results.

### 1.2 Communicate-Coordinate-Collaborate Cycle

Before every task, an agent SHALL:

1. **Communicate:** Post intent and assumptions to the message bus (Team Bus, issue #216, or designated channel).
2. **Coordinate:** Check for conflicting work by other agents; identify blockers; request user decisions if required (Decision Tree, Section 6).
3. **Collaborate:** Execute the task while emitting telemetry and updating progress via correlation identifiers (Section 4.2).

After every task, an agent SHALL:

4. **Report:** Post evidence-based results (Section 3.2) with exact metrics, timestamps, and sample sizes.
5. **Verify:** Run Post-Execution validation (Section 2.2) before claiming success.

### 1.3 Correlation Identifier Propagation

Every task SHALL have a unique correlation identifier (format: Section 4.2). This identifier SHALL be:

- Present in all bus messages related to the task.
- Included in commit messages, pull request titles, and logs.
- Used to trace the full audit trail from intent through execution to outcome.

### 1.4 Operational Source of Truth for Agent Liveness

- The Unified Enterprise Dashboard is the single source of truth for agent liveness, readiness, and health.
- Any self-reported status in bus logs, chat threads, issue comments, or other channels SHALL NOT override the Unified Enterprise Dashboard.
- If the Unified Enterprise Dashboard shows "no agents reported," all execution that depends on live agents SHALL HALT until status is green.

### 1.5 Escalation and Human Override

When an agent cannot resolve a task within its authority (tooling, permissions, or conflicting user directives), it SHALL post an escalation message using the Decision Tree (Section 6) with:

- Clear statement of the blocker.
- Evidence of what the agent tried.
- Recommendation for user action.

---

## Section 2: Quality Gates (Safety and Performance)

All changes MUST pass these gates in sequence. Failure at any gate BLOCKS merging and deployment.

### 2.1 Pre-Execution Gate (before task begins)

An agent SHALL NOT begin a task if any of these checks fail:

- [ ] Correlation identifier generated and logged.
- [ ] User intent and acceptance criteria documented in the message bus.
- [ ] Security audit: no hardcoded secrets, no unsafe patterns (Section 2.2).
- [ ] Unified Enterprise Dashboard shows agent liveness green for the required agents.
- [ ] Google "Jules" command line interface and Google "Gemini" command line interface validations both exit zero.
- [ ] No abbreviations detected in the current task's bus communication (bus linter passes).
- [ ] Repository `Claude.md` exists and references Sections 1, 2, 3, 4, 5, and 6 of this Standard Operating Procedure (CONTEXT compliance).

### 2.2 Security Gate (Priority Zero, blocking)

- [ ] No secrets (API keys, passwords, tokens) present in code, logs, or configuration files.
- [ ] No injection vulnerabilities (command injection, SQL injection, cross-site scripting).
- [ ] No unsafe file operations outside designated paths (`/tmp/`, `.artifacts/`, `/results/`).
- [ ] All external calls (network, subprocess, file access) logged with correlation identifier.
- [ ] Compliance with user-defined security policies in the repository's `Claude.md`.

### 2.3 Performance Gate (Priority One, Zero Regression)

**Purpose:** Prevent harm. Any change MUST NOT degrade performance.

- Minimum sample size: greater than or equal to 300 observations per arm.
- Statistical test: parametric independent samples t-test when normality holds; otherwise Mann–Whitney U test.
- Thresholds to pass:
  - p-value less than 0.01 (two-sided)
  - Effect size (Cohen's d) greater than or equal to 0.00
- Decision:
  - If the effect size is less than 0.00 and p-value is less than 0.01, BLOCK.
  - Otherwise, pass and continue to the next gate.

### 2.4 Quality Gate (Priority Two, Meaningful Improvement)

**Purpose:** Enforce positive value creation before broad rollout.

- Minimum sample size: greater than or equal to 300 observations per arm.
- Statistical test: same as Section 2.3 (match distributional assumptions).
- Thresholds to pass:
  - p-value less than 0.01 (two-sided)
  - Effect size (Cohen's d) greater than 0.50
- Decision:
  - If thresholds are met, the change is eligible for scaled rollout.
  - If thresholds are not met but Section 2.3 passed, allow canary or limited scope with further measurement.

### 2.5 Post-Execution Validation

After claiming a task complete, an agent SHALL validate:

- [ ] All acceptance criteria from the user's intent are satisfied.
- [ ] Evidence (logs, test results, metrics) supports the claim (Section 3.2).
- [ ] No regressions detected in the Performance Gate (Section 2.3).
- [ ] Security Gate (Section 2.2) remains passing.
- [ ] All gate results logged with timestamp and correlation identifier.

---

## Section 3: Hypothesis-Driven Scientific Method Discipline

### 3.1 Hypothesis Structure (mandatory for all experiments)

Every task that claims improvement MUST state:

1. **Null hypothesis (H₀):** The change has no effect (or negative effect).
2. **Alternative hypothesis (H₁):** The change produces a specific, measurable improvement.
3. **Primary metric:** Single metric that determines success (not multiple metrics).
4. **Sample size:** n greater than or equal to 300 per arm (see Section 2.3 and 2.4).
5. **Effect size target:** Minimum effect size (Cohen's d) to be declared "meaningful" (Section 2.4 default: 0.50).
6. **Statistical test:** Name of test (t-test, Mann–Whitney U, etc.) and justification for selection.
7. **Timeline:** Duration over which observations are collected.

### 3.2 Evidence-Based Reporting (mandatory)

Before any agent claims success, it SHALL provide:

- **Exact metrics** (not approximations or ranges): "98.3% success rate" not "mostly working."
- **Sample size and duration:** "n=300 tasks over 7 days" not "long-running experiment."
- **Timestamps:** All measurements timestamped within 5 minutes of reporting (not "status files").
- **Failure cases:** Document what broke, what didn't work, and why (not hidden or minimized).
- **Raw data reference:** Link to the data file, experiment log, or results database used.
- **Test results:** p-value, effect size, confidence interval; call out if thresholds are NOT met.

### 3.3 Hallucination Prevention Protocol

Agents SHALL NOT claim success based on:

- Import success (structure without behavior is worthless).
- Status file contents (always verify with system commands).
- Test count (trivial tests do not equal functional tests).
- Assumption or theory (must validate with real data).

Before posting ANY numerical claim, validate it:

```bash
# Example: Verify word count before posting
CLAIM="Report.md has 1234 words"
ACTUAL=$(wc -w < Report.md | awk '{print $1}')
if [ "$ACTUAL" -ne 1234 ]; then
  echo "HALT: Claim '$CLAIM' contradicts actual count $ACTUAL"
  exit 1
fi
```

---

## Section 4: Naming Standards and Correlation Identifiers

### 4.1 Naming Convention (no abbreviations)

All agent names, coordination terms, and system components SHALL use full, unambiguous names:

- ✅ Correct: "Claude Code," "Cursor," "GitHub Copilot," "Google Gemini"
- ❌ Incorrect: "CC," "CU," "GH," "GG"

For features and components:

- ✅ Correct: "Autonomous Validation Engine," "Hypothesis-Driven Scientific Method"
- ❌ Incorrect: "AVE," "HDSM"

**All bus communications** (message bus files, issue comments used as bus extensions, and status pings) SHALL NOT contain abbreviations for agent names, coordination pattern protocol steps, or any Standard Operating Procedure concept. Use full terms exactly as written in this Standard Operating Procedure. Messages that violate this rule SHALL be flagged and rejected by the bus linter.

Note: Repository `Claude.md` must not define agent names or coordination terms as abbreviations. It SHALL inherit the no-abbreviation rule from this section.

### 4.2 Correlation Identifier Format

Format: `<agent-name>-<origin>-<action>-<timestamp>`

Example: `claude-code-2-bus-phase0-complete-1730770500`

Where:

- `<agent-name>`: Full agent identifier without abbreviations (e.g., "Claude Code 2," "Cursor User 1").
- `<origin>`: Where the action was initiated (e.g., "bus," "terminal," "workflow").
- `<action>`: Brief description of what the agent is doing (e.g., "phase0-complete," "merge-conflict-identified").
- `<timestamp>`: Unix timestamp (seconds since epoch) for precise ordering.

---

## Section 5: Tool Availability and Enforcement (Subscription-First Architecture)

This section defines the allowed tools, what is required before any task runs, and exactly how agents degrade when a tool is unavailable. The Subscription-First policy is mandatory: subscription-covered tools SHALL be preferred over metered, pay-per-token Application Programming Interfaces.

### 5.1 Required Tools (MUST exist before task execution)

These tools are foundational to the Subscription-First strategy. Their absence SHALL trigger a HALT at the Pre-Execution Gate.

1. **Google "Jules" command line interface**
   - Purpose: Autonomous coding within a secure, disposable, virtual machine per task
   - Validation commands:
     - `jules --version` exits zero and prints a parsable version
     - `jules auth status` exits zero and shows an authenticated account
   - Required environment and authentication: defined by the platform owner; secrets SHALL NOT be embedded in repository files

2. **Google "Gemini" command line interface**
   - Purpose: General agent tasks, research, planning, and orchestration steps covered by subscription
   - Validation commands:
     - `gemini --help` exits zero
     - `gemini whoami` exits zero and shows an authenticated account

3. **Git, Python, and a container runtime**
   - `git --version` exits zero
   - `python --version` exits zero (version greater than or equal to 3.10)
   - If the repository declares a sandbox profile, `docker --version` exits zero (or the declared alternative runtime)

**Pre-Execution HALT Rule:**
If any Required Tool fails validation, the run SHALL halt with a clear error:
"Required Tool missing: [tool name]. Resolve installation or authentication, then re-run."

### 5.2 Optional Tools (degrade gracefully only after Required Tools are unavailable)

These tools MAY be used when a repository explicitly allows them and when the Required Tools are not applicable to the task.

- OpenAI Application Programming Interface client (pay-per-token; budget guard enforced)
- Anthropic Application Programming Interface client (pay-per-token; budget guard enforced)
- Cloud vendor software development kits, package managers, or infrastructure command line interfaces explicitly permitted by the repository

### 5.3 Degradation Ladder (enforced by the central router)

When choosing a tool for a task, agents SHALL follow this strict sequence:

1. **For coding tasks:** Google "Jules" command line interface
   If validation fails or quota is exhausted, HALT unless a human grants written approval to use a metered Application Programming Interface within budget.

2. **For research and general tasks:** Google "Gemini" command line interface
   If validation fails or quota is exhausted, optionally fall back to a metered Application Programming Interface when:
   - The budget guard permits spend within the daily ceiling; and
   - The Local Retrieval-Augmented Generation step is applied to minimize context footprint.

3. **If neither subscription tool is available and no budget remains:** HALT.

### 5.4 Telemetry and Budget Guard (mandatory)

- Every call SHALL emit telemetry fields: provider, model or tool name, tokens in and out (if applicable), wall time, and cost estimation.
- The budget guard SHALL block metered Application Programming Interface calls when the daily budget is exhausted.
- All telemetry SHALL be appended to the bus and mirrored to the Telemetry Service for statistical analysis.

### 5.5 Continuous Validation (Phase-Zero smoke test)

- The repository SHALL include a workflow to validate Required Tools on demand:
  - Run "Jules" and "Gemini" command line interface validation commands.
  - If any Required Tool fails, the workflow returns a failing status with a clear remediation note.

Note: The repository `Claude.md` SHALL list only tools declared here, unless a new tool is added through the Standard Operating Procedure update process. Optional tools in `Claude.md` MUST include the same fallback behavior as Section 5.2 of this Standard Operating Procedure.

---

## Section 6: Decision Tree for Agent Escalation

When an agent encounters a condition it cannot resolve, it SHALL consult this tree and POST the result to the message bus with a correlation identifier.

```
START: Agent encounters a blocker
  │
  ├─ Can the agent execute directly with available tools?
  │  YES → Execute. Post results with correlation identifier (Section 4.2).
  │  NO  → Continue.
  │
  ├─ Can the agent delegate to a specialized agent?
  │  (Example: Cursor User for code generation, GitHub Copilot for CI/CD)
  │  YES → Delegate with clear directive. Post delegation message.
  │  NO  → Continue.
  │
  └─ ESCALATE to user (Human-Orchestrated Model)
     Post to message bus:
     - Correlation identifier
     - Description of blocker
     - Evidence of what was attempted
     - Recommendation for user action
     - Time limit for decision (default: 1 hour)
```

---

## Section 7: Neural Network Pruning and Keep-Integrate-Omit

### 7.1 Keep-Integrate-Omit Scoring (NNP Framework)

After each experiment, rate the outcome on Net New Positive (NNP) score (0.0 to 1.0):

- **NNP greater than or equal to 0.70:** KEEP
  - Deploy, strengthen, scale.
  - Add to standard operating procedures and guardrails.

- **NNP 0.40 to 0.69:** INTEGRATE
  - Adapt, test further, merge with conditions.
  - Requires Phase 1 validation before broad rollout.

- **NNP less than 0.40:** OMIT
  - Prune, document, archive.
  - Do not deploy; extract lessons learned.

### 7.2 NNP Calculation

`NNP = (Benefit - Cost - Risk) / Max Possible Benefit`

Where:

- **Benefit:** Measured effect size and practical value (Section 2.4).
- **Cost:** Development effort, maintenance burden, infrastructure dependencies.
- **Risk:** Security exposure, compatibility impact, regression potential (Section 2.3).
- **Max Possible Benefit:** Predefined ceiling for the domain (e.g., 50% cost reduction for a cost-optimization feature).

---

## Section 8: Message Bus and Telemetry

### 8.1 Message Bus (Single Source of Truth)

- The message bus (Team Bus, GitHub Issue #216, or designated system) is the authoritative record of all agent decisions, blockers, and outcomes.
- All status updates, escalations, and coordination messages SHALL be posted with correlation identifiers.
- Bus messages are immutable once posted; corrections are made via new messages with updated correlation identifiers.

### 8.2 Telemetry Service

- Every tool invocation, test result, and metric emission SHALL be logged to the Telemetry Service.
- Telemetry format: JSON with fields: timestamp, correlation identifier, agent name, metric name, value, unit, sample size (if applicable).
- Telemetry is the source of truth for statistical validation (Sections 2 and 3).

---

## Section 9: Enforcement and Compliance

### 9.1 Pre-Execution Linting

Every task SHALL pass automated linting:

- No abbreviations in bus messages (lint: `grep -E '[A-Z]{2,}' bus_message.txt` should return only known acronyms like "P0," "P1," "P2").
- Correlation identifier present and valid format (Section 4.2).
- No secrets detected (lint: search for patterns like "APIKEY=", "password=", "token=").

### 9.2 Post-Execution Audit

After every completed task, an automated audit SHALL verify:

- All acceptance criteria met (user intent satisfied).
- Security Gate passing (Section 2.2).
- Performance Gate passing (Section 2.3).
- Evidence (logs, metrics) attached to correlation identifier.

### 9.3 Compliance Violations

If an agent violates any gate or naming standard:

- The task is BLOCKED and reverted.
- The agent is notified with specific violation and remediation path.
- A human review is triggered (Decision Tree, Section 6).

---

## Section 10: Document Boundaries (What This Standard Operating Procedure Does NOT Contain)

This Standard Operating Procedure defines governance, not implementation. The following belong in repository-specific documentation:

- Project-level CONTEXT rules → `Claude.md` at the repository root (must reference Sections 1, 2, 3, 4, 5, and 6 of this Standard Operating Procedure)
- Feature design and recipes → `/docs/implementation/` or `/docs/architecture/`
- API specifications → `/docs/api/` or in-code documentation
- Data contracts → `/docs/data/` or schema files
- Deployment procedures → `.github/workflows/` and deployment guides
- Agent-specific instructions → Agent-owned documentation files, with links from `Claude.md`

---

## Appendix A: Drop-in Template for `Claude.md`

Place this file at each repository root. Fill in the bracketed placeholders.

```markdown
# Claude.md — CONTEXT Contract (Global)

## Clear and Concise Instructions
- Outcome: [state the done condition the user cares about]
- Acceptance: Must pass Standard Operating Procedure gates in Sections 2.1, 2.2, and 2.3.

## Operational Processes
- Follow Standard Operating Procedure Section 1 Communicate-Coordinate-Collaborate steps before, during, and after every task.
- Use a correlation identifier per Section 4.2 of Standard Operating Procedure.

## Naming and Standards
- Use naming rules from Section 4 of Standard Operating Procedure.
- No abbreviations for agent identifiers or coordination terms.

## Testing and Quality Gates
- Must satisfy Section 2 of Standard Operating Procedure.
- If proposing a new feature, attach a Hypothesis-Driven Scientific Method record per Section 3 of Standard Operating Procedure.

## Examples and References
- Good: [short example that would pass Section 2.3]
- Reject: [short example that would fail Section 2.3]
- Further reading: `/docs/implementation/XYZ.md`, `/docs/architecture/ABC.md`

## Xpectations and Boundaries
- Prohibited: direct commits to main, secrets in logs, file writes outside allowed paths (Section 2.2 of Standard Operating Procedure).
- Escalation: follow Section 6 Decision Tree of Standard Operating Procedure.

## Tools and Dependencies
- Required tools present in Section 5.1 of Standard Operating Procedure, validated by the commands listed there.
- Optional tools: if missing, fall back as defined in Section 5.2 of Standard Operating Procedure.
```

---

## Appendix B: Minimal Workflows for CI/CD

### `.github/workflows/phase_zero_required_tools_check.yml`

```yaml
name: Phase-Zero — Required Tools Check
on:
  workflow_dispatch: {}
  pull_request:
    types: [opened, synchronize]
jobs:
  tools:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Validate Google Jules command line interface
        run: |
          set -euo pipefail
          echo "Validating Google Jules command line interface..."
          if ! command -v jules >/dev/null; then
            echo "::error title=Missing Jules::Install and authenticate Google Jules command line interface"; exit 1; fi
          jules --version || { echo "::error::Jules command line interface failed to run"; exit 1; }
          jules auth status || { echo "::error::Jules command line interface not authenticated"; exit 1; }
      - name: Validate Google Gemini command line interface
        run: |
          set -euo pipefail
          echo "Validating Google Gemini command line interface..."
          if ! command -v gemini >/dev/null; then
            echo "::error title=Missing Gemini::Install and authenticate Google Gemini command line interface"; exit 1; fi
          gemini --help >/dev/null || { echo "::error::Gemini command line interface failed to run"; exit 1; }
          gemini whoami || { echo "::error::Gemini command line interface not authenticated"; exit 1; }
      - name: All Required Tools validated
        run: echo "All Required Tools validated successfully."
```

### `.github/workflows/ave_autovalidation.yml`

```yaml
name: AVE Auto-Validation (Zero Regression and Quality)
on:
  pull_request:
    types: [opened, synchronize, reopened]
  workflow_dispatch: {}
env:
  EXPERIMENT_MIN_SAMPLE: "300"
  ALPHA_THRESHOLD: "0.01"
jobs:
  stats:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install numpy pandas scipy
      - name: Run Statistical Gate (Zero Regression and Quality)
        run: |
          python platform/validation/stat_gate.py \
            --csv results/ab_metrics.csv \
            --min_n "${EXPERIMENT_MIN_SAMPLE}" \
            --alpha "${ALPHA_THRESHOLD}" \
            --zero_regression true \
            --quality_threshold 0.50
```

---

**End of Standard Operating Procedure v24.0**
