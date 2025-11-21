# Factory-Floor v2: Critical Analysis & Corrections

**Date:** 2025-11-10T10:30:00Z  
**Analyst:** Cursor User 2 (Adversarial/Devil's Advocate/Scientific/Programmer Mode)

## Executive Summary

Factory-Floor v2 has **sound architecture** but **critical implementation gaps** that render it non-functional. The routing layer is a stub, budget enforcement is missing, and QA enforcer has false-positive risks.

## Critical Issues Found

### 1. Router.ts is Non-Functional (P0)

**Claim:** "Routes requests with cost governance and telemetry"  
**Reality:** `pickRoute()` returns hardcoded values, doesn't read `providers.yml`

**Evidence:**
```typescript
function pickRoute(task: Task) {
  // stub: read providers.yml; choose first available prefer list with budget headroom.
  return { provider: (task === "code_edit" ? "claude_code" : "vertex_gemini"), model: undefined };
}
```

**Impact:** Router doesn't actually route. All requests go to hardcoded providers.

**Fix Required:**
- Implement YAML parsing (`js-yaml` or `yaml`)
- Implement route selection logic from `providers.yml`
- Add budget checking before route selection
- Add telemetry logging

### 2. Budget Enforcement Missing (P0)

**Claim:** "Budget enforcement (soft alerts + hard limits)"  
**Reality:** No budget tracking, no enforcement, no alerts

**Evidence:**
- `providers.yml` defines budgets but router doesn't check them
- No monthly spend tracking
- No alert mechanism
- No hard limit enforcement

**Impact:** Unlimited spending possible. Monthly cap of $500 is ignored.

**Fix Required:**
- Implement spend tracking (file-based or DB)
- Check budget before each request
- Implement alert thresholds
- Hard fail on budget exhaustion

### 3. Telemetry Missing (P1)

**Claim:** "Usage telemetry (tokens, cost, latency)"  
**Reality:** No logging implementation

**Evidence:**
- Router has no logging calls
- No telemetry file creation
- No cost estimation in actual API calls

**Impact:** No cost forensics possible. Cannot track spending.

**Fix Required:**
- Implement JSONL logging
- Log all API calls with metadata
- Calculate actual costs from API responses
- Create telemetry schema

### 4. QA Enforcer False Positives (P1)

**Claim:** "Bans broad exceptions"  
**Reality:** Regex `catch\s*\(e\)` matches legitimate specific catches

**Evidence:**
```bash
! grep -RInE 'except Exception:|catch\s*\(e\)\s*\{'
```

**Problems:**
- `catch (e)` matches `catch (Error e)` (specific, legitimate)
- `catch (e)` matches `catch (e: TypeError)` (TypeScript, specific)
- No AST parsing to distinguish broad vs specific

**Impact:** Will block legitimate code. 81 existing patterns found in codebase.

**Fix Required:**
- Use AST parser (eslint-plugin, pylint) instead of grep
- Distinguish broad `catch (e)` from specific `catch (TypeError e)`
- Whitelist existing violations for gradual migration

### 5. Missing Dependencies (P1)

**Claim:** Router uses `@google/generative-ai` and `@anthropic-ai/sdk`  
**Reality:** Not verified in package.json

**Evidence:**
- Root package.json has no dependencies
- Router imports packages that may not exist
- No dependency installation step

**Impact:** Router will fail at runtime with module not found errors.

**Fix Required:**
- Verify dependencies exist
- Add to package.json
- Document installation steps

### 6. Worktrees Empty (P2)

**Claim:** "Parallel development lanes ready"  
**Reality:** Only README files, no code structure

**Evidence:**
- Worktrees contain only README.md
- No package.json, no src/, no tests/
- No actual module scaffolding

**Impact:** Agents have no starting point. Need to scaffold from scratch.

**Fix Required:**
- Create package structure per worktree
- Add package.json with dependencies
- Create src/ and tests/ directories
- Add basic module skeleton

## What to KEEP

✅ **Architecture:** Provider routing concept is sound  
✅ **CLAUDE.md:** Good structure, clear rules  
✅ **Worktree Strategy:** Parallel lanes are correct approach  
✅ **Cost Governance Concept:** Budgets and telemetry are right idea

## What to INTEGRATE (with fixes)

1. **Router Implementation:**
   - Add YAML parsing
   - Implement actual route selection
   - Add budget checking
   - Add telemetry logging

2. **Budget System:**
   - File-based spend tracking
   - Monthly reset logic
   - Alert thresholds
   - Hard limit enforcement

3. **QA Enforcer:**
   - Use AST-based detection
   - Distinguish broad vs specific exceptions
   - Gradual migration for existing violations

## What to OMIT (or defer)

1. **CLI Routing (for now):**
   - Claude Code CLI integration is complex
   - Defer to Phase 2, focus on API routing first

2. **Advanced Telemetry:**
   - Start with simple JSONL logging
   - Defer metrics aggregation to Phase 2

3. **Multi-Provider Fallback:**
   - Start with single provider per route
   - Add fallback logic in Phase 2

## Recommended Fixes (Priority Order)

### P0 (Blocking)
1. Implement YAML parsing in router.ts
2. Implement budget checking before requests
3. Add telemetry logging
4. Verify/fix dependencies

### P1 (High Priority)
5. Fix QA enforcer to use AST parsing
6. Create worktree scaffolding (package.json, src/, tests/)
7. Add budget tracking file system

### P2 (Nice to Have)
8. Add CLI routing (Claude Code, Gemini CLI)
9. Add metrics aggregation
10. Add multi-provider fallback

---

**Next Action:** Implement P0 fixes to make router functional.

