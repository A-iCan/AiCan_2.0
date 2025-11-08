# CONTEXT Framework for AiCan DSM Operations

**Version:** 25.1 | **Framework:** CONTEXT | **Scope:** GLOBAL

---

## C — CLEAR AND CONCISE INSTRUCTIONS

### Agent Architecture

**CORE AGENTS** (Human-prompted, subscription interfaces):
- Claude Desktop (CD), Claude Code (CC), Cursor (CU), ChatGPT (CG), Gemini (GG)

**CORE SUBAGENTS** (Autonomous daemons, event-driven):
- Master Orchestrator (TU), PR Creator, Deployment Agent, DSM Audit, Gumroad Listener, Code Improver, Code Coordinator

### Global Workflow Philosophy

```
Read Bus → Ground Claims → Route to Subscription → Execute → Verify → Post Status
```

**Core Principle:** Subscription-first routing maximizes $490/mo fixed costs, minimizes variable API costs.

---

## O — OPERATIONAL PHILOSOPHY

### Zero-Regression Mandate

Every change must maintain or improve existing functionality. Rollback triggers automatically on:
- Error rate >5%
- Latency P95 >360ms
- Security gate failure

### Subscription-First Routing

**Priority 1:** Use paid subscriptions ($490/mo flat rate)
- Google Ultra ($260/mo): Grounding, research, verification
- Claude Max ($200/mo): Strategy, Jules reasoning (300 tasks/day)
- ChatGPT Team+ ($30/mo): Content, real-time web
- Cursor Pro (included): Development
- GitHub Education (included): CI/CD

**Priority 2:** API fallback only when subscriptions exhausted
- Target: <$50/mo API costs
- Haiku 70% / Sonnet 25% / Opus 5%

### Knowledge Grounding Standard

All factual claims require:
- Minimum confidence: 0.70
- Primary provider: Google Ultra Deep Research
- Fallback: Claude Max + web search
- Evidence: 2+ independent sources

---

## N — NAMING AND STANDARDS

### Correlation ID Format

```
{purpose}-{agent}-{timestamp}-{hash4}

Examples:
- deployment-cd-20251107-a3f2
- grounding-gg-20251107-b8c1
- coordination-tu-20251107-9d4e
```

### Message Bus Format

```json
{
  "correlation_id": "purpose-agent-timestamp-hash",
  "from": "AGENT_ID",
  "type": "CLAIM|COMPLETE|ERROR",
  "priority": "P0|P1|P2",
  "timestamp": "2025-11-07T23:00:00Z",
  "grounding": {
    "sources": ["url1", "url2"],
    "confidence": 0.85,
    "provider": "google_ultra"
  }
}
```

### Agent Nomenclature

- First mention: Full name with abbreviation → "Claude Desktop (CD)"
- Subsequent: Abbreviation only → "CD"
- Subagents: Agent + "sa" suffix → "GGsa" (Gemini Google subagent)

---

## T — TESTING AND QUALITY GATES

### Gate Hierarchy

**P0: Security** (Zero tolerance)
- CodeQL scan: Fail on critical
- Dependency scan: Fail on high
- Secrets detection: Fail on any

**P0.5: Knowledge Grounding** (NEW)
- Confidence threshold: ≥0.70
- Provider: Google Ultra primary
- Coverage target: ≥95% of claims

**P1: Performance** (Auto-rollback)
- Latency P95: Alert >330ms, rollback >360ms
- Error rate: Alert >2%, rollback >5%
- CPU: Alert >90%, rollback >95%

**P2: Quality** (Manual review)
- Hallucination rate: <1%
- H₀M validation: n≥300, p<0.01
- Code coverage: >80%

### H₀M Statistical Framework

All production changes require:
- Sample size: n≥300
- Significance: p<0.01
- Zero regression: 100% backward compatibility

---

## E — EXAMPLES AND REFERENCES

### Example 1: Ground a Claim (Google Ultra)

```python
# Use Google Ultra Deep Research for grounding
import google.generativeai as genai

model = genai.GenerativeModel("gemini-2.0-flash-exp")
response = model.generate_content(f"""
VERIFY: {claim}
SOURCES: repo, docs, team_bus
OUTPUT: {{confidence: 0.0-1.0, sources: [urls]}}
""")
```

### Example 2: Jules Rate-Limited Reasoning (Claude Max)

```python
# Claude Max subscription via Jules (300 tasks/day)
from anthropic import Anthropic

client = Anthropic()
if rate_limiter.check_capacity():  # <300 today
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )
    rate_limiter.increment()
```

### Example 3: Subscription-First Model Selection

```python
def select_model(task_type: str):
    routes = {
        "grounding": ("google_ultra", "gemini-2.0-flash-exp"),
        "reasoning": ("claude_max", "claude-opus-4"),
        "content": ("chatgpt_team", "gpt-4o"),
        "code": ("cursor_pro", "claude-sonnet-4")
    }
    return routes.get(task_type, ("claude_api", "haiku"))  # fallback
```

---

## X — XPECTATIONS AND BOUNDARIES

### MUST (Non-negotiable)

- Use correlation_id in every message
- Ground factual claims (confidence ≥0.70 via Google Ultra)
- Route to subscriptions before API
- Post status every 5 min during execution
- Respect Jules 300 tasks/day hard cap
- Human approval for production deploys

### NEVER (Prohibited)

- Execute without correlation_id
- Make ungrounded claims (confidence <0.70)
- Use API when subscription available
- Exceed Jules 300/day limit
- Bypass P0 security gates
- Deploy without H₀M validation (n≥300, p<0.01)

### Escalation Paths

| Level | Trigger | Handler | SLA |
|-------|---------|---------|-----|
| L1 | Coordination conflict | Message bus | Auto |
| L2 | Resource contention | Master Orchestrator | 5min |
| L3 | Quality failure | Human + TAA review | 1hr |
| L4 | Security breach | Emergency halt | Immediate |

---

## T — TOOLS AND DEPENDENCIES

### Subscription Services ($490/mo)

```yaml
google_ultra:  # $260/mo - PRIMARY for grounding
  models: [gemini-2.0-flash-exp, gemini-exp-1206]
  features: [deep_research, 2M_context, real_time_web]
  quota: unlimited
  priority: 1

claude_max:  # $200/mo - PRIMARY for reasoning
  models: [claude-opus-4, claude-sonnet-4.5]
  features: [jules_300_daily, projects, extended_context]
  quota: unlimited
  priority: 1

chatgpt_team_plus:  # $30/mo
  models: [gpt-4o, gpt-5, o1-pro]
  features: [real_time_web, dalle3]
  quota: unlimited
  priority: 1

cursor_pro:  # Included
  features: [unlimited_completions, composer]
  priority: 1

github_education:  # Included
  features: [copilot, 2000_actions_min/mo, 60_codespaces_hrs/mo]
  priority: 1
```

### API Fallback (Pay-per-token, <$50/mo target)

```yaml
claude_api:
  haiku: $0.25/$1.25 per 1M (70% allocation)
  sonnet: $3/$15 per 1M (25% allocation)
  opus: $15/$75 per 1M (5% allocation)
  
  use_only_when:
    - subscriptions_exhausted: true
    - autonomous_batch_processing: true
```

### Development Tools

- Git: Version control, PR workflow
- pytest: Testing framework (>80% coverage)
- CodeQL: Security scanning (P0 gate)
- gunicorn: Production server (17 workers)

### Monitoring Tools

- Golden Signals: Latency P95, error rate, throughput, saturation
- Bus monitor: Message queue health
- Cost tracker: API usage vs budget

---

## Cost Optimization Matrix

| Resource | Monthly Cost | Usage Target | ROI |
|----------|--------------|--------------|-----|
| Subscriptions | $490 | 90-95% tasks | Flat rate |
| API fallback | <$50 | 5-10% tasks | 60-70% savings vs all-API |
| **Total** | **~$540** | **100%** | **$300-400/mo saved** |

---

## Revision History

- **v25.1** (2025-11-07): Added P0.5 Grounding Gate, subscription-first routing
- **v25.0** (2025-11-07): Base CONTEXT framework
- **v24.1** (2025-11-06): Previous SOP format

---

**Maintained by:** AiCan DSM Governance Team  
**Review Cadence:** Quarterly  
**Next Review:** 2026-02-07
