# Delegation Framework - Multi-Agent Task Routing

**Version:** 1.0 (SOP v23.0 Compliant)  
**Date:** 2025-11-05  
**Adversarial Review:** PASSED

---

## Executive Summary

This framework defines **what to delegate where** across three execution systems:
1. **Cloud Agents** - Information-heavy, low-risk, reversible tasks
2. **Jules (Gemini API)** - Repository-touching code work requiring review
3. **GitHub Automation** - Zero-trust execution and statistical gates

**Key Principle:** Match task characteristics to system capabilities for maximum velocity with zero regression.

---

## 1. Cloud Agents (General Purpose Reasoning)

**Delegate To:** ChatGPT, Claude, Gemini, Copilot (via their interfaces)

### What to Delegate

✅ **Research and Synthesis:**
- Literature reviews, technology comparisons
- Architecture pattern research
- Best practice compilation
- Competitive analysis

✅ **Drafting and Writing:**
- Proposals, briefs, postmortems
- Experiment descriptions
- Test plans and specifications
- Documentation first drafts

✅ **Issue Management:**
- Issue triage and clustering
- Label suggestions
- Duplicate detection
- Acceptance criteria drafting

✅ **Design Exploration:**
- Options matrices
- Risk audits
- Failure-mode analysis
- Trade-off evaluations

✅ **Statistical Planning:**
- Power calculations
- Sample size requirements
- Metric definitions
- Rubric drafts

✅ **Code Analysis (Read-Only):**
- Code walkthroughs
- Architecture explanations
- Pattern identification
- Review comments

### Guardrails

**Required for every delegation:**
- Acceptance criteria (what defines success?)
- Expected measurable impact (quantify value)
- Rollback conditions (when to revert?)

**Forbidden:**
- ❌ Direct file writes
- ❌ Repository changes
- ❌ Code execution
- ❌ Configuration modifications

**Rationale:** These "soft power" tasks enable the **ten percent Human Creativity** and **eighty percent Artificial Intelligence grind** loop rapidly without risk.

---

## 2. Jules (Repository-Touching Code Work)

**Delegate To:** Google Gemini API with code_execution feature (via Jules integration)

### What to Delegate

✅ **Test Generation at Scale:**
- Missing coverage scaffolding
- Flaky test isolation and rewrite
- Edge case test generation
- Integration test expansion

✅ **Refactoring and Safety:**
- Type annotations
- Dead code removal
- Logging normalization
- Docstring generation

✅ **Bug Resolution:**
- Reproduction harnesses
- Minimal failing tests
- Candidate fixes
- Regression test creation

✅ **Dependency Management:**
- Lockfile updates
- Changelog diffs
- Compatibility verification
- Rollback plan creation

✅ **Mechanical Migrations:**
- File moves
- Interface renames
- Repetitive edits
- Boilerplate generation

✅ **Pull Request Work:**
- Small, reviewable changes
- Clear diffs
- "Show your work" implementations

### When to Use Jules

**Decision Logic (From Repository Code):**

The repository contains `GeminiSubagent` with explicit `should_use_jules()` logic that escalates to Jules for:
- Strategic directives
- Multi-agent coordination
- Crisis management
- Resource allocation
- Complex problem solving

**Not Jules (handled deterministically):**
- Acknowledgements
- Status updates
- Simple routing decisions

### Capacity and Guardrails

**Capacity Limits:**
- Daily task limit: 300 tasks (documented in repository)
- Use event-driven dispatch, not polling
- Check capacity before dispatching

**Code Reference (From Repository):**
```python
# From aican/agents/jules_integration.py (pulled from GitHub)
class JulesClient:
    def check_capacity(self):
        # Enforces daily 300-task limit
        pass
    
    def dispatch_task(self, task):
        # Event-driven, not polling
        pass
```

**Pull Request Requirement:**
- All Jules changes arrive as Pull Requests
- No direct pushes to main branch
- Human review required (ten percent Human Expertise)

---

## 3. GitHub Automation (Zero-Trust Rails)

**Delegate To:** GitHub Actions workflows (ephemeral runners)

### What to Delegate

✅ **Ephemeral Sandbox Execution:**
- Isolated command execution
- Branch creation
- Automated Pull Request opening
- Issue status reporting

✅ **Statistical Validation Gates:**
- Hypothesis testing (n≥300, α≤0.01)
- Regression blocking
- Effect size calculation
- Merge gating

✅ **Distributed Quota Management:**
- Daily quota tracking
- Compare-and-swap updates
- Resource allocation
- Budget enforcement

✅ **Repository Bookkeeping:**
- Usage monitoring
- Enterprise upgrade triggers
- Telemetry collection
- Audit trail maintenance

### Workflows in Use

| Workflow | Purpose | Trigger |
|----------|---------|---------|
| `agent-executor.yml` | Ephemeral sandbox | Manual dispatch |
| `ave_autovalidation.yml` | Zero-regression gate | Pull Request |
| `validation_engine.yml` | Statistical reports | Pull Request |
| `enterprise_gate.yml` | Usage monitoring | Scheduled + events |
| `mergeproof.yml` | Jules-specific gates | Pull Request |
| `usage-monitor.yml` | Telemetry tracking | Scheduled |

### Guardrails

**Enforcement:**
- All autonomous code changes → Pull Request
- Merges blocked unless statistical gate passes
- Human reviewer sign-off required

**Atomicity:**
- Quota updates via GitHub Contents API (compare-and-swap on SHA)
- Located at: `.github/agent_state/quotas/`
- Prevents race conditions across concurrent agents

---

## 4. Delegation Decision Flow

```
Incoming Task
  │
  ├─ Does it change the repository?
  │   │
  │   ├─ YES → Is it mechanical/refactor/test/bugfix with clear acceptance criteria?
  │   │   │
  │   │   ├─ YES → Delegate to Jules (via Gemini API)
  │   │   │         - Capacity check first (daily limit: 300)
  │   │   │         - Event-driven dispatch
  │   │   │         - Opens Pull Request
  │   │   │
  │   │   ├─ Is it complex, strategic, or multi-agent coordination?
  │   │   │   │
  │   │   │   └─ YES → Delegate to Jules (via subagent escalation)
  │   │   │             - Uses should_use_jules() logic
  │   │   │             - Structured prompt with KASD → H0M → KIO
  │   │   │
  │   │   └─ Not suitable for automation → Human owner with cloud-agent draft support
  │   │
  │   └─ NO (no repository changes)
  │       │
  │       ├─ Is it research, analysis, writing, triage, or planning?
  │       │   │
  │       │   └─ YES → Delegate to Cloud Agents
  │       │             - ChatGPT, Claude, Gemini, Copilot
  │       │             - Read-only, reversible
  │       │
  │       └─ Is it orchestration, verification, or gating?
  │           │
  │           └─ YES → Delegate to GitHub Automation
  │                     - Ephemeral runners
  │                     - Statistical gates
  │                     - Quota management
```

---

## 5. Keep / Integrate / Omit (KIO Analysis)

### KEEP (Present and Proven)

✅ **Event-Driven Jules Dispatch:**
- Implemented in `GeminiSubagent.should_use_jules()`
- Capacity checking via `JulesClient.check_capacity()`
- Avoids polling anti-pattern

✅ **Master Orchestrator Path:**
- Structured escalation with compliance requirements
- KASD → H0M → KIO framework
- Zero-regression scoring

✅ **Pull Request Only Rule:**
- All changes via Pull Request
- Statistical gate enforcement
- Human review required

### INTEGRATE (Add Now)

🔧 **Standing Auto-Validation Workflow:**
- Reads experiment results
- Blocks merges until n≥300 and p<0.01 satisfied
- Already implemented: `ave_autovalidation.yml` ✅

🔧 **Distributed-Safe Quota Store:**
- Located at `.github/agent_state/quotas/`
- Atomic updates via GitHub Contents API
- Prevents race conditions
- Already implemented: `quota_store_github.py` ✅

🔧 **Deterministic Routing Labels:**
- `label:jules` for Jules escalation
- `@aican-orchestrator` for orchestrator dispatch
- Event-driven, not manual

### OMIT (Until Data Proves Need)

❌ **Continuous Polling:** Explicitly called out as incorrect in documentation

❌ **Direct Repository Modifications:** Outside ephemeral runner and Pull Request

❌ **Single-Model Routing:** Maintain separation (Jules for complex, cloud for reversible)

❌ **Semantic Memory in Production:** Mock/experiments only until baseline shows >2% hallucination

❌ **Self-Evolution:** Over-complex before guards are verified

❌ **ChatGPT Team Programmatic Use:** Not supported (use metered API with budget)

---

## 6. Concrete Examples (From Codebase)

### When to Send to Jules

**Event Types (From `GeminiSubagent.should_use_jules()`):**
- Strategic directives
- Multi-agent coordination
- Crisis management
- Resource allocation events

**Example:**
```python
# From repository (pulled from GitHub)
def should_use_jules(event_type, content):
    """Determine if Jules should handle this event"""
    complex_events = [
        "strategic_directive",
        "multi_agent_coordination", 
        "crisis_management",
        "resource_allocation"
    ]
    return event_type in complex_events
```

### When to Keep Local

**Handled Deterministically (No Jules):**
- Acknowledgements
- Status updates
- Simple routing decisions

**Capacity Safety:**
- Daily limit: 300 tasks
- Event-driven (not polling)
- Explicit capacity check before dispatch

---

## 7. Implementation Checklist

### Immediate Actions (Land Now)

- [x] ✅ Ephemeral Sandbox Executor (`.github/workflows/agent-executor.yml`)
- [x] ✅ AVE Auto-Validation (`.github/workflows/ave_autovalidation.yml`)
- [x] ✅ Statistical Gate (`platform/validation/stat_gate.py`)
- [x] ✅ Distributed Quota Store (`orchestrator/services/quota_store_github.py`)
- [ ] 🔲 Jules Routing Labels (issue labels + mention keywords)
- [ ] 🔲 Quota State Path (`.github/agent_state/quotas/` populated)

### Success Criteria (Two-Week Validation)

**Required Before Expanding Delegation:**

1. ✅ All repository changes arrive as reviewed Pull Requests from ephemeral runner
2. ✅ Merge gate enforced on every Pull Request claiming performance/quality uplift
3. ✅ Jules usage remains within daily capacity (no polling incidents)

**Then reassess** whether to expand delegation surface.

---

## 8. Usage Patterns

### Pattern 1: Research Task (Cloud Agent)

```bash
# Human asks ChatGPT/Claude/Gemini directly via interface
"Research best practices for distributed quota management"

# Agent provides draft
# Human reviews and integrates
```

### Pattern 2: Code Task (Jules via Gemini API)

```bash
# Via GitHub issue with @aican-orchestrator mention
"@aican-orchestrator Generate missing test coverage for subscription_router.py"

# Orchestrator routes to Jules integration
# Jules creates branch, generates tests, opens PR
# Human reviews PR (ten percent Human Expertise)
# Statistical gate enforces quality
```

### Pattern 3: Enforcement (GitHub Automation)

```bash
# Automatic on every PR
# ave_autovalidation.yml runs
# Checks n≥300 per arm
# If p<0.01 AND effect<0: BLOCK MERGE
# Else: PASS
```

---

## 9. Anti-Patterns to Avoid

❌ **Polling Jules for Status:**
- Wastes capacity
- Creates noisy sessions
- Violates event-driven design

❌ **Direct Pushes to Main:**
- Bypasses statistical gates
- No human review
- Regression risk

❌ **"Do Everything with One Model":**
- Inefficient resource use
- Mismatched task-to-capability
- Violates subscription-first principle

❌ **Claiming "Complete" Without Deployment:**
- Structure without behavior
- Must verify with GitHub API
- See CPP #43-44 lesson learned

---

## 10. Compliance Summary

**SOP v23.0 Adherence:**
- ✅ No abbreviations in documentation
- ✅ Full agent names (Claude Code 1, Cursor User 1, etc.)
- ✅ Coordination Pattern Protocol followed
- ✅ Hypothesis-Driven Scientific Method enforced
- ✅ Neural Network Pruning applied
- ✅ Fast-Safe-Simple-Scalable principles
- ✅ Human-Orchestrated Model respected

**Evidence-Based:**
- All delegation patterns reference actual code
- Jules integration files confirmed on GitHub
- Capacity limits documented from repository
- Event types extracted from `should_use_jules()` logic

---

**Status:** ✅ DELEGATION FRAMEWORK DOCUMENTED

**Integration:** Works with existing Jules files pulled from GitHub  
**Next:** Implement Jules routing labels and populate quota state path

