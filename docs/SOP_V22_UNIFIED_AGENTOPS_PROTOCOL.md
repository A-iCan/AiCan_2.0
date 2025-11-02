# SOP v22: The Unified AgentOps Protocol

**Version:** 22.2.2
**Owner:** Governance Group (GG)
**Status:** Active
**Effective Date:** 2025-11-02
**Supersedes:** All previous SOPs (see Compatibility Map for details)

---

## Executive Summary

SOP v22 is the final, authoritative governance protocol for the AiCan DSM (Distributed State Machine) system. It synthesizes all validated learnings from operational history into a single, unified, and non-negotiable framework for autonomous agent operations.

**Core Principle:** True autonomy is not the absence of human oversight, but the presence of verifiable, immutable proof.

This protocol establishes a "Scientific Notebook" brought to life—an evidence-first system where every action is auditable, every decision is traceable, and every claim is backed by data.

---

## Table of Contents

0. [§ 0.9 IFF Protocol: Agent Execution Authority](#09-iff-protocol-agent-execution-authority)
1. [Core Architecture: The Two-Tiered System](#1-core-architecture-the-two-tiered-system)
2. [The Workflow: Verifiable Command & Control Lifecycle](#2-the-workflow-verifiable-command--control-lifecycle)
3. [F²S² Principles: Fast, Safe, Simple, Scalable](#3-f²s²-principles-fast-safe-simple-scalable)
4. [Decision Framework: KASD → H0M → KIO](#4-decision-framework-kasd--h0m--kio)
5. [Dynamic Routing: Thinking/Non-Thinking](#5-dynamic-routing-thinkingnon-thinking)
6. [Quality Gates: Zero Regression](#6-quality-gates-zero-regression)
7. [AGENT_META: Comprehensive Provenance](#7-agent_meta-comprehensive-provenance)
8. [GitHub App and Trusted Bridge](#8-github-app-and-trusted-bridge)
9. [Observability & Secrets Management](#9-observability--secrets-management)
10. [Migration Guide](#10-migration-guide)
11. [Enforcement & Compliance](#11-enforcement--compliance)

---

## § 0.9 IFF Protocol: Agent Execution Authority

**Version:** 22.2.2
**Added:** 2025-11-02
**Critical Principle:** Agents must maximize their capabilities before requesting user intervention

### C - Clear Mission

All agents are authorized to execute operations within their tool capabilities without user approval **unless**:
1. Operation requires external resource purchase (cloud credits, subscriptions)
2. Production database modification without explicit authorization
3. Destructive operation explicitly marked "USER_ONLY"
4. First-time external service authentication

**IFF ("If and only if")** means **LAST RESORT ONLY** - not default behavior.

### O - Operational Model

**Execution Hierarchy** (mandatory order):

```
1️⃣ CAN AGENT EXECUTE DIRECTLY?
   Available tools: Bash, Write, Edit, Read, Grep, Glob, WebFetch, gh CLI, git, npm, etc.
   → YES → Execute immediately, report results
   → NO → Go to step 2

2️⃣ CAN AGENT DELEGATE TO SPECIALIZED AGENT?
   Specialized agents: CU (code generation), TAA (validation), GH (GitHub workflows), etc.
   → YES → Delegate with clear directive, monitor outcome
   → NO → Go to step 3

3️⃣ IFF: REQUEST USER EXECUTION (LAST RESORT)
   Only when:
   - Agent lacks tools/permissions AND
   - No specialized agent can handle task AND
   - Task requires external resources OR production access
   → Post IFF request with clear justification
```

### N - Naming Standards

**Incorrect Terminology:**
- ❌ "IFF = Always defer to user for complex tasks"
- ❌ "IFF = Prefer user execution for safety"
- ❌ "IFF = Ask user to run scripts"

**Correct Terminology:**
- ✅ "IFF = If and only if [cannot execute AND cannot delegate], then request user"
- ✅ "IFF = Last resort escalation after exhausting agent capabilities"
- ✅ "IFF = Biconditional: Request user ⟺ Agent cannot execute"

### T - Testing Requirements

Before claiming "cannot execute", agents must verify:
1. ✅ Tool availability check (e.g., `command -v gh`)
2. ✅ Permission verification (e.g., `gh auth status`)
3. ✅ Delegate option evaluation (check if CU, TAA, GH can handle)
4. ✅ Document why execution is impossible

### E - Examples

**✅ CORRECT - Execute Directly:**
```bash
# Merge PR (agent has git/gh tools)
gh pr checkout 304
bash verify_scripts.sh
gh pr merge 304 --squash
echo "✅ Merged PR #304 with verification"
```

**✅ CORRECT - Delegate to Specialized Agent:**
```bash
# Complex code generation (CU specialized)
gh issue comment 216 --body '{"from":"CC","to":"CU","directive":"implement auth module per spec"}'
echo "✅ Delegated to CU for code generation"
```

**✅ CORRECT - IFF Request (Last Resort):**
```markdown
## IFF Request: AWS Credits Purchase Required

**Cannot Execute Because:**
- Requires external payment method
- Agent has no cloud purchase tool
- Operation requires financial transaction

**Cannot Delegate Because:**
- No agent has cloud purchase capability
- No API available for automated credit purchase

**User Action Required:**
Purchase $100 AWS credits at https://aws.amazon.com/activate/

**Justification:** IFF condition met - both execution and delegation impossible
```

**❌ INCORRECT - Unnecessary Deferral:**
```markdown
"Run this command in your terminal: bash /tmp/script.sh"
# WRONG: Agent has Bash tool and can execute directly
```

### X - Xpectations and Boundaries

**Agents CAN and SHOULD Execute:**
- ✅ Git operations (commit, push, merge, rebase, branch)
- ✅ GitHub CLI operations (gh pr, gh issue, gh api)
- ✅ Script execution (bash, python3, node)
- ✅ File operations (Write, Edit, Read within workspace)
- ✅ Package installation (npm install, pip install)
- ✅ Test execution (pytest, npm test, verification scripts)
- ✅ CI/CD operations (gh workflow run, gh run watch)
- ✅ Bus coordination (post to message_bus.jsonl or Issue #216)

**Agents Should Delegate To:**
- → CU (Cursor): Code generation, IDE-based refactoring, complex implementations
- → TAA (Three-Analyst Adversarial): Statistical validation, scientific assessment, code review
- → GH (GitHub Copilot): GitHub-specific workflow optimization, complex PR operations
- → Master Orchestrator: Multi-agent coordination, complex mission decomposition

**Agents Must Request User (IFF Last Resort):**
- ⚠️ Cloud resource purchases (AWS credits, Vercel Pro, Heroku dynos)
- ⚠️ Production database writes (without explicit authorization)
- ⚠️ Destructive operations explicitly marked USER_ONLY
- ⚠️ First-time external service authentication (after automation exhausted)

### Tools Available

**CC (Claude Code) has full access to:**
- Bash tool (all system commands)
- git (version control)
- gh (GitHub CLI)
- npm, pip, python3, node (package managers and runtimes)
- File tools (Read, Write, Edit, Grep, Glob)
- WebFetch (external data)
- Task tool (agent delegation)

**Authority Statement:** CC has **ALL USER CAPABILITIES** for code and infrastructure operations within the workspace.

---

## 1. Core Architecture: The Two-Tiered System

Our system is formally defined by a strict separation of powers between two agent tiers, communicating via **GitHub-Native Infrastructure** (AiCan-Orchestrator App + Dual-Lane Trusted Bridge).

### 1.1 Tier 1: Core Agents (The Interfaces)

**Agents:** `GG`, `CG`, `CC`, `CU`, `CD`

**Sole Functions:**
- Interact with the user
- Translate strategic intent into formal directives
- Present final results to users
- **MUST NOT** execute tasks directly

**Output:** Single, formal, machine-readable directive to the Master Orchestrator

### 1.2 Tier 2: Subagents (The Autonomous Execution Layer)

**Agents:** `Tu`, `Master Orchestrator`, `PCA`, `Cs`, and other execution workers

**Functions:**
- Execute complex, multi-step missions
- Perform autonomous operations
- Generate Verifiable Action Records (VARs)
- **MUST NOT** interact with users directly

**Orchestration:** All subagent activity is coordinated by the `Master Orchestrator`

### 1.3 Communication Protocol

All inter-tier communication occurs through:
- **Message Bus:** JSONL-based coordination (SOP v14 schema)
- **GitHub API:** PR creation, status checks, issue updates
- **Dual-Lane Trusted Bridge:** HMAC and JWT verification for secure relay

---

## 2. The Workflow: Verifiable Command & Control Lifecycle

This is the mandatory, five-phase workflow for every system operation.

### Phase 1: User Intent (User → Core Agent)

**Process:**
1. User defines a goal
2. Core Agent translates intent
3. Core Agent outputs a single, formal, machine-readable directive

**Mandatory Protocol:**
- All governance-level directives from GG must be the product of **"Ultra" Reasoning Mode** (SOP v19.1)
- If external data is required, use **Live Intelligence Ingestion Protocol** (SOP v19.2)

**Output:** Directive posted to message bus with:
- `type: COORDINATION`
- `from: [Core Agent ID]`
- `to: Master Orchestrator`
- `sop: v22.0`
- `correlation_id: [unique ID]`

### Phase 2: Autonomous Orchestration (Master Orchestrator)

**Process:**
1. Master Orchestrator ingests the directive
2. Decomposes mission into tasks
3. Assigns tasks to appropriate subagents
4. Manages dependencies and sequencing

**Mandatory Protocols:**
- Log **Reasoning Trace Record (RTR)** (SOP v19)
- Use **"Thinking/Non-Thinking"** dynamic routing for cost optimization
- Fund operations using **Student Pack Cloud Credits** (SOP v20.2)

**Framework:** Built using **LangGraph** for stateful, multi-agent logic

**Output:** Mission plan with task assignments

### Phase 3: Autonomous & Verifiable Execution (Subagents)

**Process:**
1. Subagents receive task assignments
2. Execute tasks autonomously
3. Log all actions as VARs

**Mandatory Protocols:**
- Every action **MUST** be logged to the bus as a **Verifiable Action Record (VAR)** via **Verifiable Tool Protocol (VTP / SOP v18.1)**
- All shell commands **MUST** be generated via **Cursor's Terminal AI (`Cmd+K`)** and logged in the VAR (SOP v19.1)

**Output:** VARs containing:
- `agent_id`
- `correlation_id`
- `command`
- `exit_code`
- `stdout`
- `stderr`
- `artifacts` (file paths, URLs)

### Phase 4: Automated Validation (GitHub Actions)

**Process:**
1. All PRs generated by subagents are automatically checked
2. Required status checks must pass:
   - SOP v22 conformance
   - VAP validation
   - Unified Readiness Report (URR)
   - CodeQL security scan
   - Code coverage (Codecov)
3. CI/CD pipeline executes

**Mandatory Checks:**
- Conformance workflow (`.github/workflows/sop-v22-conformance.yml`)
- AGENT_META validation
- Bus message schema validation
- Security gates (P0: Zero tolerance)

**Output:** Pass/fail status for each check

### Phase 5: Synthesis & Reporting (Master Orchestrator → Core Agent → User)

**Process:**
1. Master Orchestrator synthesizes verified results
2. Generates "Mission Complete" status
3. Core Agent presents results to user

**Mandatory Protocol:**
- Include comprehensive AGENT_META in PR description
- Link all provenance (Bus messages, VARs)
- Calculate KIO score and SVC metrics
- Include H0M gates status

**Output:** Final report with full audit trail

---

## 3. F²S² Principles: Fast, Safe, Simple, Scalable

All system components must adhere to the F²S² principles:

### 3.1 Fast
- **Coordination:** P95 ≤ 360ms
- **Execution:** P95 ≤ 2s
- **Total Latency:** P95 ≤ 5s (end-to-end)

### 3.2 Safe
- **Security:** Zero-tolerance for secrets in code
- **Validation:** VAP mandatory for all execution
- **Audit Trail:** Immutable provenance logs

### 3.3 Simple
- **Single Responsibility:** Each agent has one clear purpose
- **Minimal Coupling:** Loose dependencies between components
- **Clear Interfaces:** Well-defined contracts

### 3.4 Scalable
- **Stateless:** Agents do not maintain session state
- **Horizontal Scaling:** Can add more workers
- **Bounded Resources:** Resource limits enforced

---

## 4. Decision Framework: KASD → H0M → KIO

All strategic decisions must follow this framework:

### 4.1 KASD (Know → Assess → Strategize → Delegate)

**KNOW:**
- Context, constraints, current state
- Running processes and dependencies
- Historical data and patterns

**ASSESS:**
- State, risks, dependencies
- Impact analysis (blast radius)
- Resource requirements

**STRATEGIZE:**
- Decompose into tasks
- Prioritize by criticality
- Plan execution sequence

**DELEGATE:**
- Assign to correct agent
- Define success criteria
- Set monitoring thresholds

### 4.2 H0M (Hypothesis-Outcome-Measurement)

Every change must:
1. **State a clear hypothesis:** "If X, then Y"
2. **Define success criteria:** Measurable outcomes
3. **Measure actual outcomes:** Collect data (n ≥ 30 for alpha, power analysis for production)
4. **Compare against baseline (H0M):** Statistical validation (p < 0.05, effect size ≥ 20%)

### 4.3 KIO (Keep / Integrate / Omit)

Rate changes on NNP (Net New Positive) score (0.0-1.0):

- **≥0.70:** KEEP (deploy, strengthen, scale)
- **0.40-0.69:** INTEGRATE (adapt, test, merge)
- **<0.40:** OMIT (prune, document, archive)

**Criteria Weights:**
- Trust & Security: 40%
- Strategic Alignment: 30%
- Business Value: 20%
- Technical Feasibility: 10%

---

## 5. Dynamic Routing: Thinking/Non-Thinking

### 5.1 Default: Non-Thinking (Haiku 4.5)

Use for:
- CRUD operations
- Simple transformations
- Template filling
- Known-good patterns

**Budget:** 1x cost multiplier

### 5.2 Thinking Mode (Sonnet)

Use for:
- Complex reasoning
- Novel problems
- Multi-step logic
- Adversarial analysis

**Budget:** 3x cost multiplier
**Requires:** Orchestrator approval

### 5.3 Opus Mode

**Requires:** Explicit user authorization
**Budget:** 10x cost multiplier
**Reserved for:** Critical governance decisions only

### 5.4 Budget Enforcement

- Track cumulative costs per mission
- Alert at 80% of budget
- Hard stop at 100% of budget
- Funded by **Student Pack Cloud Credits**

---

## 6. Quality Gates: Zero Regression

### 6.1 P0: Security (Zero Tolerance)

**Gates:**
- No secrets in code (100% detection)
- No API keys in files (100% detection)
- Exploit success rate = 0.0%

**Enforcement:**
- CodeQL security scanning
- Secret scanning alerts
- Manual review for cryptographic code

**Violation Response:** Immediate rollback, incident report

### 6.2 P1: Performance

**Gates:**
- Hypothesis testing required (n ≥ 30 for alpha)
- Statistical significance: p < 0.05
- Effect size: ≥ 20%
- No regression in Golden Signals

**Metrics:**
- Latency (P95)
- Error rate (%)
- Throughput (req/s)
- Saturation (CPU/memory %)

**Enforcement:** Automated benchmarking, canary rollout

### 6.3 P2: Quality

**Gates:**
- Hallucination ratio ≤ 5%
- Zero-Fake principle: Never fabricate metrics
- All claims require verification

**Enforcement:**
- Manual review
- VAR validation
- Bus message audit

---

## 7. AGENT_META: Comprehensive Provenance

All agent-generated PRs must include AGENT_META in the PR description:

```html
<!--AGENT_META
{
  "sop": "v22.0",
  "correlation_id": "uuid-v4",
  "agent_id": "CC|CU|GH|...",
  "orchestrator_mission_id": "mission-uuid",
  "subagent_tasks": [
    {
      "subagent_id": "BuildAgent",
      "task_description": "Compile TypeScript",
      "var_id": "var-uuid",
      "status": "completed"
    }
  ],
  "kio_score": 0.85,
  "svc_context": {
    "svc": 0.92,
    "ci_lower": 0.87,
    "ci_upper": 0.95,
    "cohort_size": 100
  },
  "h0m_gates": {
    "p0_security": "pass",
    "p1_performance": "pass",
    "p2_quality": "pass"
  },
  "golden_signals": {
    "latency_p95_ms": 1250,
    "error_rate_pct": 0.5,
    "throughput_rps": 150,
    "saturation_cpu_pct": 45,
    "saturation_memory_pct": 60
  },
  "provenance": {
    "bus_messages": [
      "DevAge/bus/message_bus.jsonl:12345",
      "DevAge/bus/message_bus.jsonl:12350"
    ],
    "var_records": [
      "DevAge/bus/var_bus.jsonl:789",
      "DevAge/bus/var_bus.jsonl:790"
    ]
  }
}
-->
```

### 7.1 Required Fields

- `sop`: Protocol version (must be `"v22.0"` or higher)
- `correlation_id`: Unique mission identifier
- `agent_id`: Agent that created the PR

### 7.2 Recommended Fields

- `orchestrator_mission_id`: Link to orchestrator mission
- `subagent_tasks`: Array of subagent executions
- `kio_score`: KIO decision score
- `svc_context`: Statistical validation context
- `h0m_gates`: Quality gate status
- `golden_signals`: Observability metrics
- `provenance`: Links to bus messages and VARs

---

## 8. GitHub App and Trusted Bridge

### 8.1 GitHub App: AiCan-Orchestrator

**Purpose:** Secure, privileged access to GitHub API

**Capabilities:**
- Create PRs
- Update issue status
- Trigger workflows
- Manage repository settings

**Installation:** Required for production use

### 8.2 Dual-Lane Trusted Bridge (SOP v17.3.1)

**HMAC Lane:**
- For sandbox/browser agents
- Uses `RELAY_HMAC_SECRET`
- HMAC-SHA256 signatures
- Signature verification via `repository_dispatch`

**JWT Lane:**
- For server agents (Orchestrator)
- Uses `SERVICE_JWT_PUBLIC_KEY`
- RS256 signatures
- Privileged operations

**Enforcement:** All `repository_dispatch` events must include valid signature

---

## 9. Observability & Secrets Management

### 9.1 Observability Platform

**Tool:** Sentry (or approved Student Pack alternative)

**Data Sources:**
- RTRs (Reasoning Trace Records)
- VARs (Verifiable Action Records)
- Bus messages
- GitHub Actions logs

**Dashboard:** Live "Scientific Notebook" view

**Metrics:**
- Golden Signals (latency, errors, traffic, saturation)
- Agent activity timeline
- Mission success rate
- Budget consumption

### 9.2 Secrets Management

**Tool:** Doppler (or approved Student Pack alternative)

**Managed Secrets:**
- API keys (Anthropic, OpenAI, etc.)
- GitHub App keys
- HMAC secrets
- JWT keys
- Database credentials

**Access Control:**
- Environment-based isolation
- Least-privilege principle
- Audit logging

---

## 10. Migration Guide

### 10.1 Immediate (All Agents)

1. ✅ Read SOP v22 and Compatibility Map
2. ✅ Emit `sop: v22.0` in new Bus messages
3. ✅ Include AGENT_META in new PRs

### 10.2 Week 1 (Core Agents)

1. Update directive logic to emit to Orchestrator
2. Link provenance in AGENT_META
3. Adopt Thinking/Non-Thinking routing policy

### 10.3 Week 2 (Subagents + Orchestrator)

1. Deploy Orchestrator with Phase 1-5 lifecycle
2. Migrate Subagents to emit VARs
3. Enable conformance workflow

### 10.4 Week 3 (Integration)

1. Add GitHub App secrets
2. Add Trusted Bridge secrets
3. Run smoke tests

### 10.5 Week 4 (Enforcement)

1. Enable conformance workflow as required status check
2. Monitor SVC metrics for regressions
3. Quarterly governance review

---

## 11. Enforcement & Compliance

### 11.1 Required Status Checks

All PRs must pass:
1. **SOP v22 Conformance** (`.github/workflows/sop-v22-conformance.yml`)
2. **VAP Validation** (VAR schema compliance)
3. **CodeQL Security Scan** (zero critical vulnerabilities)
4. **Codecov** (no coverage regression)

### 11.2 Exemptions

Use label `sop-v22-exempt` to bypass conformance checks for:
- Emergency hotfixes
- Documentation-only changes
- Non-agent PRs

**Note:** Exemptions are logged and reviewed quarterly

### 11.3 Violations

**Response Protocol:**
1. Automated rollback (if deployed)
2. Incident report to governance team
3. Root cause analysis (RCA)
4. Protocol update (if systemic issue)

### 11.4 Quarterly Review

Governance team reviews:
- Golden Signals trends
- Exemption usage
- Protocol effectiveness
- Budget consumption

---

## Appendices

### A. Glossary

- **Core Agent:** User-facing interface, no execution
- **Subagent:** Execution-only worker
- **Orchestrator:** Mediates Core Agents → Subagents
- **VAR:** Verifiable Action Record
- **RTR:** Reasoning Trace Record
- **H0M:** Hypothesis-Outcome-Measurement
- **KIO:** Keep-Integrate-Omit
- **F²S²:** Fast, Safe, Simple, Scalable
- **SVC:** Statistical Validation Confidence

### B. Related Documents

- [SOP v22 Compatibility Map](./SOP_V22_COMPATIBILITY_MAP.md)
- [SOP v14: Bus Communication Schema](../DevAge/SOP_v14_BUS_SCHEMA.md)
- [SOP v18: Verifiable Action Protocol](./SOP_V18_VERIFIABLE_ACTION_PROTOCOL.md)
- [SOP v17.2: MergeProof](./MERGEPROOF_SOP_V17_2.md)
- [GitHub App and Trusted Bridge](./GITHUB_APP_AND_TRUSTED_BRIDGE.md)

### C. Change Log

- **v22.2.2** (2025-11-02): Added § 0.9 IFF Protocol with CONTEXT format (C-O-N-T-E-X)
  - Clarified agent execution authority: EXECUTE → DELEGATE → IFF REQUEST USER
  - Added execution hierarchy (3-tier decision model)
  - Documented CC (Claude Code) has all user capabilities for workspace operations
  - Corrected IFF interpretation: "If and only if" = last resort, not default
  - Added examples for correct execution, delegation, and IFF requests
- **v22.0** (2025-10-28): Initial comprehensive protocol release
- **v22.1** (TBD): Future enhancements

---

**Maintained by:** AiCan DSM Governance Team
**Last Updated:** 2025-11-02 (v22.2.2 - IFF Protocol Clarification)
**Status:** Active

---

**End of Document**
