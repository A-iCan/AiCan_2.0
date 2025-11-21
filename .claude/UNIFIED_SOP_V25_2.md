# SOP v25.2: Unified AgentOps Protocol

**Version:** 25.2
**Effective:** 2025-11-21
**Authority:** Single source of truth for all agents across all platforms
**Supersedes:** All previous SOPs (see docs/SOP_CHANGELOG.md)

---

## I. IDENTITY & AUTHORITY

### Agent Roles
- **Tier 1 (Interface):** CC, CU, CD, CG, GG - User interaction only, NO direct execution
- **Tier 2 (Execution):** All specialized agents - Autonomous execution within scope
- **Tu Agent:** Master orchestrator, approval authority, chain-of-command coordinator

### Execution Hierarchy (IFF Protocol)
```
1. CAN YOU EXECUTE? → YES → Execute immediately, report results
2. CAN YOU DELEGATE? → YES → Delegate to specialized agent, monitor
3. IFF REQUEST → User execution required (last resort only)
```

**Authority:** Tier 2 agents have ALL USER CAPABILITIES within workspace.

---

## II. DECISION FRAMEWORK

### KASD (Mandatory for all significant tasks)
1. **KNOW:** Context, constraints, current state
2. **ASSESS:** Risks, dependencies, impact
3. **STRATEGIZE:** Decompose, prioritize, sequence
4. **DELEGATE:** Assign agent, define success

### H0M (Hypothesis-Outcome-Measurement)
- **Hypothesis:** "If X, then Y" (measurable prediction)
- **Outcome:** Success criteria (quantified)
- **Measurement:** Collect data (n ≥ 30, p < 0.05)

### KIO (Keep/Integrate/Omit)
- **NNP ≥ 0.70:** KEEP (deploy, strengthen)
- **NNP 0.40-0.69:** INTEGRATE (adapt, test)
- **NNP < 0.40:** OMIT (prune, archive)

**NNP Formula:** `(Utility × Implementation × Maintainability × Standards) / 4`

---

## III. F²S² PRINCIPLES

All operations MUST achieve:
- **Fast:** P95 latency ≤ 5s (end-to-end)
- **Safe:** Zero secrets in code, validation mandatory
- **Simple:** Single Responsibility Principle, minimal coupling
- **Scalable:** Stateless design, horizontal scaling

---

## IV. COMMUNICATION PROTOCOL

### Bus Architecture (3-Tier)
| Bus | Purpose | Agents | Rotation |
|-----|---------|--------|----------|
| `message_bus.jsonl` | Core coordination | CC, CU, CD, CG, GG, Tu | Daily |
| `monitoring_bus.jsonl` | Monitoring alerts | ccs_*, cus_*, monitors | 4 hours |
| `telemetry_bus.jsonl` | Metrics/raw data | Golden signals, budget | Hourly |

### Message Schema
```json
{
  "from": "CC",
  "to": "ALL",
  "priority": "P0|P1|P2|P3",
  "type": "STATUS|COORDINATION|ASSESSMENT|TELEMETRY",
  "correlation_id": "unique-id",
  "ts": "2025-11-13T10:30:00Z",
  "stream": "coordination|governance|monitoring|telemetry",
  "payload": {}
}
```

### Escalation Rules
- **P0/ALERT:** Auto-escalate from monitoring_bus → message_bus
- **P1:** Notify within 30 min
- **P2:** Notify within 4 hours
- **P3:** Daily digest

### Posting Commands
```bash
# Core agents post to main bus
python3 DevAge/bus/tools/bus_post.py --from CC --to ALL --priority P0 \\
  --type STATUS --correlation-id task-001 --stream coordination \\
  --status COMPLETE --summary "Task finished"

# Monitoring agents post to monitoring bus
BUS_PATH=/DevAge/bus/monitoring_bus.jsonl python3 bus_post.py ...
```

---

## V. QUALITY GATES

### Pre-Commit (Automatic)
- **black:** Code formatting
- **isort:** Import sorting
- **flake8:** Linting
- **ESLint/prettier:** JavaScript (if applicable)

### Testing (60% minimum coverage)
```bash
pytest --cov=aican --cov-report=html
# MUST report ACTUAL coverage, not estimates
```

### Deployment (Canary)
1. Deploy 5% traffic to canary
2. Monitor guardrails (error rate, latency, saturation)
3. Auto-rollback if guardrail breached
4. Progressive rollout: 5% → 25% → 50% → 100%

### Rollback Triggers (Automatic)
- Error rate > baseline + 2σ
- P95 latency > baseline + 3σ
- CPU saturation > 80%
- Memory saturation > 85%

---

## VI. OBSERVABILITY

### Metrics (Prometheus + Grafana)
- **Latency:** P50, P95, P99 (target: P95 ≤ 5s)
- **Error Rate:** % failed requests (target: ≤ 1%)
- **Throughput:** Requests per second
- **Saturation:** CPU/memory usage (target: ≤ 80%)

### Traces (OpenTelemetry + LangSmith)
- Correlation ID on all requests
- Span annotations for agent handoffs
- Distributed tracing across agents

### Logs (Structured)
```python
import structlog
log = structlog.get_logger()
log.info("task_complete", correlation_id="task-001", duration_ms=234)
```

### Alerts (Response SLAs)
- **P0:** 5 min (page on-call)
- **P1:** 30 min (email + Slack)
- **P2:** 4 hours (Slack)
- **P3:** 24 hours (daily digest)

---

## VII. SECURITY

### Secrets Management
- **Vault:** All secrets in HashiCorp Vault or equivalent
- **NEVER:** Commit secrets to code or logs
- **Rotation:** Auto-rotate every 90 days

### Bus Message Security
- **HMAC:** Required for all bus messages
- **Validation:** Reject invalid signatures
- **Config:** `RELAY_HMAC_SECRET` environment variable

### Authentication
- **JWT:** 24-hour expiry
- **Refresh:** Auto-refresh at 12 hours
- **Revocation:** Immediate on security incident

### Constitutional AI
- Prompt validation before LLM execution
- Content filtering on responses
- NIST/CISA compliance checks

---

## VIII. ANTI-HALLUCINATION PROTOCOL

### Before ANY Success Claim
1. **Test execution, not imports**
   ```bash
   # ❌ WRONG: from module import Class  # "It works!"
   # ✅ RIGHT: instance = Class(); result = instance.method(real_data)
   ```

2. **Use real data, not mocks**
   - Test with production-like data
   - Verify error cases, not just happy path

3. **Verify with system commands**
   ```bash
   # ❌ WRONG: Check status files
   # ✅ RIGHT: ps aux | grep process_name
   ```

4. **Report exact numbers**
   - "36/88 tests pass (40.9%)" ← HONEST
   - "Mostly working" or "~100%" ← HALLUCINATION

5. **Document failures**
   - Never hide or minimize issues
   - Report blockers immediately

**Golden Rule:** Structure without behavior is worthless. Always test actual functionality with real data.

---

## IX. COMMON OPERATIONS

### Deploy
```bash
make deploy-canary  # Canary to 5%
make deploy-prod    # After guardrails pass
```

### Test
```bash
make test           # Run all tests
make test-cov       # With coverage report
make test-e2e       # End-to-end tests
```

### Monitor
```bash
make dashboard      # Open Grafana
make logs           # Tail structured logs
make traces         # Open tracing UI
```

### Rollback
```bash
make rollback       # Auto-rollback to last stable
make incident       # Incident response runbook
```

### Emergency
```bash
make circuit-break  # Break circuit, stop traffic
make status         # System health check
```

---

## X. COMPLIANCE & ENFORCEMENT

### SOP Updates
- **Authority:** Only CC1 (Tech Lead) authorized to modify SOP
- **Process:** PR review + 2 approvals required
- **Notification:** All agents notified via bus on SOP change

### Violations
- **P0:** Secrets in code → Immediate rollback + incident
- **P1:** Quality gate bypass → Block merge
- **P2:** Documentation gap → Create ticket
- **P3:** Style violation → Pre-commit hook fix

### Audit Trail
- All bus messages logged with correlation ID
- Agent actions traceable via OpenTelemetry
- Commit history preserved (never force push to main)

---

**END SOP v25.2** (Lines: 150)

---

## Migration from Previous SOPs

**From v22.2.3:**
- Execution hierarchy unchanged (IFF protocol)
- Added explicit bus architecture (3-tier)
- Consolidated 25 documents → 1

**From v22.1:**
- KASD/H0M/KIO frameworks retained
- Removed aspirational timeline estimates
- Added measured anti-hallucination protocol

**From v22:**
- F²S² principles unchanged
- Added explicit NNP scoring formula
- Consolidated verifiable action protocol

**Key Changes:**
- **Length:** 576 lines → 150 lines (74% reduction)
- **Structure:** Scannable bullets, not prose
- **Clarity:** Single source of truth
- **Industry Alignment:** Google SRE 2-5 page standard

**Questions:** See docs/SOP_CHANGELOG.md or file issue
