# PHASE 1: Quick Reference for CU2 Execution
**Status**: READY TO EXECUTE  
**Timeline**: 1-2 days (6-8 hours AutonomousCodeImprover + 1-2 hours DeploymentAgent)  
**Owner**: CU2 (execution) + CC2 (code review support)  
**Correlation**: cc2-cu2-phase1-execution-directive-20251030T103500Z

---

## TASK CHECKLIST

### PART A: AutonomousCodeImprover Fixes (6 P0 bugs)

#### Task 1.1: Fix Config Validation Math (15 min)
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`  
**Lines**: 117-119

**Current (WRONG)**:
```python
self.min_quality_threshold = max(0.5, min(1.0, 0.7))      # BUG: Always 0.7
self.auto_fix_threshold = max(0.8, min(1.0, 0.9))         # BUG: Always 0.9
self.quality_regression_threshold = max(0.0, min(1.0, 0.95))  # BUG: Always 0.95
```

**Fix (CORRECT)**:
```python
# Read from config, apply bounds, don't recalculate
self.min_quality_threshold = self.config.get("min_quality_threshold", 0.7)
self.min_quality_threshold = max(0.0, min(1.0, self.min_quality_threshold))

self.auto_fix_threshold = self.config.get("auto_fix_threshold", 0.9)
self.auto_fix_threshold = max(0.0, min(1.0, self.auto_fix_threshold))

self.quality_regression_threshold = self.config.get("quality_regression_threshold", 0.95)
self.quality_regression_threshold = max(0.0, min(1.0, self.quality_regression_threshold))
```

**Test**: Verify values are configurable by passing config override

---

#### Task 1.2: Fix Path Safety Validation (30 min)
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`  
**Lines**: 757-769 (method `_is_safe_path`)

**Current (WRONG)**:
```python
def _is_safe_path(self, file_path: str) -> bool:
    normalized_path = os.path.normpath(file_path)
    if ".." in normalized_path or normalized_path.startswith("/"):
        return False  # ❌ Incomplete check
    return True  # ❌ No symlink prevention
```

**Fix (CORRECT)**:
```python
def _is_safe_path(self, file_path: str) -> bool:
    try:
        # Resolve to absolute path (handles .. and ~)
        abs_path = os.path.abspath(file_path)
        
        # Resolve symlinks
        canonical_path = os.path.realpath(abs_path)
        
        # Get project root
        project_root = os.path.realpath(self.project_root or os.getcwd())
        
        # Must be inside project root
        if not canonical_path.startswith(project_root):
            return False
        
        # Additional checks
        if ".." in abs_path or "~" in abs_path:
            return False
            
        return True
    except (OSError, ValueError):
        return False  # Error = unsafe
```

**Test Cases**:
- `_is_safe_path("src/main.py")` → True
- `_is_safe_path("../../../etc/passwd")` → False
- `_is_safe_path("/etc/passwd")` → False
- `_is_safe_path("src/../../../etc")` → False

---

#### Task 1.3: Fix Tu Agent Timeout (10 min)
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`  
**Line**: 554 (method `_request_improvement_approval`)

**Current (WRONG)**:
```python
async def _request_improvement_approval(self, task: str, timeout: float = 0.5) -> bool:
    # ❌ 0.5 second timeout = guaranteed rejection
```

**Fix (CORRECT)**:
```python
async def _request_improvement_approval(self, task: str, timeout: float = None) -> bool:
    # Default timeout should be realistic (5+ seconds)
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

**Test**: Verify approval requests complete without timeout

---

#### Task 1.4: Fix Quality Regression Silent Failure (30 min)
**File**: `/Users/nguythe/DevAge/aican/agents/autonomous_code_improver.py`  
**Lines**: 713-721 (method `_validate_improved_code`)

**Current (WRONG)**:
```python
async def _validate_improved_code(self, original: str, improved: str) -> bool:
    try:
        quality = await self._analyze_code_quality(improved)
        if quality < self.min_quality_threshold:
            return False
        return True
    except Exception as e:
        logger.warning(f"Quality validation failed: {e}")
        return True  # ❌ WRONG: Accepts bad code on exception!
```

**Fix (CORRECT)**:
```python
async def _validate_improved_code(self, original: str, improved: str) -> bool:
    try:
        # Syntax check
        compile(improved, filename="<improved>", mode="exec")
        
        # Content loss check
        if len(improved) < len(original) * 0.5:
            logger.error("Improved code lost >50% of original")
            return False
        
        # Quality check
        quality = await self._analyze_code_quality(improved)
        if quality < self.min_quality_threshold:
            logger.error(f"Quality regressed: {quality} < {self.min_quality_threshold}")
            return False
        
        # Regression detection
        regression = await self._detect_regression(original, improved)
        if regression:
            logger.error("Regression detected in improved code")
            return False
        
        return True
        
    except SyntaxError as e:
        logger.error(f"Syntax error in improved code: {e}")
        return False
    except Exception as e:
        # ✅ FIXED: Re-raise on unexpected errors (don't hide them)
        logger.error(f"Quality validation failed unexpectedly: {e}")
        raise  # Force failure, don't silently accept
```

**Test Cases**:
- Valid improvement → returns True
- Quality regression → returns False
- Unexpected exception → raises (doesn't hide)

---

#### Task 1.5: Find and Activate AutonomousCodeImprover (1-2 hours)
**Investigation**:
```bash
# Find where it's instantiated
grep -r "AutonomousCodeImprover(" /Users/nguythe/DevAge/aican --include="*.py"

# Expected results
# /aican/agents/tu_agent_supervisor.py (likely)
# /main.py or similar (entry point)
```

**What You'll Find**: Agent is instantiated but `.start()` is never called

**Fix**: Add this after instantiation:
```python
agent = AutonomousCodeImprover(tu_agent=tu_agent)
# ✅ ADD THIS:
await agent.start(paths=["/Users/nguythe/DevAge/projects/AiCan_Read/"])
```

**Test**: Verify metrics increase:
```bash
# Check agent status
curl http://localhost:5000/api/agent/autonomous-code-improver/metrics
# Should show: files_analyzed > 0, improvements_suggested > 0
```

---

#### Task 1.6: Fix Google Search Tool Fragility (1-2 hours)
**Investigation**:
```bash
# Find the tool
find /Users/nguythe/DevAge -name "*google*search*" -type f | head -10

# Find the error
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

**Test**: Verify search doesn't crash on malformed responses

---

### PART B: DeploymentAgent Fixes (2 P0 bugs)

#### Task 2.1: Fix Hardcoded Paths (1-2 hours)
**File**: `/Users/nguythe/DevAge/aican/agents/deployment_agent.py`  
**Lines**: 73-74

**Current (WRONG)**:
```python
self.config_path = config_path or "/Users/nguythe/AiCan_2.0/config/deployment_config.json"
self.log_path = "/Users/nguythe/AiCan_2.0/logs/deployment/"
```

**Fix (CORRECT)**:
```python
self.config_path = config_path or os.getenv(
    "DEPLOYMENT_CONFIG_PATH",
    "/Users/nguythe/DevAge/aican/config/deployment_config.json"
)
self.log_path = os.getenv(
    "DEPLOYMENT_LOG_PATH",
    "/Users/nguythe/DevAge/logs/deployment/"
)
```

**Test**: Verify paths are configurable via environment variables

---

#### Task 2.2: Integrate with ADSM outcome_locks (1-2 hours)
**Add**: outcome_lock recording after each deployment

```python
async def _notify_outcome_lock(self, result: DeploymentResult, decision: str):
    """Record deployment decision in outcome_locks"""
    outcome = {
        "hypothesis_id": result.deployment_id,
        "deployment_status": result.status,
        "decision": decision,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "logs": result.logs,
        "rollback_plan": result.rollback_plan,
    }
    
    # Save to outcome_locks directory
    outcome_file = Path(self.base_dir) / "outcome_locks" / f"{result.deployment_id}.json"
    outcome_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(outcome_file, "w") as f:
        json.dump(outcome, f, indent=2)
```

**Test**: Verify outcome_locks are created for each deployment

---

## EXECUTION WORKFLOW

### Daily Standup
- Post to bus when starting each task
- Post commit hash + test results when complete
- CC2 provides code review <30 min turnaround
- Don't merge until CC2 approves

### Bus Message Format
```json
{
  "from": "CU2",
  "to": ["CC2", "ALL"],
  "type": "STATUS",
  "action": "phase_1_task_complete",
  "correlation_id": "cc2-cu2-phase1-execution-directive-20251030T103500Z",
  "body": {
    "task": "1.1 - Config validation math",
    "status": "COMPLETE",
    "commit": "abc123def456",
    "test_results": "All test cases passing",
    "ready_for_review": true
  }
}
```

### Blocker Protocol
If stuck:
```json
{
  "from": "CU2",
  "to": ["CC2"],
  "type": "URGENT",
  "action": "blocked",
  "body": {
    "task": "1.5 - Find AutonomousCodeImprover instantiation",
    "issue": "Cannot find where agent is created",
    "search_attempted": ["grep -r 'AutonomousCodeImprover('", "..."],
    "need_help": "Find instantiation point"
  }
}
```

---

## SUCCESS CRITERIA

After completing all 8 tasks:
- ✅ All 6 AutonomousCodeImprover bugs fixed
- ✅ AutonomousCodeImprover is running (files_analyzed > 0)
- ✅ DeploymentAgent paths configurable + outcome_locks integrated
- ✅ All test cases passing
- ✅ No regressions in existing functionality
- ✅ Ready to proceed to PHASE 2

---

## NEXT: PHASE 2

Once PHASE 1 complete:
- CC2 will launch PHASE 2 (fill ADSM gaps)
- Real hypothesis generation (not hardcoded)
- Real metric collection
- TuAgent approval integration
- Statistical testing

**Timeline**: 3-5 days after PHASE 1

---

**Ready to execute?**  
CU2, reply on bus when T1-T3 are complete and you're ready to start PHASE 1 Task 1.1.

This is the path to a working ADSM framework. Let's build it right! 🚀
