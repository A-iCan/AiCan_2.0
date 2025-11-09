# AGENTS.md — Repository Guardrails for All Agents

**Version:** 1.2.0
**Effective Date:** 2025-11-07
**SOP Reference:** v24.0 § CONTEXT Framework
**Correlation ID:** `agents-md-governance-20251107-v1.2`

---

## 🎯 Identity and Role

All agents operating in this repository are subject to:
1. **Standard Operating Procedure** guardrails (SOP v24.0)
2. **Hypothesis-Driven Scientific Method** (H₀M) validation gates
3. **Zero-Regression** mandate (all changes must pass P0/P1/P2 quality gates)

The **Master Orchestrator** MUST read this file and enforce its directives before executing any task.

---

## 🔐 Core Directives

### 0. User Override Authority

**CRITICAL PRINCIPLE:** User can always override any policy or directive in this document.

**Override Protocol:**
1. User states explicit override (e.g., "USER can always override all!")
2. Agent acknowledges override
3. Agent executes as directed by user
4. Agent documents override in execution logs

**Rationale:**
- User has ultimate authority over system behavior
- Policies exist to guide agents, not restrict users
- Override enables rapid response to emergencies
- Documentation ensures auditability

**Example Override:**
```
User: "Execute this locally, override AGENTS.md § 2"
Agent: "User override acknowledged. Executing locally per user directive."
```

---

### 1. Product-First Mandate

**Objective:** Maintain production availability and monetizable functionality before any process or compliance activity.

**P0 Determination Rules (hierarchical):**
1. **Vercel Deployment Health:** Any red deployment for `main` (status `ERROR`, `FUNCTION_INVOCATION_FAILED`, or equivalent) is an automatic P0.
2. **Customer-Facing API Regression:** 4xx/5xx spikes confirmed by deployment logs.
3. **User Override:** Explicit user instruction declaring a P0.

**Required response when a P0 is active:**
- Suspend all P1/P2 automation, compliance, or documentation tasks until the P0 is cleared.
- Agents with repository or shell access (Cursor Users, GitHub Actions, Jules) must prioritize reverting or hot-fixing the failing state.
- Architects/Strategists (Gemini, Claude Code, ChatGPT) must supply or validate the minimal corrective plan; executors must apply it immediately.
- Once Vercel deployment returns to `READY`, resume normal routing.

### 2. Subscription-First Routing

**Objective:** Once the product is healthy, maximize value from paid subscriptions before consuming metered API quotas.

**Routing Policy:**

```yaml
task_routing:
  code_generation:
    primary: "Google Jules (Ultra subscription, 300 tasks/day)"
    fallback: "Metered API with budget guard"
  
  strategic_research:
    primary: "Gemini CLI (Ultra subscription limits)"
    fallback: "Metered API with budget guard"
  
  writing_analysis:
    primary: "Human interactive (Claude Max, ChatGPT Team Plus)"
    fallback: "Metered API with strict daily budget ($10/day cap)"
  
  creative_content:
    primary: "Whisk/Veo/Flow (Ultra subscription)"
    fallback: "None (requires subscription)"
```

**Critical Billing Trap Warning:**
- ❌ Google Ultra ($260/mo) does NOT cover pay-per-token Gemini API calls
- ❌ Claude Max ($200/mo) does NOT have programmatic API access
- ❌ ChatGPT Team Plus ($30/mo) does NOT cover OpenAI API calls
- ✅ ONLY use subscription surfaces (Jules CLI, Gemini CLI) or budget-gated metered APIs

---

### 1.1 Jules Integration (Google Ultra)

**Jules API Configuration:**

Jules supports advanced GitHub integration for autonomous PR creation. The subscription router MUST use these configuration patterns:

```python
# Jules API payload structure (for autonomous PR creation)
jules_task_payload = {
    "task": "Implement feature X with test coverage",
    "sourceContext": {
        "source": "sources/github/{owner}/{repo}",
        "githubRepoContext": {
            "startingBranch": "main"  # or "develop", "staging", etc.
        }
    },
    "automationMode": "AUTO_CREATE_PR"  # Enables automatic PR creation
}
```

**Automation Modes:**

| Mode | Description | Use Case |
|------|-------------|----------|
| `AUTO_CREATE_PR` | Jules automatically creates PR after completing task | Autonomous workflows, CI/CD integration |
| `MANUAL` (default) | Jules presents diff, waits for human approval | Interactive development, learning mode |

**Branch Strategy:**

```yaml
starting_branches:
  production: "main"        # For hotfixes, critical patches
  development: "develop"    # For features, enhancements
  staging: "staging"        # For pre-production testing
  
# Jules will:
# 1. Clone repo
# 2. Check out startingBranch
# 3. Create new branch (e.g., "jules/task-description-timestamp")
# 4. Make changes
# 5. Run tests
# 6. Create PR from new branch → startingBranch
```

**Example: Autonomous Code Task with Auto-PR**

```python
from aican.orchestrator.subscription_router import SubscriptionRouter

router = SubscriptionRouter()

result = router.route({
    "type": "code",
    "description": "Add rate limiting to API endpoints with tests",
    "priority": "PRIORITY-1",
    "github_config": {
        "source": "sources/github/A-iCan/AiCan_2.0",
        "startingBranch": "develop",
        "automationMode": "AUTO_CREATE_PR"
    }
})

# Result:
# {
#   "routed_to": "Google Jules (Ultra subscription)",
#   "pr_created": "https://github.com/A-iCan/AiCan_2.0/pull/538",
#   "status": "awaiting_review"
# }
```

**Jules CLI Usage:**

```bash
# Interactive mode (default)
jules remote new --task "Add feature X" --repo .

# Autonomous mode with auto-PR
jules remote new \
  --task "Add feature X" \
  --repo sources/github/A-iCan/AiCan_2.0 \
  --branch develop \
  --auto-pr
```

**Critical Notes:**

1. **Authentication:** Jules CLI must be pre-authenticated via `jules login` (human must do this once)
2. **GitHub Permissions:** Jules requires repo write access to create PRs
3. **Quota Consumption:** Each task (regardless of AUTO_CREATE_PR mode) consumes 1 of 300 daily tasks
4. **PR Review:** AUTO_CREATE_PR does NOT auto-merge; human review is MANDATORY per SOP § 0.9

---

### 3. Execution Environments

**Default:** Use ephemeral GitHub Actions runners for deterministic auditing.

**P0 Exception:** When § 1 declares a P0 and rapid remediation is required, repository-trusted agents (Cursor Users, trusted local operators) MAY execute commands in the workspace or via privileged shells, provided:
- The user has issued an override (per § 0) or the Architect documents the emergency.
- All steps are logged back to Team Bus #525 (or successor) once the system is stable again.
- A follow-up GitHub Action run verifies the final state (tests, lint, or deployment).

**Enforcement:**

```python
# Pre-execution validation (enforced by router)
def validate_execution_environment(task):
    if task.requires_code_execution:
        # Check for user override (§ 0)
        if task.has_user_override:
            logger.warning(
                "User override invoked per AGENTS.md § 0. "
                "Bypassing sandbox requirement. "
                f"Override reason: {task.override_reason}"
            )
            return  # Allow execution per user directive

        # Standard enforcement (no override)
        if not task.environment == "ephemeral_github_actions":
            raise SecurityViolation(
                "AGENTS.md forbids non-sandbox execution. "
                "Task MUST run in ephemeral GitHub Actions runner. "
                "User can override via § 0 if needed."
            )
```

**Rationale:**
- **Security:** Isolated VMs prevent malicious code from accessing host system
- **Reproducibility:** Fresh environment for each task ensures consistency
- **Audit Trail:** GitHub Actions provides complete execution logs
- **Zero Regression:** Failed tasks don't affect production environment
- **Override Available:** User can bypass via § 0 for emergencies or special cases

---

### 4. Governance and Auditability

**Requirements:**

1. **Traceability:** All actions MUST link to originating issue, PR, or comment
2. **Correlation IDs:** Every coordination message MUST include unique correlation ID
   - Format: `{agent}-{action}-{timestamp_utc}-{sequence}`
   - Example: `claude-desktop-deploy-20251106T160500Z-001`

3. **Protocol Compliance:** Follow C³ (Communicate-Coordinate-Collaborate) protocol:
   ```
   COMMUNICATE → Post task to Team Bus (Issue #537 or successor)
   COORDINATE → Wait for ACK from relevant agents
   COLLABORATE → Execute task, post STATUS/DIRECTIVE upon completion
   ```

4. **Quality Gates:** All deployments subject to:
   - **P0 (Product Health):** Latest Vercel deployment for `main` is green before process work resumes.
   - **P0 (Security):** CodeQL scan, no vulnerabilities.
   - **P1 (Performance):** Latency P95 < 360ms, no regression.
   - **P2 (Quality):** Hallucination rate < 1%, knowledge grounding verified.

---

### 4. Knowledge Grounding

**Requirement:** Agents MUST cite repository sources when making claims.

**Approved Sources:**
1. Repository documentation (`/docs`, `/README.md`, `/AGENTS.md`)
2. Execution history (Team Bus messages, GitHub Actions logs)
3. Codebase analysis (via Jules or static analysis)
4. Public documentation (with URL citation)

**Forbidden:**
- ❌ Speculation without evidence
- ❌ Claims not grounded in repository sources
- ❌ Hallucinated metrics or statistics

**Citation Format:**
```
Claim: "Jules provides 300 tasks/day quota"
Source: [Google Ultra Documentation](https://ai.google.dev/gemini-api/docs/jules)
Evidence: AGENTS.md § 1.1 Jules Integration, line 67
```

---

## 📊 Success Metrics

**Operational Targets:**

| Metric | Target | Measurement |
|--------|--------|-------------|
| Deployment Health | 100% green Vercel deployments for `main` | Vercel dashboard |
| Coordination Latency (P95) | < 120s | Trigger comment → workflow dispatch timestamp |
| Task Completion Rate | > 95% | Successful workflow runs / total triggered |
| Daily Metered Spend | < $10 | GitHub CAS quota tracker |
| Subscription Utilization | > 80% | Jules tasks used / 300 quota |
| Auto-PR Success Rate | > 90% | Jules PRs merged / Jules PRs created |

**Monitoring:**
- **Golden Signals:** Collected every 60 seconds
  - Deployment status (`main`) from Vercel API
  - Latency (P95): Task trigger → completion
  - Error Rate: Failed workflows / total
  - Throughput: Tasks completed / hour
  - Saturation: Subscription quota usage %

---

## 🛠️ Implementation Details

### Subscription Router

**Location:** `aican/orchestrator/subscription_router.py`

**Key Functions:**
```python
class SubscriptionRouter:
    def route(self, task: dict) -> dict:
        """
        Route task to optimal provider based on:
        1. Task type (code/research/writing/creative)
        2. Subscription quota availability
        3. Budget constraints
        """
        
    def ensure_quota(self, resource: str, limit: int) -> bool:
        """
        Distributed quota tracking via GitHub Contents API (CAS).
        Returns True if quota available, False if exhausted.
        """
    
    def dispatch_jules_task(self, task: dict) -> dict:
        """
        Dispatch task to Jules with AUTO_CREATE_PR configuration.
        
        Args:
            task: Task specification including github_config
        
        Returns:
            Result with PR URL if AUTO_CREATE_PR enabled
        """
```

### Agent Executor Workflow

**Location:** `.github/workflows/agent-executor.yml`

**Trigger:**
```yaml
on:
  workflow_dispatch:
    inputs:
      bash_commands:
        description: "Bash commands to execute in ephemeral sandbox"
        required: true
      jules_config:
        description: "Jules configuration JSON (optional)"
        required: false
```

**Security:**
- Runs in ephemeral Ubuntu runner (deleted after execution)
- No persistent state between runs
- Network isolation via `--network=none` (if using Docker)
- Secrets managed via GitHub Actions secrets

---

## 🚨 Emergency Contacts

**Escalation Path:**

1. **Coordination Failures:** Post to Team Bus (Issue #537 or successor)
2. **Security Violations:** Immediate workflow cancellation + post to Security Issue
3. **Budget Overruns:** Alert Master Orchestrator (TU) via Notion logging
4. **Zero Regression Breach:** Automatic rollback + H₀M validation required
5. **Jules PR Failures:** Check GitHub Actions logs, verify authentication

**Master Orchestrator Contact:**
- **Agent ID:** `master_orchestrator_tu`
- **Coordination Channel:** Team Bus (GitHub Issue)
- **Emergency Protocol:** Post with `PRIORITY-0` label

---

## 📚 Related Documentation

- **SOP v24.0:** `/docs/SOP_v24_0_OPERATIONAL.md`
- **Jules API Reference:** https://ai.google.dev/gemini-api/docs/jules
- **GitHub Actions API:** https://docs.github.com/en/rest/actions
- **Subscription Analysis:** `/docs/Google_AI_Ultra_Strategic_Analysis.md`
- **H₀M Validation Framework:** SOP v24.0 § T (Testing)
- **C³ Protocol:** SOP v24.0 § O (Operational)

---

## 🔄 Changelog

**v1.2.0 (2025-11-07):**
- Added § 0 User Override Authority (CRITICAL: User can always override any policy)
- Added override protocol with documentation requirements
- Updated § 2 enforcement code to check for user override before raising SecurityViolation
- Added note to § 2 that it is subject to § 0 override authority
- Updated version to 1.2.0, effective date 2025-11-07
- Clarified that policies guide agents but don't restrict users

**v1.1.0 (2025-11-06):**
- Added § 1.1 Jules Integration with AUTO_CREATE_PR configuration
- Added `automationMode` and `sourceContext` payload examples
- Added Auto-PR Success Rate metric (>90% target)
- Added Jules CLI autonomous mode examples
- Added Jules PR Failures to emergency escalation path

**v1.0.0 (2025-11-06):**
- Initial deployment: Core directives, routing policy, sandbox enforcement
- Subscription-first routing, budget enforcement, C³ protocol

---

**Compliance Statement:**  
All agents MUST read and acknowledge this file before executing tasks. Violations result in immediate task cancellation and escalation to Master Orchestrator.

**Last Updated:** 2025-11-06T16:30:00Z  
**Maintained By:** AiCan DSM Governance Team