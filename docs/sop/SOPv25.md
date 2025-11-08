# SOP v25.0: OPERATIONAL PROCEDURES

**Version:** 25.0
**Status:** ACTIVE
**Framework:** CONTEXT
**Effective:** 2025-11-06
**Supersedes:** v24.0
**correlation_id:** `sop-v25-context-20251106`
**CD Updates Integrated:** 2025-11-08 (v24.1 statistical thresholds, abbreviation enforcement)

---

## C — Clear and Concise Instructions

### Purpose
Execute multi-agent coordination with verified autonomy, zero regression, and evidence-based decision making.

### Scope
All AiCan DSM agents operating within the DevAge platform.

### Core Workflow

```mermaid
graph LR
    A[Read Bus] --> B[Assess Task]
    B --> C[Route by Complexity]
    C --> D[Execute with Model]
    D --> E[Verify Output]
    E --> F[Post Status]
    F --> A
```

### Agent Roles

| Agent | Model | Primary Function | Max Daily Tasks |
|-------|-------|-----------------|-----------------|
| Master Orchestrator (TU) | Opus | Strategic coordination | 10 |
| Code Coordinator (CC) | Sonnet | Code operations | 20 |
| Deployment Agent | Opus | Production deployments | 5 |
| Audit Coordinator | Sonnet | Quality validation | 10 |
| PR Creator | Haiku | Automated PRs | 20 |
| Gumroad Listener | Haiku | Sales monitoring | 60 |
| Jules (AIS) | Gemini Pro (Jules API) | Production track (BSX app, SOLID refactor, test coverage) | 300 |

---

## O — Operational Processes

### 1. Agent Startup Sequence

```bash
#!/usr/bin/env bash
# Standard agent startup procedure

# 1. Check if already running
if ps -p $(cat ~/.${AGENT_NAME}_pid 2>/dev/null) >/dev/null 2>&1; then
    echo "Agent already running"
    exit 0
fi

# 2. Start with logging
cd ~/DevAge
nohup python3 ${AGENT_NAME}.py > logs/${AGENT_NAME}_$(date +%s).log 2>&1 &
echo $! > ~/.${AGENT_NAME}_pid

# 3. Verify startup
sleep 2
if ps -p $(cat ~/.${AGENT_NAME}_pid) >/dev/null 2>&1; then
    echo "✅ ${AGENT_NAME} started: PID $(cat ~/.${AGENT_NAME}_pid)"
else
    echo "❌ ${AGENT_NAME} failed to start"
    exit 1
fi
```

### 2. Coordination Protocol (C³)

```python
def coordinate_task(task):
    """C³: Communicate → Coordinate → Collaborate"""
    
    # 1. COMMUNICATE - Read current state
    bus_state = read_bus_state()
    
    # 2. COORDINATE - Plan execution
    plan = {
        'task_id': generate_correlation_id(),
        'agent': select_agent(task),
        'model': select_model(task.complexity),
        'deadline': calculate_deadline(task.priority)
    }
    
    # 3. COLLABORATE - Execute with team
    post_to_bus({
        'type': 'CLAIM',
        'correlation_id': plan['task_id'],
        'agent': plan['agent'],
        'task': task.id
    })
    
    result = execute_task(task, plan)
    
    post_to_bus({
        'type': 'COMPLETE',
        'correlation_id': plan['task_id'],
        'result': result.status
    })
    
    return result
```

### 3. Model Selection Algorithm

```python
def select_model(task):
    """Select optimal model based on task complexity"""
    
    # Calculate complexity score
    complexity = calculate_complexity(task)
    
    # Route to appropriate model
    if complexity < 0.3:
        return 'claude-3-haiku'  # Fast, simple tasks
    elif complexity < 0.7:
        return 'claude-3-5-sonnet'  # Balanced tasks
    else:
        return 'claude-3-opus'  # Complex reasoning
    
def calculate_complexity(task):
    """Score task complexity (0.0 - 1.0)"""
    factors = {
        'token_count': len(task.text.split()) / 1000,
        'requires_reasoning': 1.0 if task.reasoning else 0.0,
        'multi_step': min(task.steps / 10, 1.0),
        'tool_usage': min(len(task.tools) / 5, 1.0)
    }
    
    weights = {
        'token_count': 0.2,
        'requires_reasoning': 0.4,
        'multi_step': 0.3,
        'tool_usage': 0.1
    }
    
    return sum(factors[k] * weights[k] for k in factors)
```

---

## N — Naming and Standards

### Abbreviation Enforcement (CD Update v24.1)

**MANDATORY:** All agents MUST use full words, no abbreviations.

**Enforcement:**
- ✅ Correct: "Claude Code", "Cursor", "GitHub Copilot", "Master Orchestrator"
- ❌ Wrong: "CC", "CU", "GH", "TU", "CD"

**Automated Validation:**
```python
def validate_naming(message):
    """Enforce full-word naming (CD update v24.1)"""
    
    abbreviations = {
        'CC': 'Claude Code',
        'CU': 'Cursor',
        'GH': 'GitHub',
        'TU': 'Master Orchestrator',
        'CD': 'Claude Desktop',
        'CG': 'ChatGPT',
        'GG': 'Gemini',
        'AIS': 'Jules'
    }
    
    violations = []
    for abbrev, full_name in abbreviations.items():
        if abbrev in message:
            violations.append(f"'{abbrev}' → '{full_name}'")
    
    if violations:
        return {
            'valid': False,
            'violations': violations,
            'action': 'REJECT - Use full words only'
        }
    
    return {'valid': True}
```

### Message Format

```json
{
  "schema": "v3",
  "timestamp": "2025-11-06T10:00:00Z",
  "correlation_id": "sop25-{agent}-{timestamp}-{hash}",
  "from": "AGENT_ID",
  "to": "TARGET_AGENT|ALL",
  "type": "DIRECTIVE|STATUS|ERROR|ACK",
  "priority": "P0|P1|P2|P3",
  "payload": {
    "action": "string",
    "data": {}
  }
}
```

### File Structure

```
~/DevAge/
├── agents/           # Agent executables
├── bus/             # Message bus
│   └── message_bus.jsonl
├── logs/            # Agent logs
├── scripts/         # Utility scripts
│   ├── health_monitor.py
│   └── deploy_canary.sh
├── tools/           # Atomic operations
│   └── bus_atomic.sh
└── validation/      # H₀M experiments
```

### Correlation IDs

Format: `{purpose}-{agent}-{timestamp}-{hash}`

Examples:
- `deploy-cd-20251106T1000-abc123`
- `audit-taa-20251106T1100-def456`
- `coord-cc-20251106T1200-ghi789`

---

## T — Testing and Quality Gates

### P0: Security Gate (MANDATORY)

```python
def security_gate(code):
    """Block dangerous operations"""
    
    blocklist = [
        'rm -rf /',
        'DROP DATABASE',
        'eval(',
        'exec(',
        '__import__'
    ]
    
    for pattern in blocklist:
        if pattern in code:
            return {
                'pass': False,
                'reason': f'Blocked pattern: {pattern}'
            }
    
    return {'pass': True}
```

### P1: Performance Gate

```yaml
thresholds:
  latency_p95_ms: 300
  error_rate_pct: 1.0
  throughput_min: 0.1
  cpu_saturation_max: 80

alerts:
  latency_p95_ms: 330      # +10%
  error_rate_pct: 2.0      # +100%
  throughput_min: 0.08     # -20%
  cpu_saturation_max: 90   # +10%

rollback:
  automatic: true
  threshold_breach: any
  cooldown_minutes: 5
```

### P1: Performance Gate (Zero Regression)

```python
def p1_performance_gate(experiment):
    """P1 Blocking Gate: d≥0 for zero regression (CD update v24.1)"""
    
    requirements = {
        'n_samples': 300,
        'p_value': 0.01,
        'effect_size_min': 0.0,  # CD update: d≥0 for zero regression
        'control_group': True,
        'outcome_lock': True
    }
    
    # Validate sample size
    if experiment.n < requirements['n_samples']:
        return {'pass': False, 'reason': f'n={experiment.n} < 300'}
    
    # Statistical test
    p_value = calculate_p_value(experiment)
    if p_value > requirements['p_value']:
        return {'pass': False, 'reason': f'p={p_value} > 0.01'}
    
    # Effect size check (CD update: d≥0 blocks regression)
    effect_size = calculate_effect_size(experiment)
    if effect_size < requirements['effect_size_min']:
        return {'pass': False, 'reason': f'd={effect_size} < 0 (regression detected)'}
    
    return {'pass': True, 'p_value': p_value, 'effect_size': effect_size}
```

### P2: Quality Validation

```python
def p2_quality_gate(experiment):
    """P2 Quality Gate: d≥0.50 for material improvement (CD update v24.1)"""
    
    requirements = {
        'n_samples': 300,
        'p_value': 0.01,
        'effect_size_min': 0.50,  # CD update: d≥0.50 for quality improvement
        'control_group': True,
        'outcome_lock': True
    }
    
    # Validate sample size
    if experiment.n < requirements['n_samples']:
        return {'valid': False, 'reason': f'n={experiment.n} < 300'}
    
    # Statistical test
    p_value = calculate_p_value(experiment)
    if p_value > requirements['p_value']:
        return {'valid': False, 'reason': f'p={p_value} > 0.01'}
    
    # Effect size check (CD update: d≥0.50 for material improvement)
    effect_size = calculate_effect_size(experiment)
    if effect_size < requirements['effect_size_min']:
        return {'valid': False, 'reason': f'd={effect_size} < 0.50 (insufficient improvement)'}
    
    return {'valid': True, 'p_value': p_value, 'effect_size': effect_size}
```

---

## E — Examples and References

### Example: Deploy Canary

```bash
# Step 1: Prepare deployment
./scripts/prepare_deploy.sh --component=agent_v2 --validate

# Step 2: Deploy to 10% traffic
./scripts/deploy_canary.sh \
  --component=agent_v2 \
  --traffic=10 \
  --duration=24h

# Step 3: Monitor metrics
watch -n 60 './scripts/health_monitor.py | jq .golden_signals'

# Step 4: Gradual rollout or rollback
if [ $ERROR_RATE -lt 2 ]; then
    ./scripts/deploy_canary.sh --component=agent_v2 --traffic=50
else
    ./scripts/rollback.sh --component=agent_v2
fi
```

### Example: Bus Coordination

```python
# Agent claiming a task
def claim_task(task_id):
    message = {
        'type': 'CLAIM',
        'from': 'CC',
        'correlation_id': f'task-cc-{timestamp()}-{task_id}',
        'task_id': task_id,
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    }
    
    # Atomic write to bus
    post_to_bus(message)
    
    # Wait for ACK
    ack = wait_for_ack(message['correlation_id'], timeout=5)
    
    if not ack:
        # Retry with backoff
        return retry_with_backoff(claim_task, task_id)
    
    return ack
```

### Example: Golden Signals Collection

```python
# Collect every 60 seconds
def collect_golden_signals():
    signals = {
        'latency_p95_ms': calculate_p95_latency(),
        'error_rate_pct': (errors / total) * 100,
        'throughput_rps': requests / elapsed_seconds,
        'saturation_cpu_pct': psutil.cpu_percent()
    }
    
    # Check thresholds
    for metric, value in signals.items():
        threshold = THRESHOLDS.get(metric)
        if threshold and not check_threshold(value, threshold):
            alert(f'{metric} breach: {value} exceeds {threshold}')
    
    return signals
```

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

### Required Infrastructure

```yaml
subscriptions:
  claude_api:
    models: [haiku, sonnet, opus]
    rate_limit: 1000/min
    cost_tracking: enabled
  
github:
  repo: A-iCan/AiCan_2.0
  actions: enabled
  issues: team-bus

monitoring:
  golden_signals: 60s
  health_check: 60s
  cost_tracking: hourly
```

### Core Scripts

```bash
# Bus operations
~/DevAge/tools/bus_atomic.sh "message"

# Health monitoring  
~/DevAge/scripts/health_monitor.py

# Jules capacity tracking
~/DevAge/scripts/jules_tracker.py

# Deployment
~/DevAge/scripts/deploy_canary.sh
~/DevAge/scripts/rollback.sh

# Validation
~/DevAge/scripts/h0m_validate.py
```

### Model Allocation

```yaml
haiku:
  use_cases: [monitoring, simple_decisions, high_frequency]
  cost: $0.25/$1.25 per 1M tokens
  allocation: 70%

sonnet:
  use_cases: [code_review, coordination, analysis]
  cost: $3/$15 per 1M tokens
  allocation: 25%

opus:
  use_cases: [complex_reasoning, deployments, strategic]
  cost: $15/$75 per 1M tokens
  allocation: 5%
```

### Capacity Limits

```python
# CORRECTED MATH
jules_capacity = {
    'daily_limit': 300,  # Tasks, not polls
    'actual_usage': 31,  # Measured LLM calls
    'capacity_pct': 10.3,  # Not 43-77%
    'human_review_hours': 7.75  # At current load
}

# Bottleneck analysis
if jules_capacity['actual_usage'] == 300:
    human_review_hours = (300 * 15) / 60  # 75 hours
    required_reviewers = 75 / 8  # 9.4 FTEs
    print("Human review is bottleneck, not Jules")
```

---

## Appendix: Quick Reference

### Emergency Commands

```bash
# Stop all agents
pkill -f "python.*agent"

# Emergency rollback
./scripts/rollback.sh --emergency --to-version=v24

# Check health
ps aux | grep -E 'orchestrator|agent' | grep -v grep

# View bus
tail -f ~/DevAge/bus/message_bus.jsonl | jq .
```

### Priority Levels

- **P0:** Security/Production break (0hr)
- **P1:** Performance/Features (24hr)
- **P2:** Quality/Refactoring (7d)
- **P3:** Documentation (Best effort)

### Golden Signals Thresholds

| Metric | Target | Alert | Rollback |
|--------|--------|-------|----------|
| Latency P95 | <300ms | >330ms | >360ms |
| Error Rate | <1% | >2% | >5% |
| Throughput | >0.1 rps | <0.08 | <0.05 |
| CPU | <80% | >90% | >95% |

---

**Status:** ACTIVE
**Review:** Quarterly
**Owner:** AiCan DSM Team

END OF SOP v25.0

