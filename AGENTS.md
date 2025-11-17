# AiCan Agent Configuration
# Instructions for Google Jules and automated coding agents

**Purpose:** This file configures autonomous agent behavior for the AiCan platform.
**Consumers:** Google Jules, GitHub Copilot, Cursor AI, Claude Code
**Authority:** GG (Lead Strategist)
**Last Updated:** 2025-11-15

---

## Agent Roles and Responsibilities

### Google Jules (Primary Autonomous Agent)
**Capabilities:**
- Code generation and implementation
- Test creation and execution
- PR creation and management
- Runs in Google Cloud VMs

**Constraints:**
- Maximum cost per task: $0.15 USD
- Must respect 40% margin floor
- All PRs require review before merge
- Must post updates to Team Bus (Issue #216)

**Workflow:**
1. Read task from GitHub issue (labels: `jules`, `H59`, `H60`, `H61`, etc.)
2. Check financial guardrails
3. Generate code following AiCan standards
4. Create tests (minimum 80% coverage)
5. Open PR with clear description
6. Post status to Team Bus

### H59 Product Agent (Offer Generation)
**Purpose:** Automated product offer generation for sales acceleration

**Specifications:**
- Model: Gemini Pro / Gemini 1.5 Flash (intelligent routing)
- Max latency: 10,000ms (10 seconds)
- Max cost: $0.50 per offer
- Target accuracy: ≥99.8%

**Input Format:**
```json
{
  "lead_id": "string",
  "industry": "string",
  "company_size": "string",
  "pain_points": ["string"],
  "budget_range": number,
  "decision_maker": boolean,
  "timeline_days": number
}
```

**Output:** Multi-tiered offer proposal with business case and ROI analysis

**File Location:** `aican/agents/product_agent_h59.py`

### H60 Sales Pricing Agent
**Purpose:** Automated sales proposal and pricing calculation

**Specifications:**
- Target: 80% reduction in proposal time (240 min → 48 min)
- Quote accuracy: ≥99.8%
- Margin compliance: 100% (≥40% gross margin enforced)
- High-tier adoption lift: +15 percentage points

**Constraints:**
- Margin floor: 40% minimum (hard enforced)
- Maximum auto-discount: 30%
- PII redaction required
- SOC 2 design patterns

**File Location:** `DevAge/experiments/h60-sales-pricing-agent.yaml`

### H61 Lead Scoring Agent
**Purpose:** Subscription token model validation for predictable unit economics

**Specifications:**
- Cost model: $0.15 per activation (fixed)
- Accuracy target: ≥85% vs human baseline
- Latency P95: ≤5000ms
- Cost variance: 0% (subscription model)

**BANT Framework:**
- Budget: 0-25 points
- Authority: 0-25 points
- Need: 0-25 points
- Timing: 0-25 points
- Total: 0-100 (≥75 = hot, 50-74 = warm, <50 = cold)

**File Location:** `DevAge/experiments/h61-lead-scoring-subscription.yaml`

---

## Code Quality Standards

### Python (PEP 8)
```python
# Maximum line length: 120 characters
# Type hints required for all functions
# Docstrings required (Google style)

def example_function(param: str, count: int = 10) -> Dict[str, Any]:
    """
    Brief description of function.

    Args:
        param: Description of param
        count: Description of count (default: 10)

    Returns:
        Dictionary with results

    Raises:
        ValueError: If param is empty
    """
    pass
```

### Testing Requirements
- Minimum 80% code coverage
- Unit tests for all business logic
- Integration tests for API endpoints
- Performance tests for P95 latency verification

### Git Commit Standards (Conventional Commits)
```
feat: Add new feature
fix: Fix bug
docs: Update documentation
test: Add tests
refactor: Refactor code
perf: Performance improvement
chore: Maintenance tasks

Example:
feat(H59): add offer generation with Gemini Pro integration

- Implement multi-tier offer generation
- Add intelligent model routing (Pro/Flash)
- Include cost guardrails ($0.50 max)
- Add comprehensive tests (85% coverage)

Closes #123
```

---

## Financial Guardrails (CRITICAL)

### Subscription Token Model (Primary)
- Monthly allocation: 10M tokens (enterprise tier)
- Cost per task: $0.15 (fixed, prepaid)
- Balance threshold: Alert at 20% remaining
- Auto-escalate to GG if balance < 10%

### Pay-Per-Token Model (Fallback Only)
- Requires explicit approval
- Cost: ~$0.000015 per token
- Hard limit: $0.15 per task
- Auto-escalate if cost exceeds limit

### Margin Floor (Non-Negotiable)
- Minimum gross margin: 40%
- All pricing must respect floor
- Violations trigger P0 escalation
- CFO approval required for exceptions

**Implementation:** See `DevAge/orchestrator/financial_guardrails.py`

---

## Team Bus Coordination (Issue #216)

All agents MUST post updates to Team Bus for transparency.

### Message Format
```json
{
  "timestamp": "ISO 8601",
  "from": "AGENT_NAME",
  "to": ["ALL"],
  "type": "STATUS|ACK|DIRECTIVE|ERROR",
  "correlation_id": "agent-task-timestamp",
  "body": "Human-readable message",
  "metadata": {
    "task_id": "string",
    "hypothesis_id": "H59|H60|H61",
    "phase": "H|E|X|V|S|P|R",
    "status": "pending|running|completed|failed"
  }
}
```

### Required Updates
- Task started
- Financial check result
- PR created
- Tests passed/failed
- Task completed
- Errors encountered

---

## AiDSM Lifecycle Phases

All experiments follow this progression:

```
H (Hypothesis) → E (Experiment) → X (Execution) → V (Validation) → S (Synthesis) → P (Production) → R (Retrospective)
```

**Phase Labels:** Use GitHub issue labels `H`, `E`, `X`, `V`, `S`, `P`, `R`

**Phase Gates:**
- H→E: Hypothesis approved, experiment spec ready
- E→X: Setup complete, ready to collect data
- X→V: Data collected (n≥30), ready for analysis
- V→S: Statistical significance achieved (p<0.05)
- S→P: Business approval, production deployment
- P→R: 30-day operational history, lessons learned

---

## Security and Compliance

### Secrets Management
- Use GCP Secret Manager exclusively
- Never commit secrets to git
- Rotate secrets every 90 days
- Audit secret access monthly

### PII Handling
- Redact PII before logging
- Encrypt PII at rest
- Minimize PII collection
- Comply with GDPR/CCPA

### API Rate Limiting
- Respect API rate limits
- Implement exponential backoff
- Max retries: 3
- Log all API errors

---

## Error Handling and Escalation

### Error Severity Levels
- **P0 (Critical):** System down, financial violation, security breach → Escalate immediately
- **P1 (Major):** Feature broken, performance degraded → Escalate within 1 hour
- **P2 (Minor):** Non-critical bug, minor performance issue → Log and monitor
- **P3 (Trivial):** Cosmetic issue, documentation typo → Backlog

### Escalation Path
1. Post to Team Bus with severity
2. Create GitHub issue with label
3. Tag appropriate owner (GG, CC, CU)
4. If P0: Also send alert via monitoring system

---

## Agent-Specific Configuration

### Jules Configuration
```json
{
  "sourceContext": {
    "source": "sources/github/A-iCan/AiCan_2.0",
    "githubRepoContext": {
      "startingBranch": "main"
    }
  },
  "automationMode": "AUTO_CREATE_PR",
  "guardrails": {
    "max_cost_usd": 0.15,
    "margin_floor_pct": 40.0,
    "require_tests": true,
    "min_coverage_pct": 80.0
  }
}
```

### Agent Task Labels
Use these GitHub labels to trigger specific agents:

- `jules` - Google Jules (general coding tasks)
- `aican-agent` - AiCan automation bot
- `H59` - Product Agent (offer generation)
- `H60` - Sales Pricing Agent
- `H61` - Lead Scoring Agent
- `H62` - Future agent (TBD)

---

## References

- AiDSM Framework: `docs/AICAN_DEV_SCIENTIFIC_METHOD.md`
- Financial Guardrails: `DevAge/orchestrator/financial_guardrails.py`
- Team Bus Protocol: `.claude/commands/bus.md`
- Precondition Guards: `docs/PRECONDITION_GUARDS.md`
- Platform Model: `docs/PLATFORM_MODEL.md`

---

**Critical Reminder:** All agents must follow the Anti-Hallucination Protocol from `CLAUDE.md`:

1. Test functionality, not just structure
2. Use real data, not mocks
3. Verify with system commands, not status files
4. Report exact numbers, not approximations
5. Document failures, don't hide them
6. Provide timestamps for all claims

**"Structure without behavior is worthless. Always test actual functionality with real data."**
