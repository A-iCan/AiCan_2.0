# Deprecated Orchestrators Archive

**Archive Date**: 2025-11-15
**Reason**: Consolidation to canonical orchestration patterns
**Decision Record**: See `docs/STRATEGIC_ANALYSIS_2025.md` Part 4.1

## Archived Files

### 1. `agentic_orchestrator_2025.py`
**Reason**: Duplicate of supervisor pattern
**Replacement**: Use `aican/orchestrator/supervisor_agent.py`
**Migration**: Replace imports:
```python
# Old:
from aican.orchestrator.agentic_orchestrator_2025 import AgenticOrchestrator
# New:
from aican.orchestrator.supervisor_agent import SupervisorAgent
```

### 2. `deployment_orchestrator.py`
**Reason**: Specific use case, not general-purpose
**Replacement**: Use workflows with deployment tasks
**Migration**: Convert to workflow definition instead of custom orchestrator

### 3. `event_driven.py`
**Reason**: Superseded by `event_driven_engine.py`
**Replacement**: Use `aican/orchestrator/event_driven_engine.py`
**Migration**: Replace imports:
```python
# Old:
from aican.orchestrator.event_driven import EventDrivenOrchestrator
# New:
from aican.orchestrator.event_driven_engine import EventDrivenEngine
```

### 4. `plan_execute_coordinator.py`
**Reason**: Specific pattern, covered by core orchestration
**Replacement**: Use `aican/orchestrator/core.py` with planning tasks
**Migration**: Implement planning as workflow phase

### 5. `remote_dev_integration.py`
**Reason**: Specific integration, not core orchestration
**Replacement**: Implement as agent or service integration
**Migration**: Move to dedicated integration module if needed

### 6. `solid_orchestrator.py`
**Reason**: Duplicate of core pattern
**Replacement**: Use `aican/orchestrator/core.py`
**Migration**: Direct replacement, same SOLID principles

### 7. `universal_framework.py`
**Reason**: Over-engineered, adds complexity
**Replacement**: Use `aican/orchestrator/core.py` or `supervisor_agent.py`
**Migration**: Simplify to canonical patterns

## Canonical Orchestrators (Retained)

1. **`core.py`** - Base abstractions and interfaces
2. **`supervisor_agent.py`** - Hierarchical coordination (AWS Bedrock pattern)
3. **`event_driven_engine.py`** - Event-based workflows (Google Cloud EDA pattern)

## Supporting Infrastructure (Retained)

- `error_handling.py` - Error handling and retry logic
- `bus_client.py` - Team Bus communication
- `bus_schema_v3.py` - Bus message schemas
- `idempotency_store.py` - Idempotent operation support

## Restoration

If you need to restore any archived orchestrator:
```bash
git show HEAD:archive/deprecated_orchestrators_20251115/<filename>.py > aican/orchestrator/<filename>.py
```

## Support

Questions? See `docs/ARCHITECTURE_MIGRATION.md` or create GitHub issue.
