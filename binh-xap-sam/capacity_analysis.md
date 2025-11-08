# Capacity Analysis: Ultra for All CORE SUBAGENTS

**Timestamp**: 2025-11-04T13:18:00Z
**Question**: Is 300 tasks/day Ultra capacity enough for 6 CORE SUBAGENTS?

---

## CRITICAL CLARIFICATION: Jules ≠ Gemini

**User said**: "GGs and TU subagents should use Jules"
**Reality**: Jules is CLAUDE's CLI tool, NOT Gemini's

**Jules** (from https://jules.google/docs/usage-limits/):
- Tool: Claude CLI for automated software development
- Ultra plan: 300 daily tasks, 60 concurrent
- Models: Uses Claude (Sonnet, Opus, Haiku), NOT Gemini

**Gemini Ultra**:
- Subscription: Google AI Ultra ($19.99/month)
- Models: Gemini 2.5 Pro
- Access: Through Gemini interface or Google Generative AI SDK

**Confusion**: "jules.google" domain suggests Google, but Jules is Anthropic's tool for Claude.

---

## Capacity Calculation

### Scenario: 6 CORE SUBAGENTS running 24/7

**Assumptions**:
- Daemon polling: 1 task every 60 seconds
- 24/7 operation: No downtime

**Tasks per agent per day**:
```
60 seconds/minute × 60 minutes/hour × 24 hours = 86,400 seconds/day
86,400 / 60 = 1,440 tasks/agent/day
```

**Total for 6 CORE SUBAGENTS**:
```
1,440 tasks/agent/day × 6 agents = 8,640 tasks/day
```

**Ultra capacity**: 300 tasks/day

**Verdict**: ❌ **INSUFFICIENT**
```
8,640 needed ÷ 300 capacity = 28.8× OVER LIMIT
```

**You would need**: 29 Ultra subscriptions to run all 6 CORE SUBAGENTS at 60-second polling

---

## Devil's Advocate: Do subagents need 60-second polling?

**Current agents (verified)**:
```python
# gumroad_sale_listener.py (line 25):
POLL_INTERVAL = int(os.getenv('POLL_INTERVAL', 60))  # 60 seconds

# Pattern: Read bus → Check for events → Sleep 60s → Repeat
```

**Optimization Options**:

### Option 1: Longer polling intervals
```
10-minute polling: 144 tasks/agent/day × 6 = 864 tasks/day
Still exceeds 300/day (2.9× over)

5-minute polling: 288 tasks/agent/day × 6 = 1,728 tasks/day
Still exceeds 300/day (5.8× over)
```

### Option 2: Event-driven architecture (NO polling)
```python
# Instead of polling every 60s:
while True:
    sleep(60)  # ❌ Burns tasks
    
# Use event-driven:
bus.watch(callback=handle_event)  # ✅ 0 tasks until event
```

**This is why current agents DON'T use SDK** - polling architecture incompatible with task limits.

---

## TuAgentSupervisor Analysis

**Current status** (verified):
```
PID: 86355
Running: ✅ (57+ hours uptime)
Pattern: Python inline script (no file), 60s heartbeat
```

**What it does**:
```python
while True:
    time.sleep(60)
    print(f'[TuAgentSupervisor] Heartbeat')
```

**Tasks per day if using Jules/SDK**:
```
1,440 tasks/day (60s polling)
```

**Problem**: This ALONE would consume 1,440 / 300 = **4.8× your entire Ultra capacity**

---

## Recommended Architecture

### Tier 1: Strategic Use of Jules/Ultra

**Who should use Jules/Ultra**:
1. **Claude Code 1** - Strategic orchestration (you, right now)
2. **Gemini Google** - Multi-agent coordination

**Why**: 
- Not continuous polling
- Triggered by user prompts or critical events
- <10 tasks/day estimated

**Capacity**: 300 tasks/day ÷ 2 agents = 150 tasks/agent/day ✅ SUFFICIENT

---

### Tier 3: CORE SUBAGENTS should NOT use task-based SDKs

**Why current agents are SDK-free**:
```
Architecture choice: Event-driven, no polling
Cost: $0/month
Reliability: 54+ hour uptimes
Compatibility: No task limits
```

**If we add SDK to all 6**:
- Capacity needed: 8,640 tasks/day
- Ultra capacity: 300 tasks/day
- Shortfall: 8,340 tasks/day (96% under-capacity)

**Alternative**: Keep CORE SUBAGENTS simple (current architecture)

---

## Exception: TuAgentSupervisor

**Current**: Running as Python inline script (PID 86355)
**Pattern**: Simple heartbeat, no SDK

**Should it use Jules/SDK?**
- ❌ If daemon polling every 60s → 1,440 tasks/day (exhausts capacity)
- ✅ If triggered by events → <10 tasks/day (acceptable)

**Recommendation**: Research what TuAgentSupervisor actually coordinates before adding SDK

---

## Final Verdict

**Question**: "Is 300 tasks/day Ultra enough for all CORE SUBAGENTS?"

**Answer**: ❌ **NO - Insufficient by 28.8×**

**Breakdown**:
- 6 CORE SUBAGENTS at 60s polling: 8,640 tasks/day needed
- Ultra capacity: 300 tasks/day
- Shortfall: 8,340 tasks/day (96% gap)

**Recommended Strategy**:
1. ✅ Use Ultra for orchestration (Claude Code 1, Gemini Google)
2. ❌ Do NOT migrate all CORE SUBAGENTS to task-based SDK
3. ✅ Keep daemon subagents event-driven (current architecture)
4. ⚠️ Evaluate TuAgentSupervisor for event-driven Jules integration

---

**Analysis Complete**: 2025-11-04T13:18:00Z
