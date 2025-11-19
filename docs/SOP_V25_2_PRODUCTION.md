# SOP v25.2 — Production Stabilization & Incremental Enhancement

**Status:** ACTIVE SSOT (supersedes v25.1, retires v23 proposals)

**Owner:** Cursor (Lead Developer) + Claude Desktop (Strategic Orchestrator)

**Last Updated:** 2025-11-19

---

## 0. Why v25.2 exists

The v23 architecture doc overstated delivered capabilities (82% documentation theater). v25.1 captured the core flow but lacked an execution plan for the current production state (97% disk usage, missing baseline agents, Staging auto-merge unverified). v25.2 defines the *smallest* evidence-based set of actions that stabilize the platform and create room for incremental upgrades.

### KIO Recap (Evidence-Based)

| Proposal | Evidence | Decision |
| --- | --- | --- |
| Master Orchestrator + Team Bus v3 | 57h uptime, validated bus cache | **KEEP** |
| Disk cleanup + baseline agents | Blocking revenue + autonomy | **KEEP** |
| Golden Signals / resource routing | Low effort once baseline is stable | **INTEGRATE after P0** |
| Anthropic "Citations" integration | Value-add once disk + agents healthy | **INTEGRATE** |
| ChromaDB/Neo4j semantic memory | 0% implemented, high infra cost | **OMIT** |
| Self-evolution framework | Requires stable baseline + 300 samples | **OMIT** |
| Jules SDK | Package not public, math flawed | **OMIT** |

---

## 1. Phase Breakdown

### Phase 0 (This Week) — **Stabilize or Stop**

1. **Disk Recovery**  
   - Target: 97% → ≤80% disk usage.  
   - Steps:  
     1. `du -sh ~/Library/* | sort -rh | head -20`  
     2. Archive/delete stale `logs/`, `s23g/coordination`, git backups.  
     3. Verify with `df -h /Users/nguythe`. Record before/after in Team Bus.
2. **Baseline Agent Deployment**  
   - Agents: `pr_creator_jwt.py`, `dsm_audit_coordinator.py`, `deployment_agent.py`.  
   - Require: secrets checked, `python3 scripts/agent_health_and_monetization_orchestrator.py check-agents` exit 0.  
   - Log health snapshot (ps, RSS) with verification block.
3. **Master Orchestrator Health**  
   - `ps -p <PID> -o pid,etime,rss,cmd` (target 7+ day uptime).  
   - If down → restart with `launchd` script + log outcome.
4. **Document Actual State**  
   - Update `outcome_locks/` + Team Bus with evidence (before/after numbers).  
   - No new features until Phase 0 is green.

### Phase 1 (Weeks 2–4) — **Instrumentation & Routing**

1. **Golden Signals Monitoring**  
   - Latency, error rate, throughput, CPU saturation.  
   - Export to Prometheus/Grafana or log summary daily.
2. **Resource Routing**  
   - Hard rules: Haiku (cheap), Sonnet (default), Opus (escalation).  
   - Implement in orchestrator config with guardrails.
3. **Anthropic Citations API**  
   - Use serverside citations instead of home-grown semantic memory.  
   - Log per-run cost + latency.
4. **Team Bus Enforcement**  
   - Every claim must include verification block (<5 min old).  
   - Use `/Users/nguythe/DevAge/bus/cc_bus_append.sh` or role-specific script.

### Phase 2 (Month 2) — **Autonomy & Data**

1. **24-hour Autonomous Run**  
   - No human interventions for 24h.  
   - Capture metrics, anomalies, restarts.
2. **H₀M Data Capture**  
   - n ≥ 300 samples for MergeProof + revenue experiments.  
   - Apply Wilson 95% CI; publish in Notebook + Team Bus.
3. **Notebook-to-OEC Integration**  
   - Use `mergeproof_notebook` + `validate_mergeproof_claims.py` for OEC + guardrails.  
   - Auto-generate `report.md` per experiment.

### Phase 3 (Month 3+) — **Scale or Defer**

Only after Phase 2 success + $5K MRR: reconsider v23 proposals (semantic memory, self-evolution). Require proof that: disk stable 30+ days, orchestrator uptime > 30d, H₀M validated (p < 0.01), 88/88 gate enforced.

---

## 2. Execution Guardrails

1. **Verification Blocks** (mandatory)  
   ```json
   "verification": {
     "command": "ps -p 86355 -o pid,etime,rss,cmd",
     "output": "86355 7-03:22:11 512000K ...",
     "timestamp": "2025-11-20T03:10:00Z",
     "agent_id": "CU3"
   }
   ```
2. **Team Bus Workflow**  
   - `tail -n 5 /Users/nguythe/DevAge/bus/message_bus.jsonl` before posting.  
   - Append via role script (cc/cd/cg).  
   - Final STATUS/DIRECTIVE after completing tasks.
3. **Atomic Writes**  
   - Use SOP §5 protocol for all file writes (`tmp → move`).
4. **88/88 Test Mandate**  
   - No user-facing claims without the 88-test suite green.

---

## 3. Role Expectations

| Role | Responsibility |
| --- | --- |
| **Claude Desktop (CD)** | Strategy, adversarial audits, Team Bus coordination, no code. |
| **Claude Code (CC)** | Bash/git/scripts, deployment, automation. |
| **Cursor (Lead Dev)** | IDE, code changes, validation, bus bridge. |
| **GG (Research & Monetization)** | Revenue experiments, market positioning, bus directives. |
| **CU Sessions** | Execute directives, log outcomes, avoid idle time. |

---

## 4. Bus Templates

```json
{
  "from": "CU3",
  "to": ["GG", "CD", "CC"],
  "priority": "P0_EXECUTION",
  "sop": "AiDP-SOP §2",
  "type": "STATUS",
  "ts": "2025-11-19T11:38:38Z",
  "correlation_id": "CU3_PHASE0_STATUS",
  "payload": {
    "summary": "Disk cleanup complete: 97% → 64%",
    "evidence": {
      "before": "df ... 97%",
      "after": "df ... 64%"
    }
  },
  "verification": {
    "command": "df -h /Users/nguythe",
    "output": "... 64%",
    "timestamp": "2025-11-19T11:35:07Z",
    "agent_id": "CU3"
  }
}
```

---

## 5. Appendices

1. **KIO Reference** — `keep`: v25.1 P0 fixes, orchestrator stabilization, disk cleanup. `integrate`: resource routing, citations, golden signals. `omit`: semantic memory stack, self-evolution, Jules SDK.
2. **MergeProof Validation Protocol** — Use `DevAge/scripts/audit_wrapper.py` + `mergeproof_notebook` with 5-run medians (device/network metadata logged). Guardrail: median category drop > 3 points → FAIL.
3. **Sales Experiment Logging** — `DevAge/monetization/mergeproof_outbound_log.csv` (contacts, replies, revenue). Reset daily if needed but keep historical copy.

---

**Remember:** Stabilize → Validate → Enhance. Anything else is documentation theater.
