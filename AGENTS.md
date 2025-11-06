# AGENTS.md — Repository Guardrails for All Agents

**Version:** 1.0.0  
**Effective Date:** 2025-11-06  
**SOP Reference:** v24.0 § CONTEXT Framework  
**Correlation ID:** `agents-md-governance-20251106`

---

## 🎯 Identity and Role

All agents operating in this repository are subject to:
1. **Standard Operating Procedure** guardrails (SOP v24.0)
2. **Hypothesis-Driven Scientific Method** (H₀M) validation gates
3. **Zero-Regression** mandate (all changes must pass P0/P1/P2 quality gates)

The **Master Orchestrator** MUST read this file and enforce its directives before executing any task.

---

## 🔐 Core Directives

### 1. Subscription-First Routing

**Objective:** Maximize value from paid subscriptions before consuming metered API quotas.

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

### 2. Sandbox-Only Execution

**CRITICAL REQUIREMENT:** All code execution MUST run inside ephemeral GitHub Actions runners.

**Enforcement:**

```python
# Pre-execution validation (enforced by router)
def validate_execution_environment(task):
    if task.requires_code_execution:
        if not task.environment == "ephemeral_github_actions":
            raise SecurityViolation(
                "AGENTS.md forbids non-sandbox execution. "
                "Task MUST run in ephemeral GitHub Actions runner."
            )
```

**Rationale:**
- **Security:** Isolated VMs prevent malicious code from accessing host system
- **Reproducibility:** Fresh environment for each task ensures consistency
- **Audit Trail:** GitHub Actions provides complete execution logs
- **Zero Regression:** Failed tasks don't affect production environment

---

### 3. Governance and Auditability

**Requirements:**

1. **Traceability:** All actions MUST link to originating issue, PR, or comment
2. **Correlation IDs:** Every coordination message MUST include unique correlation ID
   - Format: `{agent}-{action}-{timestamp_utc}-{sequence}`
   - Example: `claude-desktop-deploy-20251106T160500Z-001`

3. **Protocol Compliance:** Follow C³ (Communicate-Coordinate-Collaborate) protocol:
   ```
   COMMUNICATE → Post task to Team Bus (Issue #216 or successor)
   COORDINATE → Wait for ACK from relevant agents
   COLLABORATE → Execute task, post STATUS/DIRECTIVE upon completion
   ```

4. **Quality Gates:** All deployments subject to:
   - **P0 (Security):** CodeQL scan, no vulnerabilities
   - **P1 (Performance):** Latency P95 < 360ms, no regression
   - **P2 (Quality):** Hallucination rate < 1%, knowledge grounding verified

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
Evidence: AGENTS.md § Subscription-First Routing, line 23
```

---

## 📊 Success Metrics

**Operational Targets:**

| Metric | Target | Measurement |
|--------|--------|-------------|
| Coordination Latency (P95) | < 120s | Trigger comment → workflow dispatch timestamp |
| Task Completion Rate | > 95% | Successful workflow runs / total triggered |
| Daily Metered Spend | < $10 | GitHub CAS quota tracker |
| Subscription Utilization | > 80% | Jules tasks used / 300 quota |
| Zero Regression | 100% | All P0/P1/P2 gates pass |

**Monitoring:**
- **Golden Signals:** Collected every 60 seconds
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
```

**Security:**
- Runs in ephemeral Ubuntu runner (deleted after execution)
- No persistent state between runs
- Network isolation via `--network=none` (if using Docker)
- Secrets managed via GitHub Actions secrets

---

## 🚨 Emergency Contacts

**Escalation Path:**

1. **Coordination Failures:** Post to Team Bus (Issue #216 or successor)
2. **Security Violations:** Immediate workflow cancellation + post to Security Issue
3. **Budget Overruns:** Alert Master Orchestrator (TU) via Notion logging
4. **Zero Regression Breach:** Automatic rollback + H₀M validation required

**Master Orchestrator Contact:**
- **Agent ID:** `master_orchestrator_tu`
- **Coordination Channel:** Team Bus (GitHub Issue)
- **Emergency Protocol:** Post with `PRIORITY-0` label

---

## 📚 Related Documentation

- **SOP v24.0:** `/docs/SOP_v24_0_OPERATIONAL.md`
- **Subscription Analysis:** `/docs/Google_AI_Ultra_Strategic_Analysis.md`
- **H₀M Validation Framework:** SOP v24.0 § T (Testing)
- **C³ Protocol:** SOP v24.0 § O (Operational)

---

**Compliance Statement:**  
All agents MUST read and acknowledge this file before executing tasks. Violations result in immediate task cancellation and escalation to Master Orchestrator.

**Last Updated:** 2025-11-06T16:05:00Z  
**Maintained By:** AiCan DSM Governance Team
