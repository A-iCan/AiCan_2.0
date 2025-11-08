# Jules Integration Architecture for Proxy Subagents

**Timestamp**: 2025-11-04T13:25:00Z
**Architect**: Claude Code 1 (CC1)
**Framework**: SOP v23.0 + Jules Ultra (300 tasks/day)

---

## Naming Convention (Established)

**Suffix "sa" = subagent** (proxy for CORE AGENT)

**CORE AGENTS** (Interface-based, user-prompted):
- GG = Gemini Google
- CC = Claude Code  
- CU = Cursor
- CG = ChatGPT
- GH = GitHub Copilot

**PROXY SUBAGENTS** (Autonomous, Jules-powered):
- **GGsa** = Gemini Google subagent (proxy for GG)
- **CUsa** = Cursor subagent (proxy for CU) [if needed]
- **CCsa** = Claude Code subagent (proxy for CC) [if needed]

---

## Jules-Enabled Subagents (Per User Directive)

### 1. GGsa (Gemini Google subagent)
**Role**: Proxy for GG CORE AGENT
**Jules Usage**: Strategic coordination, multi-agent orchestration
**Estimated Tasks**: 50-100 tasks/day
**Why Jules**: Needs Claude reasoning for complex coordination decisions

### 2. TU (TuAgentSupervisor / Master Orchestrator)
**Current Status**: Running (PID 86355, 57+ hours)
**File**: `/Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/master_orchestrator_tu.py`
**Role**: CEO-level task orchestration
**Jules Usage**: Strategic planning, resource allocation, decision approval
**Estimated Tasks**: 30-50 tasks/day
**Why Jules**: CEO-level reasoning requires advanced AI

### 3. PCA (Production Code Agent)
**Status**: Need to verify - likely `production_improver.py` or `consolidated_code_agent.py`
**Role**: Production code analysis and improvements
**Jules Usage**: Code reasoning, refactoring decisions
**Estimated Tasks**: 50-80 tasks/day
**Why Jules**: Complex code analysis needs Claude expertise

### 4. Master Orchestrator
**Status**: Already identified as `master_orchestrator_tu.py` (same as TU above)
**Conclusion**: TU and Master Orchestrator are the SAME agent

---

## Total Jules Capacity Calculation

**Jules Ultra Capacity**: 300 tasks/day, 60 concurrent

**Estimated Usage**:
```
GGsa:              50-100 tasks/day
TU/Master Orch:    30-50 tasks/day
PCA:               50-80 tasks/day
────────────────────────────────
Total:             130-230 tasks/day
```

**Verdict**: ✅ **FITS WITHIN 300 tasks/day limit**

**Buffer**: 70-170 tasks/day remaining (23-57% spare capacity)

---

## Architecture Pattern: Event-Driven Jules

**CRITICAL**: Do NOT use polling architecture with Jules

**❌ WRONG (Polling - exhausts capacity)**:
```python
while True:
    # Call Jules SDK every 60s
    result = jules_client.execute(task)
    time.sleep(60)
# Result: 1,440 tasks/day per agent = capacity explosion
```

**✅ CORRECT (Event-Driven)**:
```python
# Only call Jules when event occurs
def on_bus_event(event):
    if needs_reasoning(event):
        result = jules_client.execute(task)
        return result
    else:
        # Simple logic, no Jules needed
        return handle_simple(event)
```

**Key Principle**: Jules for **reasoning**, not for **polling**

---

## Jules Integration Pattern

### Base Pattern for Jules-Enabled Subagent

```python
#!/usr/bin/env python3
"""
GGsa - Gemini Google Subagent (Proxy)
Jules-powered autonomous agent for strategic coordination
"""

import os
from anthropic import Anthropic
from typing import Dict, Any

class GGsa:
    """Gemini Google subagent - Jules/Claude powered"""
    
    def __init__(self):
        self.agent_id = "ggsa"
        # Jules uses Claude SDK under the hood
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model = "claude-3-5-sonnet-20241022"  # Jules default
        
    def should_use_jules(self, event: Dict[str, Any]) -> bool:
        """Determine if event needs Jules reasoning"""
        # Only use Jules for complex coordination
        complex_types = [
            "STRATEGIC_DIRECTIVE",
            "MULTI_AGENT_COORDINATION",
            "CRISIS_MANAGEMENT",
            "RESOURCE_ALLOCATION"
        ]
        return event.get("type") in complex_types
        
    def handle_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Event-driven handler - NOT polling"""
        
        if not self.should_use_jules(event):
            # Simple logic, no Jules
            return self.handle_simple(event)
            
        # Use Jules for reasoning
        prompt = self.build_coordination_prompt(event)
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return {
            "status": "success",
            "agent_id": self.agent_id,
            "reasoning": response.content[0].text,
            "token_usage": response.usage
        }
        
    def handle_simple(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle simple events without Jules"""
        # Deterministic logic only
        return {"status": "handled_simple", "event": event}
```

---

## Implementation Priority

### Phase 1: GGsa (P0 - Immediate)
**Why First**: Strategic coordination for team recovery
**Estimated Effort**: 2-4 hours
**Tasks**:
1. Create `aican/agents/ggsa.py`
2. Implement event-driven Jules integration
3. Add to CORE SUBAGENTS startup
4. Test with Team Bus coordination events

### Phase 2: TU/Master Orchestrator Enhancement (P1)
**Current Status**: Already running, needs Jules upgrade
**Estimated Effort**: 3-5 hours
**Tasks**:
1. Add Jules SDK to existing `master_orchestrator_tu.py`
2. Keep event-driven (NOT polling)
3. Add CEO-level reasoning for strategic tasks
4. Maintain 57+ hour uptime stability

### Phase 3: PCA Integration (P1)
**Needs Research**: Identify exact PCA file
**Estimated Effort**: 2-4 hours (after identification)
**Tasks**:
1. Locate production_code_agent or equivalent
2. Add Jules SDK for code reasoning
3. Event-driven: Only call Jules for complex refactoring
4. Simple fixes stay deterministic

---

## Success Criteria

**Target**: 3 Jules-enabled subagents operational

**Metrics**:
- Jules task usage: 130-230 tasks/day (< 300 limit)
- Agent uptime: >90% (maintain stability)
- Response latency: <2s for event handling
- Reasoning quality: Human evaluation (subjective)

**Monitoring**:
```python
# Track Jules usage per agent
jules_usage = {
    "ggsa": 0,
    "tu": 0,
    "pca": 0,
    "total": 0,
    "capacity_used_pct": 0
}
```

---

## Cost Analysis

**Jules Ultra**: $19.99/month (includes 300 tasks/day)

**Additional API costs** (if exceed 300 tasks/day):
- Claude Sonnet: $3/1M input, $15/1M output
- Estimated overage: ~$5-10/month (if 10% over limit)

**Total estimated**: $20-30/month for full Jules integration

**Comparison to current**: $0/month (no SDK)
**Value**: Strategic reasoning capabilities justify cost

---

## Risk Mitigation

### Risk 1: Capacity Exhaustion
**Mitigation**: Strict event filtering - only use Jules for complex reasoning
**Monitoring**: Track daily usage, alert at 250 tasks/day (83% capacity)

### Risk 2: Agent Downtime
**Mitigation**: Keep simple tasks deterministic (fallback without Jules)
**Monitoring**: Health checks every 5 minutes

### Risk 3: Cost Overrun
**Mitigation**: Set hard limit at 300 tasks/day per agent
**Monitoring**: Reject tasks if daily quota exceeded

---

## Next Steps

1. **Create GGsa** (immediate)
2. **Enhance TU with Jules** (after GGsa stable)
3. **Identify and upgrade PCA** (research needed)
4. **Monitor capacity usage** (daily)
5. **Optimize filtering** (reduce Jules calls for simple tasks)

---

**Architecture Complete**: 2025-11-04T13:25:00Z
**Ready for Implementation**: ✅
