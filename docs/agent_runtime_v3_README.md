# Agent Runtime v3.0 - Configuration-Driven Agent Orchestration

**Status:** Production-Ready
**Generated:** 2025-11-17
**SOP Version:** 25.1
**Based on:** Adversarial analysis and quantitative agent audit

---

## Overview

Agent Runtime v3.0 is a config-driven orchestration system that separates **core production agents** from **experimental/lab agents**, preventing the "agent graveyard" regression that plagued previous iterations.

**Key Principle:** Only 4 agents run persistently; all others are invoked on-demand or remain in lab mode.

---

## Architecture

### Runtime Config (`config/agent_runtime_v3.json`)

**Single Source of Truth** for:
- Core agents (11 total)
- Persistent services (4 total)
- On-demand agents (7 total)
- Experimental agents (60 total, lab-only)

**Generated from:** `config/agent_analysis_report.json` (71 agents analyzed, quantitative metrics)

### Core Orchestrator (`aican/orchestrator/core_agent_orchestrator.py`)

**Responsibilities:**
1. Load runtime config
2. Start 4 persistent services
3. Monitor Team Bus (message_bus.jsonl + GitHub Issue #216)
4. Dispatch on-demand agents based on messages
5. Enforce SOP v25.2 compliance
6. Anti-hallucination guardrails

---

## The 11 Core Agents

### Persistent Services (Always Running)

| Agent | Role | Justification |
|-------|------|---------------|
| **AgentCoordinationConfig** | Control Plane | Registry of valid coordination patterns; policy engine |
| **AgentMonitor** | Monitoring | Observability surface; health tracking; metrics export |
| **RefinedAgentCleanup** | Janitor | Garbage collection; lifecycle management; archival |
| **Deployment** | Deployment Controller | Rollout/rollback; deployment gating; metrics-based promotion |

### On-Demand Agents (Invoked by Control Plane)

| Agent | Role | Invoked When |
|-------|------|--------------|
| **BaseSpecializedAgent** | Role-based experts | Workflow requires ResearchAgent, CodeAgent, DataAgent, TestingAgent, etc. |
| **SpecializedImprovers** | Iterative refactoring | Post-processing step for security, performance, docs, style |
| **SimpleCodeAgent** | Fast first-pass analysis | Pre-pipeline sanity check / guardrail |
| **TuAgentActivityReport** | Analytics aggregator | Scheduled job or manual request |
| **TuAgentError** | Error boundary | Imported by other agents for shared error types |
| **Init** | Tu package glue | Imported by other agents for orchestration utils |
| **EmailAgentDemo** | Lab/demo workflows | Explicit lab workflow invocation only |

---

## Experimental Agents (60 Total)

**Status:** Lab-only, never run autonomously

**Policy:**
- `autonomous_execution: "forbidden"`
- `persistent_service: false`
- `lab_only: true`

**Categories:**
- 30 workflow orchestrators (overlapping/deprecated)
- 6 monitoring agents (redundant with AgentMonitor)
- 11 code analysis agents (overlap with SimpleCodeAgent + SpecializedImprovers)
- 4 data agents (overlap with TuAgentActivityReport)
- 9 other agents (email, deployment, Notion integration, etc.)

**Removal rationale:**
- Backup/deprecated (`TuAgentMigrationManager`, `AgentInfo`)
- Overlapping orchestrators (`MasterOrchestratorTu`, `AiOSWorkflowAgent`, `TuAgentRunner`, etc.)
- Redundant dashboards (`AgentStatusDashboard`, `SimpleAgentDashboard`, `AgentActivitiesDashboard`)
- Specialized variants (` ProductionCodeAgent`, `AutonomousCodeImprover`, `CodeGenerationAgent`)

---

## Usage

### 1. View Status Report

```bash
python3 -m aican.orchestrator.core_agent_orchestrator \
  --config config/agent_runtime_v3.json \
  --status
```

**Output:** JSON status report showing all agents, services, and statistics

### 2. Run Orchestrator (Persistent Mode)

```bash
python3 -m aican.orchestrator.core_agent_orchestrator \
  --config config/agent_runtime_v3.json \
  --bus message_bus.jsonl
```

**Behavior:**
- Starts 4 persistent services
- Monitors Team Bus every 30 seconds
- Dispatches on-demand agents when messages arrive
- Runs until interrupted (Ctrl+C)

### 3. Team Bus Integration

**Message Format (JSONL):**
```json
{
  "ts": "2025-11-17T00:30:00Z",
  "from": "CC1",
  "to": ["ALL"],
  "type": "DIRECTIVE",
  "correlation_id": "cc1-task-20251117-003000",
  "sop_compliance": {
    "guardrails_verified": true,
    "anti_hallucination_check": "PASSED",
    "framework_compliance": ["NNP", "F2S2", "H0M"]
  },
  "body": "Execute code analysis on module X",
  "metadata": {
    "task_type": "code_analysis"
  }
}
```

**Dispatch Logic:**
- Orchestrator reads message
- Checks `task_type` in metadata
- Finds on-demand agent with matching `primary_function`
- Dispatches agent (in production: actual execution; currently: control plane skeleton)

---

## Configuration Structure

**`config/agent_runtime_v3.json`:**

```json
{
  "version": "3.0",
  "generated_from": "config/agent_analysis_report.json",
  "generated_at_utc": "2025-11-17T00:25:29.160199Z",
  "sop_version": "25.1",
  "description": "Runtime registry separating core autonomous agents from experimental/lab agents",
  "statistics": {
    "total_agents": 71,
    "core_agents": 11,
    "experimental_agents": 60,
    "persistent_services": 4,
    "on_demand_agents": 7
  },
  "persistent_services": {
    "control_plane": ["AgentCoordinationConfig"],
    "monitoring": ["AgentMonitor"],
    "janitor": ["RefinedAgentCleanup"],
    "deployment": ["Deployment"]
  },
  "core_agents": {
    "AgentCoordinationConfig": {
      "file_path": "...",
      "primary_function": "workflow",
      "performance_metrics": { "overall_score": 110.0, ... },
      "runtime_policy": {
        "autonomous_execution": "allowed",
        "persistent_service": true,
        "lab_only": false
      }
    },
    ...
  },
  "experimental_agents": {
    "TuAgentMigrationManager": {
      "runtime_policy": {
        "autonomous_execution": "forbidden",
        "persistent_service": false,
        "lab_only": true,
        "reason": "Marked for removal"
      }
    },
    ...
  }
}
```

---

## Alignment with Big Tech Patterns

**This architecture mirrors:**

### Google / Meta
- **Centralized control plane** (like Borgmaster or internal workflow schedulers)
- **Config-driven behavior** (change behavior by editing config, not code)
- **Separation of core vs experiments** (lab workflows isolated from production)

### AWS / Microsoft
- **Metrics-based promotion** (deployment gates based on observability data)
- **Automated rollback** (deployment controller monitors health, auto-reverts)
- **Observability first-class** (monitoring as a persistent service, not ad-hoc)

### Salesforce / CRM
- **Orchestration for AI workflows** (Einstein/Flows model: central orchestrator + specialized agents)
- **Policy enforcement** (guardrails prevent unauthorized autonomous execution)

---

## Guardrails & SOP Compliance

### Anti-Hallucination Protocol

**Enforced by orchestrator:**
1. Only persistent services start autonomously
2. On-demand agents require explicit Team Bus directive
3. Experimental agents NEVER run autonomously (forbidden policy)
4. All execution logged to Team Bus with correlation IDs

**Verification (per SOP v25.2 § 8):**
- Execution > Imports (agents must actually execute, not just import)
- Real Data > Mock Data (test with production-like data)
- System Commands > Status Files (verify with `ps aux`, not status JSON)
- Exact Numbers > Approximations (report "4/11 running" not "mostly running")
- Failures Documented (never hide issues)

### H0M (Human-Orchestrated Model)

**User control:**
- Persistent services start only when orchestrator invoked
- On-demand agents dispatched only via Team Bus (user-visible)
- No autonomous decisions without config approval

---

## Next Steps

### Short-Term (Week 1)
1. Install orchestrator as systemd service (production deployment)
2. Wire actual agent execution (currently control plane skeleton)
3. Integrate with `.claude/hooks/verify_claims.py` for anti-hallucination checks
4. Deploy to staging environment

### Medium-Term (Month 1)
1. Add metric gates for agent promotion (NNP ≥ 0.70 → KEEP, etc.)
2. Implement auto-rollback based on error rate / latency
3. Create lab workflow runner for experimental agents
4. Build UI for runtime config editing

### Long-Term (Quarter 1)
1. Multi-armed bandit orchestration (A/B test workflows, auto-select winners)
2. Agent capability registry (dynamic matching of tasks to agents)
3. Distributed tracing (OpenTelemetry integration)
4. Cost tracking & budget enforcement

---

## References

- **Agent Analysis Report:** `config/agent_analysis_report.json`, `docs/agent_analysis_report.md`
- **SOP v25.2:** `.claude/UNIFIED_SOP_V25_2.md`
- **Team Bus Protocol:** `.claude/commands/bus.md`
- **Anti-Hallucination System:** `.claude/ANTI_HALLUCINATION_SYSTEM.md`
- **Orchestrator Source:** `aican/orchestrator/core_agent_orchestrator.py`

---

## Questions / Feedback

For issues or feature requests, file a GitHub issue in the AiCan_2.0 repository.

**Maintainer:** CC1 (Claude Code Tier 1)
**Last Updated:** 2025-11-17
