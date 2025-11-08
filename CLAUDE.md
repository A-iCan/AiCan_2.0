# Agent Guidance for AiCan 2.0 (CONTEXT Framework)

**Version:** 2.0  
**Framework:** CONTEXT  
**Purpose:** Global, always-on guidance for all AI agents  
**Size:** ~7.2KB

---

## C — Clear and Concise Instructions

### Agent Types
- **Tier 1 Core Agents:** Claude Code, Cursor, GitHub Copilot, ChatGPT, Gemini
- **Tier 2 Subagents:** Master Orchestrator, PR Creator, Audit Coordinator
- **Production Track:** Jules (Gemini Pro via Jules API)

### Workflow Philosophy
- **10% Human Creativity:** Problem definition, strategic decisions
- **80% AI Grind:** Automated execution, testing, deployment
- **10% Human Expertise:** Review, approval, quality gates

---

## O — Operational Processes

### Subscription-First Routing
**Priority 1: Paid Subscriptions ($490/mo)**
- Google Ultra ($260): Grounding, deep research → **USE FIRST**
- Claude Max ($200): Jules reasoning, strategy → **USE FIRST**
- ChatGPT Team+ ($30): Content, real-time web → **USE FIRST**
- Cursor Pro (included): Development
- GitHub Ed (included): CI/CD

**Priority 2: API Fallback (<$50/mo)**
- Only when subscriptions exhausted
- Haiku 70% / Sonnet 25% / Opus 5%

**Expected Total:** ~$540/mo (60-70% savings vs all-API)

### Zero-Regression Principles
- P1 Blocking Gate: `d≥0` for zero regression
- P2 Quality Gate: `d≥0.50` for material improvement
- All changes require H₀M validation (n≥300, p<0.01)

---

## N — Naming and Standards

### Correlation ID Format
`{purpose}-{agent}-{timestamp}-{hash}`

Examples:
- `deploy-cd-20251108T1000-abc123`
- `audit-taa-20251108T1100-def456`
- `coord-cc-20251108T1200-ghi789`

### Message Standards
- Schema: v3
- Full words only (no abbreviations)
- Required fields: `schema`, `timestamp`, `correlation_id`, `from`, `to`, `type`, `priority`, `payload`

---

## T — Testing and Quality Gates

### P0: Security Gate (MANDATORY)
- Block dangerous operations
- AST/static checks required
- No bypass allowed

### P0.5: Behavioral Verification
- Verify imports ≠ functionality
- Require system commands (`ps aux`, `git log`, `ls -la`)
- Prevent superficial validation

### P1: Performance Gate (Zero Regression)
- Effect size: `d≥0` (blocks regression)
- Sample size: `n≥300`
- P-value: `p<0.01`

### P2: Quality Gate (Material Improvement)
- Effect size: `d≥0.50` (requires meaningful improvement)
- Sample size: `n≥300`
- P-value: `p<0.01`

---

## E — Examples and References

### Knowledge Grounding (Google Ultra $260/mo)
- Confidence threshold: ≥0.70
- Target: <1% hallucination rate
- Coverage: ≥95% of claims
- Script: `~/DevAge/scripts/ground_claims.sh`

### Jules Integration (Claude Max $200/mo)
- Hard cap: 300 tasks/day
- Rate limiter: File-based counter
- Use case: Complex reasoning only
- Script: `~/DevAge/scripts/jules_reasoning.sh`

### Routing Patterns
- Infrastructure → Code Coordinator (Haiku)
- Refactor/R&D → Jules/AIS (Gemini Pro)
- Bug/Security → Code Coordinator (Sonnet/Opus)
- Docs/Analysis → ChatGPT (Haiku)

---

## X — Expectations and Boundaries

### MUST (Mandatory Requirements)
- ✅ Use correlation_id in ALL messages
- ✅ Post status updates every 5 minutes during execution
- ✅ Run security gates on all code execution
- ✅ Collect Golden Signals every 60 seconds
- ✅ Validate with H₀M (n≥300, p<0.01) before production
- ✅ Use atomic writes for bus messages
- ✅ Execute in sandboxed environment
- ✅ Human review for deployment decisions

### NEVER (Prohibited Actions)
- ❌ Execute without correlation_id
- ❌ Deploy without H₀M validation
- ❌ Ignore error rate > 2%
- ❌ Bypass security gates
- ❌ Use abbreviated words in bus messages
- ❌ Claim success without evidence
- ❌ Exceed model token limits
- ❌ Auto-deploy without human approval

### Escalation Matrix
| Level | Trigger | Handler | SLA |
|-------|---------|---------|-----|
| L1 | Routine coordination | Agent-to-Agent | Auto |
| L2 | Resource conflict | Master Orchestrator | 5min |
| L3 | Quality gate failure | Human Review | 1hr |
| L4 | Security breach | Emergency Halt | Immediate |

---

## T — Tools and Dependencies

### Subscription Matrix ($490/mo)
| Service | Cost | Use Case | Priority |
|---------|------|----------|----------|
| Google Ultra | $260/mo | Grounding, research | USE FIRST |
| Claude Max | $200/mo | Jules reasoning | USE FIRST |
| ChatGPT Team+ | $30/mo | Content, web | USE FIRST |
| Cursor Pro | Included | Development | Always |
| GitHub Ed | Included | CI/CD | Always |

### API Fallback (<$50/mo)
- Haiku: 70% allocation (monitoring, simple decisions)
- Sonnet: 25% allocation (code review, coordination)
- Opus: 5% allocation (complex reasoning, deployments)

### Core Scripts
- Bus operations: `~/DevAge/tools/bus_atomic.sh`
- Health monitoring: `~/DevAge/scripts/health_monitor.py`
- Jules capacity: `~/DevAge/scripts/jules_tracker.py`
- Deployment: `~/DevAge/scripts/deploy_canary.sh`
- Rollback: `~/DevAge/scripts/rollback.sh`
- Validation: `~/DevAge/scripts/h0m_validate.py`

---

**Status:** ACTIVE  
**Review:** Quarterly  
**Owner:** AiCan DSM Team
