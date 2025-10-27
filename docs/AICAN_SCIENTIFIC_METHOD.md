# AiCan Dev Scientific Method (v1)

**Version**: v1.0  
**SOP**: v22.0  
**Status**: Active

## Goal
Iterate at AI speed with zero regression via evidence-first experimentation cycles.

## Cycle
**Hypothesis → Experiment → Measure → Decide [K/I/O] → Outcome Lock → Learn**

1. **Hypothesis**: Define what you expect to happen
2. **Experiment**: Run time-boxed, isolated test
3. **Measure**: Collect system-behavior evidence
4. **Decide**: KEEP, INTEGRATE, or OMIT based on evidence
5. **Outcome Lock**: Write immutable JSON outcome
6. **Learn**: Feed results back into next cycle

## Evidence Rules

### 1. System-Behavior Only
- ✅ Real process checks: `ps aux | grep`, `pgrep`
- ✅ Real HTTP responses: `curl` with status codes
- ✅ Real logs: `grep` actual log files or message bus
- ❌ Status files or synthetic markers

### 2. Real (or Realistic) Data
- ✅ Production data (when safe)
- ✅ Realistic test data
- ❌ Mock-only is FAIL for P0 claims

### 3. Dual-Path Capture
- ✅ Success case captured
- ✅ Failure/silence case captured
- ❌ Silence counts as FAILURE

## Artifacts

### Experiment Specs
**Location**: `experiments/*.yml`  
**Schema**: `DevAge/schemas/experiment.schema.json`  
**Format**: YAML with id, hypothesis, run command, timeout

### Outcome Locks
**Location**: `DevAge/outcome_locks/*.json`  
**Schema**: `DevAge/schemas/outcome_lock.schema.json`  
**Format**: JSON with id, result (PASS/FAIL), decision (K/I/O), evidence

### Bus Messages (Optional)
**Location**: `DevAge/bus/message_bus.jsonl`  
**Validation**: Via existing `validate_bus_v22.py`  
**Format**: Must include `sop: v22.0`, `correlation_id`

## Workflow

### Trigger: Label-Gated
Add label `experiment:run` to PR to trigger experiment runner.

### Process
1. **Sanity Check**: Validates experiment spec on PR open/update
2. **Runner**: Executes experiment when label present
3. **Outcome**: Creates immutable outcome lock
4. **Validation**: Runs v22 bus validator (if bus messages generated)

### Example Experiment Spec

```yaml
id: test-bus-append
correlation_id: exp-bus-001
sop: v22.0
hypothesis: "Bus append script can write valid v22 messages"
success_criteria: "Message appended and validates against schema"
run:
  cmd: |
    TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    printf '{"from":"EXP","to":"ALL","priority":"P2","sop":"v22.0","type":"STATUS","ts":"%s","correlation_id":"exp-test","stream":"test","payload":{},"event_id":"exp-001"}\n' "$TS" >> DevAge/bus/message_bus.jsonl
    tail -1 DevAge/bus/message_bus.jsonl | jq -e '.sop == "v22.0"'
  timeout_sec: 30
```

## Integration with v22 Guardrails

- ✅ **Correlation ID**: Required in PR body
- ✅ **SOP Marker**: Required `sop: v22.0` in PR body
- ✅ **Bus Validation**: Existing validator runs after experiments
- ✅ **Path Scoping**: Only runs when experiment files change
- ✅ **Cost Controls**: Label-gated, time-boxed, path-scoped

## KIO Decision Framework

### KEEP (Score ≥ 0.70)
- Evidence shows success
- No regressions detected
- Performance maintained/improved
- Action: Deploy, strengthen, scale

### INTEGRATE (Score 0.40-0.69)
- Partial success
- Needs adaptation
- Action: Iterate, test, merge conditionally

### OMIT (Score < 0.40)
- Failed hypothesis
- Regressions detected
- Performance degraded
- Action: Document, archive, don't deploy

## Files

- **Schemas**: `DevAge/schemas/experiment.schema.json`, `outcome_lock.schema.json`
- **Scripts**: `DevAge/scripts/experiment_validate.py`, `outcome_lock.py`
- **Workflows**: `.github/workflows/experiment-sanity.yml`, `experiment-runner.yml`
- **Specs**: `experiments/*.yml`
- **Outcomes**: `DevAge/outcome_locks/*.json`

## Next Steps

1. Create experiment spec in `experiments/`
2. Open PR with `sop: v22.0` and `correlation_id:` in body
3. Add label `experiment:run`
4. Review outcome lock in `DevAge/outcome_locks/`
5. Decide: KEEP, INTEGRATE, or OMIT
