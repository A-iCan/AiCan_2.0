# DevApp: Applications Layer

**Purpose**: Build user-facing applications and UX that call promoted agents.

## Key Rules

1. **Only call PROMOTED agents** from `config/agents.yaml`
2. **Never make infra changes** (use Directives to bus instead)
3. **Log all agent interactions** for metrics
4. **Handle agent failures gracefully**

## Structure

- `config/agents.yaml`  List of promoted agents available to this layer
- `apps/`  Application code (CLI, dashboards, APIs)
- `tests/`  Integration tests with agents

## Getting Started

1. Check `config/agents.yaml` for available agents
2. Call agents via their endpoints
3. Store results in your app database
4. Log interactions for evaluation

## Example

```typescript
import { loadPromotedAgents } from '../config/agents.yaml';

const agents = loadPromotedAgents();
const growthAgent = agents.find(a => a.id === 'growth-agent');

const result = await fetch(growthAgent.endpoint, {
  method: 'POST',
  body: JSON.stringify({ goal: 'draft sales email' })
});
```

**See**: `docs/PLATFORM_MODEL.md` for full architecture.
