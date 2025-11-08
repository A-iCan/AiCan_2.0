# Parallel Execution Framework

**Goal:** Use all 3 subscriptions simultaneously  
**Expected:** 2.5-3x throughput increase  
**Status:** Implementation ready

## Implementation

See: /Users/nguythe/DevAge/SUBSCRIPTION_STRATEGY.md (ParallelOrchestrator class)

## Usage

```python
orchestrator = ParallelOrchestrator()
results = await orchestrator.execute_batch([
    Task(type='code', complexity=0.8),      # → Claude Sonnet
    Task(type='content', complexity=0.6),   # → Google Pro
    Task(type='research', complexity=0.5)   # → ChatGPT
])
# All 3 execute in parallel (wall-clock time = max task time, not sum)
```
