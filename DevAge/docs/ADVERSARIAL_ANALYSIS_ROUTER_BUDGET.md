# Adversarial Analysis: Factory-Floor Router Budget Enforcement

**Date**: 2025-11-13  
**Analyst**: CG (Adversarial Mode)  
**Scope**: Router budget enforcement, API bypass detection, test coverage

---

## EXECUTIVE SUMMARY

**CLAIM**: "Router enforces budget and all agent calls go through router"  
**VERDICT**: **PARTIALLY FALSE** - Router exists with budget logic, but **critical bypasses detected**.

### Critical Findings

| Category | Status | Evidence |
|----------|--------|----------|
| Router exists | ✅ TRUE | `ops/router.ts` (370 lines) |
| Budget tracking | ✅ TRUE | `BudgetTracker` class with monthly cap ($500) |
| Budget enforcement | ⚠️ PARTIAL | Check exists but bypassable |
| All calls routed | ❌ FALSE | **3+ direct API calls found** |
| Test coverage | ❌ FALSE | **0 test files found** |
| Telemetry logging | ✅ TRUE | `TelemetryLogger` class exists |

---

## DETAILED ANALYSIS

### 1. Router Implementation (KEEP)

**Location**: `ops/router.ts`

**Strengths**:
- ✅ Budget tracking via `BudgetTracker` class
- ✅ Monthly cap enforcement ($500 from `providers.yml`)
- ✅ Provider-specific budget limits (50% of monthly cap)
- ✅ Telemetry logging to `logs/usage.jsonl`
- ✅ Cost estimation with pricing tables
- ✅ Singleton pattern (`getRouter()`)

**Weaknesses**:
- ⚠️ Budget check happens **before** request, but no atomic lock
- ⚠️ Race condition: Multiple concurrent requests can exceed cap
- ⚠️ File-based tracking (`logs/monthly_spend.json`) - not thread-safe
- ⚠️ No distributed lock for multi-instance deployments

**Code Evidence**:
```typescript
// Line 248: Budget check
if (!this.budgetTracker.checkBudget(route.provider, costEstimate, this.config.billing.monthly_hard_cap_usd)) {
  throw new Error(`Budget exceeded...`);
}

// Line 304: Record spend AFTER request completes
this.budgetTracker.recordSpend(route.provider, actualCost);
```

**Vulnerability**: Time-of-check to time-of-use (TOCTOU) race condition.

---

### 2. API Bypass Detection (CRITICAL)

**CLAIM**: "All agent invocations go through router"  
**VERDICT**: **FALSE** - Direct API calls bypass router.

#### Bypass #1: `packages/api/src/gemini-service.ts`

**Evidence**:
```typescript
import { GoogleGenerativeAI, GenerativeModel } from '@google/generative-ai';

class GeminiService {
  private genAI: GoogleGenerativeAI | null = null;
  
  getClient(): GenerativeModel {
    if (!this.genAI) {
      this.genAI = new GoogleGenerativeAI(this.apiKey); // DIRECT CALL
    }
    return this.genAI.getGenerativeModel({ model: this.model });
  }
}
```

**Impact**: 
- ❌ Bypasses router budget tracking
- ❌ No cost logging
- ❌ No monthly cap enforcement
- ❌ Unmetered spend

**Usage**: Used by BSX API endpoints (likely `analyze`, `ev`, `score`)

#### Bypass #2: `frontend/src/services/ExplanationService.ts`

**Evidence**:
```typescript
import { GoogleGenerativeAI } from "@google/generative-ai";

// Direct API instantiation without router
const genAI = new GoogleGenerativeAI(apiKey);
```

**Impact**: Frontend makes direct API calls, bypassing all budget controls.

#### Bypass #3: `iaf/workflows/gmail_auto_responder.py`

**Evidence**:
```python
from langchain_anthropic import ChatAnthropic

llm_fast = ChatAnthropic(
    model="claude-3-haiku-20240307",
    api_key=os.getenv("ANTHROPIC_API_KEY"),  # DIRECT CALL
)
```

**Impact**: Python workflows bypass router entirely.

---

### 3. Budget Enforcement Logic (INTEGRATE)

**Current Logic** (`checkBudget` method, line 103):

```typescript
checkBudget(provider: string, costEstimate: number, monthlyCap: number): boolean {
  const currentSpend = this.monthlySpend.get(provider) || 0;
  const totalSpend = Object.values(Object.fromEntries(this.monthlySpend)).reduce((a, b) => a + b, 0);
  
  // Provider-specific: 50% of monthly cap
  if (currentSpend + costEstimate > monthlyCap * 0.5) {
    return false;
  }
  
  // Global cap
  if (totalSpend + costEstimate > monthlyCap) {
    return false;
  }
  
  return true;
}
```

**Issues**:
1. ⚠️ **Race condition**: Two requests can both pass check, then both record spend
2. ⚠️ **No atomicity**: File write (`saveSpend()`) not atomic
3. ⚠️ **No distributed lock**: Multi-instance deployments can exceed cap
4. ⚠️ **Estimate vs actual**: Uses estimate for check, records actual (can exceed)

**Recommendation**: Add distributed lock (Redis/DB) or use atomic file operations.

---

### 4. Test Coverage (OMIT → INTEGRATE)

**Current State**: **0 test files found**

**Required Tests**:
- [ ] Budget cap enforcement (single request)
- [ ] Budget cap enforcement (concurrent requests - race condition)
- [ ] Provider-specific budget limits
- [ ] Monthly reset logic
- [ ] Cost estimation accuracy
- [ ] Telemetry logging
- [ ] Router fallback logic
- [ ] Error handling (budget exceeded)

**Test File**: `ops/__tests__/router.spec.ts` (CREATE)

---

## KEEP / INTEGRATE / OMIT FRAMEWORK

### KEEP (Working as intended)

1. ✅ **Router architecture** - Singleton pattern, config-driven
2. ✅ **Budget tracking structure** - `BudgetTracker` class design
3. ✅ **Telemetry logging** - `TelemetryLogger` JSONL format
4. ✅ **Cost estimation** - Pricing tables for major providers
5. ✅ **Provider routing** - Prefer/fallback logic

### INTEGRATE (Fix and enhance)

1. 🔧 **Refactor bypasses** - Route all API calls through router:
   - `packages/api/src/gemini-service.ts` → Use router
   - `frontend/src/services/ExplanationService.ts` → Call backend API (not direct)
   - `iaf/workflows/gmail_auto_responder.py` → Add router proxy endpoint

2. 🔧 **Add distributed locking** - Prevent race conditions:
   - Use Redis/DB for atomic budget checks
   - Or use file locking (`flock`) for single-instance

3. 🔧 **Add test coverage** - Create `ops/__tests__/router.spec.ts`:
   - Budget enforcement tests
   - Concurrent request tests
   - Cost estimation tests
   - Error handling tests

4. 🔧 **Add monitoring** - Alert on budget thresholds:
   - 50%, 80%, 95% alerts (already in `providers.yml`)
   - Implement alerting mechanism

### OMIT (Remove or deprecate)

1. ❌ **Direct API calls** - Remove bypasses:
   - Refactor `GeminiService` to use router
   - Remove direct `GoogleGenerativeAI` imports from frontend
   - Add router proxy for Python workflows

2. ❌ **Unsafe file operations** - Replace with atomic writes:
   - Current: `fs.writeFileSync` (not atomic)
   - Replace: Atomic write pattern (`tmp` → `mv`)

---

## STATISTICAL VALIDATION

### Budget Enforcement Effectiveness

**Hypothesis**: Router prevents budget overruns  
**Test**: Simulate 100 concurrent requests at $0.10 each (total $10, cap $5)

**Expected**: 50 requests succeed, 50 fail  
**Actual**: **UNKNOWN** (no tests exist)

**Confidence**: **0%** (no empirical evidence)

### Bypass Impact Estimation

**Assumption**: 30% of API calls bypass router  
**Monthly cap**: $500  
**Potential overrun**: $150/month (30% of $500)

**Risk Level**: **HIGH** (unmetered spend)

---

## RECOMMENDATIONS

### P0 (Critical - Fix Immediately)

1. **Refactor bypasses** (3 files):
   - `packages/api/src/gemini-service.ts` → Use router
   - `frontend/src/services/ExplanationService.ts` → Remove direct calls
   - `iaf/workflows/gmail_auto_responder.py` → Add router proxy

2. **Add distributed locking**:
   - Redis-based budget lock
   - Or file locking for single-instance

3. **Add test coverage**:
   - Create `ops/__tests__/router.spec.ts`
   - Test concurrent requests
   - Test budget enforcement

### P1 (High Priority)

4. **Add monitoring/alerts**:
   - Implement alert thresholds (50%, 80%, 95%)
   - Dashboard for budget tracking

5. **Atomic file operations**:
   - Replace `fs.writeFileSync` with atomic write pattern

### P2 (Nice to Have)

6. **Cost estimation accuracy**:
   - Validate pricing tables against actual API costs
   - Add model-specific pricing

---

## VERIFICATION CHECKLIST

- [ ] All direct API calls removed
- [ ] Router used for all agent invocations
- [ ] Budget tests pass (concurrent requests)
- [ ] Distributed locking implemented
- [ ] Monitoring/alerts functional
- [ ] Telemetry logs verified
- [ ] Cost estimation validated

---

## RELATED

- Router: `ops/router.ts`
- Config: `ops/providers.yml`
- Task: CG Task 4 (Factory-Floor Router Guard)
- Issue: https://github.com/A-iCan/AiCan_2.0/issues/525

