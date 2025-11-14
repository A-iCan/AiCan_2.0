# Router Refactoring Plan - Fix API Bypasses

**Date**: 2025-11-14  
**Task**: CG Task 4 - Factory-Floor Router Guard  
**Priority**: P0  
**Status**: PLANNING

---

## Problem Statement

**3 API bypasses detected** that bypass router budget enforcement:
1. `packages/api/src/gemini-service.ts` - Direct `GoogleGenerativeAI` calls
2. `frontend/src/services/ExplanationService.ts` - Frontend direct API calls
3. `iaf/workflows/gmail_auto_responder.py` - Python workflows bypass router

**Impact**: **UNKNOWN** - Actual bypass usage not measured. Estimate: ~30% of API calls unmetered → potential $150/month overrun. **REQUIRES MEASUREMENT**.

---

## Solution Architecture

### Option 1: Refactor to Use Router (Recommended)

**For TypeScript/JavaScript files:**
- **NOTE**: Router exists in `worktrees/*/ops/router.ts`, not main workspace
- Option A: Copy router to main workspace `ops/router.ts`
- Option B: Import from worktree location (not recommended)
- Import router: `import { runTask } from '../../ops/router'` (after copying)
- Replace direct API calls with `runTask('summarize', input, 'agent-name')`
- Router handles: Budget checks, cost tracking, telemetry

**For Python workflows:**
- Create router proxy endpoint: `POST /api/router-proxy`
- Python calls proxy instead of direct API
- Proxy routes through router

### Option 2: Add Budget Checks to Bypasses (Fallback)

- Add `BudgetTracker` checks before API calls
- Log telemetry manually
- Less ideal (duplicates logic)

---

## Implementation Steps

### Step 1: Refactor `gemini-service.ts`

**Current**:
```typescript
this.genAI = new GoogleGenerativeAI(this.apiKey);
const model = this.genAI.getGenerativeModel({ model: 'gemini-1.5-pro-latest' });
```

**Target**:
```typescript
import { runTask } from '../../ops/router';

// Replace direct calls with router
const result = await runTask('extract_structured', prompt, 'gemini-service');
```

**Challenges**:
- Router expects string input, gemini-service uses structured schema
- Need to adapt router to support schema-based requests
- Or wrap router call with schema conversion

### Step 2: Refactor `ExplanationService.ts`

**Current**:
```typescript
this.genAI = new GoogleGenerativeAI(apiKey);
const model = this.genAI.getGenerativeModel({ model: this.model });
```

**Target**:
- Option A: Call backend API endpoint (recommended)
  - Frontend → `POST /api/explain` → Backend uses router
- Option B: Router proxy endpoint
  - Frontend → `POST /api/router-proxy` → Router

**Recommendation**: Option A (backend API endpoint)

### Step 3: Refactor `gmail_auto_responder.py`

**Current**:
```python
from langchain_anthropic import ChatAnthropic
llm_fast = ChatAnthropic(model="claude-3-haiku-20240307", api_key=os.getenv("ANTHROPIC_API_KEY"))
```

**Target**:
```python
import requests

# Call router proxy endpoint
response = requests.post(
    'http://localhost:8080/api/router-proxy',
    json={
        'task': 'summarize',
        'input': prompt,
        'agent': 'gmail-auto-responder'
    },
    headers={'Authorization': f'Bearer {API_TOKEN}'}
)
```

**Requires**: Router proxy endpoint creation

---

## Router Proxy Endpoint Design

**New Endpoint**: `POST /api/router-proxy`

**Request**:
```json
{
  "task": "summarize" | "extract_structured" | "plan" | "code_edit" | "default",
  "input": "string",
  "agent": "string",
  "files": {} // optional
}
```

**Response**:
```json
{
  "success": true,
  "content": "string",
  "usage": {
    "provider": "string",
    "model": "string",
    "tokens_in": 0,
    "tokens_out": 0,
    "cost_estimate_usd": 0.0,
    "latency_ms": 0
  }
}
```

**Implementation**: `packages/api/src/router-proxy.ts`

---

## Testing Strategy

1. **Unit Tests**: Router proxy endpoint
2. **Integration Tests**: End-to-end router calls
3. **Budget Tests**: Verify budget enforcement
4. **Telemetry Tests**: Verify logging

---

## Migration Checklist

- [ ] Create router proxy endpoint (`/api/router-proxy`)
- [ ] Refactor `gemini-service.ts` to use router
- [ ] Refactor `ExplanationService.ts` to call backend API
- [ ] Refactor `gmail_auto_responder.py` to use router proxy
- [ ] Add tests for router proxy
- [ ] Verify budget enforcement works
- [ ] Verify telemetry logging works
- [ ] Remove direct API imports (cleanup)

---

## Rollback Plan

If refactoring causes issues:
1. Revert commits
2. Keep router proxy endpoint (useful for future)
3. Document bypasses as technical debt

---

## Related

- Analysis: `docs/ADVERSARIAL_ANALYSIS_ROUTER_BUDGET.md`
- Router: `worktrees/*/ops/router.ts` (multiple versions)
- Task: CG Task 4 (Factory-Floor Router Guard)
- Issue: https://github.com/A-iCan/AiCan_2.0/issues/525

