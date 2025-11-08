---
name: SOP v22 Compliant Pull Request
about: Template for agent-generated PRs following SOP v22 Unified AgentOps Protocol
title: '[AGENT] '
labels: ['sop-v22']
---

## 📋 Description

<!-- Brief description of the changes in this PR -->

## 🏷️ SOP Compliance

**SOP Version:** v22.0  
**sop:** "v22.0"

## 🤖 AGENT_META

<!--AGENT_META
{
  "sop": "v22.0",
  "correlation_id": "AGENT-TASK-YYYYMMDD-NNN",
  "agent_id": "CU|CC|CD|CG|GG|GH",
  "orchestrator_mission_id": "om-XXXXX",
  "subagent_tasks": [
    {
      "id": "task-001",
      "agent": "SubagentName",
      "var_id": "var-XXXXX"
    }
  ],
  "h0m": {
    "hypothesis": "Clear hypothesis for experimental work",
    "gates": {
      "p0_security": true,
      "p1_performance": true,
      "p2_quality": true
    },
    "decision": "KEEP|INTEGRATE|OMIT"
  },
  "kio_score": 0.85,
  "svc_context": {
    "compliant_cohort_svc": 0.92,
    "ci95_low": 0.88,
    "ci95_high": 0.96
  },
  "golden_signals": {
    "latency_p95_ms": null,
    "error_rate_pct": null,
    "throughput_per_hour": null,
    "saturation_cpu_pct": null
  },
  "provenance": {
    "bus_messages": ["DevAge/bus/message_bus.jsonl#LXXX"],
    "var_records": ["DevAge/bus/var_bus.jsonl#LXXX"]
  },
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
}
-->

## 🔄 Type of Change

- [ ] 🐛 Bug fix (non-breaking)
- [ ] ✨ New feature (non-breaking)
- [ ] 💥 Breaking change
- [ ] 📚 Documentation update
- [ ] 🔧 Refactoring
- [ ] ⚡ Performance improvement
- [ ] 🧪 Test improvements

## 🧪 Testing

- [ ] Tests pass locally
- [ ] New tests added for new functionality
- [ ] Golden Signals measured (or justified null)
- [ ] VAP compliance (VARs emitted for P0/P1 operations)

## 📊 H0M Analysis (if experimental)

### Hypothesis
<!-- State clear hypothesis -->

### Baseline Metrics
<!-- Current state before change -->

### Target Metrics
<!-- Expected state after change -->

### Measured Outcomes
<!-- Actual results -->

### Gate Decision
- [ ] **KEEP** (NNP ≥ 0.70) - Deploy, strengthen, scale
- [ ] **INTEGRATE** (NNP 0.40-0.69) - Adapt, test, merge with caution
- [ ] **OMIT** (NNP < 0.40) - Prune, document, do not deploy

## 📈 Performance Impact

- [ ] No performance impact
- [ ] Improves performance (specify metrics)
- [ ] Minor performance impact (< 5%)
- [ ] Significant performance impact (> 5%) - details below

**Golden Signals:**
- Latency P95: `___ms` (target: ≤360ms coordination, ≤2s execution)
- Error Rate: `___%` (target: 0%)
- Throughput: `___/hr` (target: ≥12)
- Saturation CPU: `___%` (target: <80%)

## 🔐 Security Checklist

- [ ] No secrets in code
- [ ] No API keys committed
- [ ] CodeQL alerts = 0 (critical/high)
- [ ] HMAC signatures present (if using repository_dispatch)
- [ ] Exploit success rate = 0.0%

## 📝 Quality Gates

### P0: Security (Zero Tolerance)
- [ ] No secrets in code
- [ ] No forbidden paths modified
- [ ] Exploit success rate = 0.0%

### P1: Performance
- [ ] Hypothesis testing (if applicable, n ≥ 30 for production)
- [ ] p < 0.05 (statistical significance)
- [ ] Effect size ≥ 20% (practical significance)

### P2: Quality
- [ ] Hallucination ratio ≤ 5%
- [ ] SVC_compliant ≥ 0.90 (if targeting auto-merge)
- [ ] AGENT_META present and valid
- [ ] TAA (Triple Assessment Agents) validation passed
  - [ ] TAA1co (Code Agent) - Code quality ≥ 0.70
  - [ ] TAA1st (Statistician) - Statistical validation (if applicable)
  - [ ] TAA1sc (Scientist) - Experimental validation (if applicable)

## 🔗 Provenance

### Bus Messages
<!-- Link to Bus coordination messages -->
- DevAge/bus/message_bus.jsonl#LXXX

### Verifiable Action Records
<!-- Link to VARs from Subagent execution -->
- DevAge/bus/var_bus.jsonl#LXXX

### Related Issues
<!-- Link to GitHub issues -->
Closes #(issue number)

## 🚀 Deployment Notes

<!-- Any special deployment considerations -->

## 📚 References

- [SOP v22 Unified AgentOps Protocol](./docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md)
- [SOP v22 Compatibility Map](./docs/SOP_V22_COMPATIBILITY_MAP.md)
- [Agent Overlay (CC)](./docs/agents/CC.md) | [Agent Overlay (CU)](./docs/agents/CU.md)

---

**Agent Signature:**  
Agent: `___` | Model: `___` | Timestamp: `___`
