# PHASE 1: Core Agent Engine Fix - Execution Plan
**Status**: READY FOR EXECUTION
**Owner**: CU2 (primary execution) + CC2 (code review + support)
**Timeline**: 1-2 days
**SOP**: v22.1 (Evidence-First, Reversible, Statistically Rigorous)
**Correlation**: phase-1-core-agent-fix-{timestamp}

---

## EXECUTIVE SUMMARY

**Goal**: Fix P0 critical bugs in core agent architecture, turn on AutonomousCodeImprover, unblock autonomous execution

**Scope**: 4 critical fixes + 1 activation task = 6-8 hours

**What This Enables**: PHASE 2 (ADSM gap-filling) + PHASE 3 (first experiment cycle)

---

## TASK BREAKDOWN: What Needs Fixing

### Task 1.1: Fix AutonomousCodeImprover Config Validation Math
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`
**Lines**: 117-119
**Severity**: 🔴 P0 CRITICAL

**Current Code**:
```python
self.min_quality_threshold = max(0.5, min(1.0, 0.7))      # BUG: Always 0.7
self.auto_fix_threshold = max(0.8, min(1.0, 0.9))         # BUG: Always 0.9
self.quality_regression_threshold = max(0.0, min(1.0, 0.95))  # BUG: Always 0.95
```

**Problem**: Math operations have hardcoded constants. `max(0.5, min(1.0, 0.7))` always equals 0.7, ignoring config parameters.

**Fix Required**:
```python
# Read from config, apply bounds, don't recalculate
self.min_quality_threshold = self.config.get("min_quality_threshold", 0.7)
self.min_quality_threshold = max(0.0, min(1.0, self.min_quality_threshold))  # Bounds only

self.auto_fix_threshold = self.config.get("auto_fix_threshold", 0.9)
self.auto_fix_threshold = max(0.0, min(1.0, self.auto_fix_threshold))

self.quality_regression_threshold = self.config.get("quality_regression_threshold", 0.95)
self.quality_regression_threshold = max(0.0, min(1.0, self.quality_regression_threshold))
```

**Validation**: After fix, verify these values are configurable (not hardcoded):
```python
# Test: Create agent with config override
agent = AutonomousCodeImprover(config={"min_quality_threshold": 0.5})
assert agent.min_quality_threshold == 0.5  # Must NOT be 0.7
```

**Effort**: 15 minutes

---

### Task 1.2: Fix Path Safety Validation
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`
**Lines**: 757-769
**Severity**: 🔴 P0 CRITICAL (Security)

**Current Code**:
```python
def _is_safe_path(self, file_path: str) -> bool:
    """Check if path is safe to analyze"""
    normalized_path = os.path.normpath(file_path)

    if ".." in normalized_path or normalized_path.startswith("/"):
        return False  # ❌ BUG: This check fails!

    # ❌ Problem: os.path.normpath() preserves leading "/", but relative ".." is also relative!
    # ❌ Example: "/home/user/file.py" fails check, but "../../etc/passwd" might pass
    return True
```

**Problem**:
1. Absolute path check only looks for leading "/" (Unix-specific, fails on Windows)
2. `..` traversal can be embedded in middle of path and still be allowed
3. Symlink traversal not prevented

**Fix Required**:
```python
def _is_safe_path(self, file_path: str) -> bool:
    """Check if path is safe to analyze"""
    try:
        # Resolve to absolute path
        abs_path = os.path.abspath(file_path)

        # Get canonical path (resolve symlinks)
        canonical_path = os.path.realpath(abs_path)

        # Get project root
        project_root = os.path.realpath(self.project_root or os.getcwd())

        # Check if canonical path is inside project root
        if not canonical_path.startswith(project_root):
            return False

        # Additional checks
        if ".." in abs_path or "~" in abs_path:
            return False

        return True
    except (OSError, ValueError):
        return False  # Error resolving path = unsafe
```

**Validation**: Test these cases:
```python
assert agent._is_safe_path("src/main.py") == True          # ✅ Relative, safe
assert agent._is_safe_path("../../../etc/passwd") == False  # ❌ Traversal
assert agent._is_safe_path("/etc/passwd") == False         # ❌ Absolute
assert agent._is_safe_path("src/../../../etc") == False    # ❌ Embedded traversal
assert agent._is_safe_path("src/symlink_to_etc") == False  # ❌ Symlink outside
```

**Effort**: 30 minutes

---

### Task 1.3: Fix Tu Agent Timeout
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`
**Lines**: 554 (approx)
**Severity**: 🔴 P0 CRITICAL

**Current Code**:
```python
async def _request_improvement_approval(self, task: str, timeout: float = 0.5) -> bool:
    """Request approval from Tu Agent"""
    # ❌ BUG: 0.5 second timeout means Tu Agent almost always times out!
    # ❌ Impact: ALL improvement requests are rejected

    try:
        result = await asyncio.wait_for(
            self.tu_agent.approve(task),
            timeout=timeout  # 0.5 seconds = guaranteed rejection
        )
        return result
    except asyncio.TimeoutError:
        return False  # Approval request timed out
```

**Problem**: 0.5 second timeout is unrealistic for:
- Network latency (100-500ms alone)
- Tu Agent processing (500ms-2s)
- Result = 100% rejection rate

**Fix Required**:
```python
async def _request_improvement_approval(self, task: str, timeout: float = None) -> bool:
    """Request approval from Tu Agent"""
    # Default timeout should be reasonable (5 seconds minimum)
    if timeout is None:
        timeout = self.config.get("tu_agent_timeout_seconds", 5.0)

    try:
        result = await asyncio.wait_for(
            self.tu_agent.approve(task),
            timeout=timeout
        )
        return result
    except asyncio.TimeoutError:
        logger.warning(f"Tu Agent approval timed out after {timeout}s")
        return False
```

**Validation**: Verify:
```python
agent = AutonomousCodeImprover(config={"tu_agent_timeout_seconds": 10.0})
assert agent._request_improvement_approval(...) can actually succeed
# (not automatically rejected after 0.5s)
```

**Effort**: 10 minutes

---

### Task 1.4: Fix Quality Regression Silent Failure
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`
**Lines**: 713-721
**Severity**: 🔴 P0 CRITICAL (Safety)

**Current Code**:
```python
async def _validate_improved_code(self, original: str, improved: str) -> bool:
    """Validate improved code doesn't regress"""
    try:
        # Check quality
        quality = await self._analyze_code_quality(improved)
        if quality < self.min_quality_threshold:
            return False

        # ❌ BUG: If ANY exception occurs, silently continue!
        # ❌ Impact: Bad code can ship without validation

        return True
    except Exception as e:
        logger.warning(f"Quality validation failed: {e}")
        return True  # ❌ WRONG! Returns True on exception!
```

**Problem**: If quality validation fails for ANY reason (timeout, network error, etc.), code is accepted as "valid". This bypasses all safety checks.

**Fix Required**:
```python
async def _validate_improved_code(self, original: str, improved: str) -> bool:
    """Validate improved code doesn't regress"""
    try:
        # Check syntax
        compile(improved, filename="<improved>", mode="exec")

        # Check for content loss
        if len(improved) < len(original) * 0.5:  # 50% content loss threshold
            logger.error("Improved code lost >50% of original content")
            return False

        # Check imports are valid
        original_imports = self._extract_imports(original)
        improved_imports = self._extract_imports(improved)
        # Verify no required imports removed

        # Check quality
        quality = await self._analyze_code_quality(improved)
        if quality < self.min_quality_threshold:
            logger.error(f"Quality regressed: {quality} < {self.min_quality_threshold}")
            return False

        # Check for regressions
        regression_detected = await self._detect_regression(original, improved)
        if regression_detected:
            logger.error("Regression detected in improved code")
            return False

        return True

    except SyntaxError as e:
        logger.error(f"Syntax error in improved code: {e}")
        return False
    except Exception as e:
        # ✅ FIXED: Re-raise on unexpected errors (don't hide them)
        logger.error(f"Quality validation failed unexpectedly: {e}")
        raise  # Force failure, don't silently accept bad code
```

**Validation**: Test both paths:
```python
# Test 1: Valid improvement
result = await agent._validate_improved_code(bad_code, good_code)
assert result == True

# Test 2: Invalid improvement (quality regression)
result = await agent._validate_improved_code(good_code, bad_code)
assert result == False

# Test 3: Exception on validation (must raise, not silently accept)
try:
    result = await agent._validate_improved_code(..., with_validation_error=True)
    assert False, "Should have raised exception"
except Exception:
    pass  # ✅ Correct: exception was raised, not hidden
```

**Effort**: 30 minutes

---

### Task 1.5: Find and Call `.start()` on AutonomousCodeImprover
**File**: Unknown (search required)
**Severity**: 🔴 P0 CRITICAL

**Current Status**: Agent is initialized but never activated. Metrics show `files_analyzed: 0`, `improvements_suggested: 0`.

**Investigation Required**:
```bash
# 1. Find where AutonomousCodeImprover is instantiated
grep -r "AutonomousCodeImprover(" /Users/nguythe/DevAge/aican --include="*.py"

# Expected results:
# - /aican/agents/autonomous_code_improver.py (class definition)
# - /aican/agents/tu_agent_supervisor.py (instantiation)
# - /main.py or similar (entry point)
```

**What You'll Find**:
```python
# In some supervisor/main file:
agent = AutonomousCodeImprover(config=config)
# ❌ MISSING: agent.start() or asyncio.run(agent.start())
```

**Fix Required**: After instantiation, activate the agent:
```python
agent = AutonomousCodeImprover(config=config)
# ✅ ADD THIS:
await agent.start()  # or asyncio.run(agent.start()) if not already in async context
```

**Validation**: After fix, verify agent is running:
```bash
# Check agent metrics
curl http://localhost:5000/api/agent/autonomous-code-improver/metrics
# Should show: files_analyzed > 0, improvements_suggested > 0
```

**Effort**: 1-2 hours (mostly finding the right location)

---

### Task 1.6: Fix Google Search Tool Fragility (TBD - Location Unknown)
**File**: Unknown (likely `/aican/tools/google_search.py` or similar)
**Severity**: 🔴 P0 CRITICAL

**Issue**: Search-dependent features fail with `FailedParseError`

**Investigation Required**:
```bash
# Find the Google Search tool
find /Users/nguythe/DevAge -name "*google*search*" -type f | head -10
grep -r "FailedParseError" /Users/nguythe/DevAge --include="*.py" | head -5
```

**Expected Issues**:
- HTML parsing fails on unexpected format
- No fallback for malformed responses
- Network timeouts crash the function
- Missing error handling for API failures

**Fix Pattern**:
```python
def search_google(query: str) -> List[SearchResult]:
    try:
        results = _do_search(query)
        return _parse_results(results)
    except FailedParseError as e:
        # ✅ ADD: Implement fallback parsing logic
        logger.warning(f"Primary parsing failed, trying fallback: {e}")
        return _parse_results_fallback(results)
    except requests.Timeout:
        logger.error(f"Search timeout for query: {query}")
        return []  # Return empty results, don't crash
    except Exception as e:
        logger.error(f"Unexpected search error: {e}")
        raise  # Let caller handle unknown errors
```

**Effort**: 1-2 hours (once location found)

---

## EXECUTION ROADMAP

### Day 1 (2-3 hours)
- [ ] Task 1.1: Config validation math fix (15 min)
- [ ] Task 1.2: Path safety fix (30 min)
- [ ] Task 1.3: Tu Agent timeout fix (10 min)
- [ ] Task 1.4: Quality regression fix (30 min)
- [ ] **PR 1 Commit**: Merge P0 bug fixes
- [ ] Review + Test: CC2 code review (30 min)

### Day 2 (4-6 hours)
- [ ] Task 1.5: Find and activate AutonomousCodeImprover (1-2 hours)
- [ ] Task 1.6: Fix Google Search tool (1-2 hours)
- [ ] **PR 2 Commit**: Merge agent activation + search fix
- [ ] Review + Test: CC2 code review (30 min)
- [ ] Validation: Verify agent is running (30 min)

---

## SUPPORT REQUIREMENTS FROM CC2

**What CU2 needs from me**:

1. **Code Review Access**
   - PR review turnaround: <30 minutes
   - Adversarial review: Test edge cases, verify fixes actually work
   - Approval authority: Yes, can approve PRs

2. **Task Coordination**
   - Slack/async comms via bus messages
   - Post progress updates to `bus_outbox.jsonl` after each PR
   - Escalate blockers immediately

3. **Testing Support**
   - Help write validation tests for fixes
   - Execution of integration tests (if CU2 can't run locally)
   - Verification of agent metrics after activation

4. **Documentation**
   - I will update code comments explaining fixes
   - You verify the fixes work correctly
   - Together we update README/docs

---

## WHAT I'LL PROVIDE TO CU2

1. **Detailed Fix Instructions** (this document)
2. **Test Cases** for each fix
3. **Code Review** within 30 minutes of PR
4. **Validation Scripts** to verify fixes work
5. **Next Phase Prep** (ADSM gap-filling task list)

---

## SUCCESS CRITERIA

After PHASE 1 is complete:
- ✅ All P0 bugs fixed and tested
- ✅ AutonomousCodeImprover is running (files_analyzed > 0)
- ✅ All 4 validation test suites passing
- ✅ No regressions in existing functionality
- ✅ Ready to proceed to PHASE 2 (ADSM gap-filling)

---

## ROLLBACK PLAN

If any fix causes regressions:
1. Revert the specific PR
2. Post analysis to bus explaining what went wrong
3. Restart fix task with additional validation
4. Never force a broken fix to main

---

## NEXT: PHASE 2 (After PHASE 1 Complete)

Once PHASE 1 is done, I'll provide PHASE 2 task list:
- ADSM hypothesis generation (LLM + code analysis)
- ADSM metric collection (real, not hardcoded)
- TuAgent approval integration
- Statistical significance testing
- Config file creation

**Estimated Timeline**: 3-5 days for PHASE 2

---

**Ready to execute?**

CU2: Reply with progress updates after each fix
CC2 (me): Provide code review + validation support

Let's fix this engine! 🚀

