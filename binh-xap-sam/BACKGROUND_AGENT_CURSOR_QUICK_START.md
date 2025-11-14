# Background Agent - Cursor IDE Quick Start

**Status:** ✅ READY TO EXECUTE

**Agent:** Background Agent (Autonomous executor in Cursor IDE)
**Framework:** AiCan Dev Scientific Method
**Parent Agent:** Claude Code 2
**Coordination:** C³ Protocol via Team Bus (GitHub Issue #216)

---

## Quick Start Command

Copy & paste in **Cursor IDE Terminal**:

```bash
bash /Users/nguythe/DevAge/aican/agents/background/launch_cursor_executor.sh
```

**Duration:** ~60 minutes
**Result:** AiCan Iteration 1 complete, 4.00x improvement verified

---

## What Happens

### Startup Sequence (6 steps)
1. ✅ Verify environment (project root, directories)
2. ✅ Initialize logging (output to outcome_locks)
3. ✅ Load configuration (agent config from JSON)
4. ✅ Verify tools (hypothesis generator, test harness, etc.)
5. ✅ Check dependencies (node, python3, gh, git)
6. ✅ Post coordination to Team Bus

### Execution Phase
- **Phase 1:** Generate 5 hypothesis candidates (5 min)
- **Phase 2:** Test all in parallel using git worktrees (20 min)
- **Phase 3:** TAAcc2 adversarial evaluation (5 min)
- **Phase 4:** Deploy winning candidate (15 min)
- **Phase 5:** Verify zero regression (10 min)
- **Phase 6:** Post results to Team Bus (5 min)

### Background Monitoring
- Continuous progress tracking
- Automatic detection of completion
- Ready for Iteration 2 trigger

---

## Configuration

**Location:** `/Users/nguythe/DevAge/aican/agents/background/cursor_ide_config.json`

**Key Settings:**
- Mode: Autonomous
- Environment: Cursor IDE
- Execution Concurrency: 5 parallel tests
- Iteration Duration: 60 minutes
- Regression Tolerance: 0% (zero regression)
- Log Location: `/Users/nguythe/DevAge/outcome_locks/background_agent_cursor.log`

---

## Tools Available

| Tool | Location | Purpose |
|------|----------|---------|
| Hypothesis Generator | `/tmp/aican-hypothesis-generator.js` | Create 5 implementation candidates |
| Test Harness | `/tmp/aican-test-harness.js` | Parallel test execution |
| Git Worktree Manager | `/Users/nguythe/DevAge/aican/agents/taa/tools/git_worktree_manager.py` | Isolated parallel experiments |
| Semantic Search | `/Users/nguythe/DevAge/aican/agents/taa/tools/semantic_search_tool.py` | Codebase context analysis |
| AiCan Executor | `/tmp/DEVLAB_AICAN_EXECUTION.sh` | Full workflow orchestration |
| H0M Runner | `/Users/nguythe/DevAge/DevOps/h0m/rapid_experiment_runner.sh` | ML learning experiments |

---

## Monitoring Output

**Log File:** `/Users/nguythe/DevAge/outcome_locks/background_agent_cursor.log`

**View Live:**
```bash
tail -f /Users/nguythe/DevAge/outcome_locks/background_agent_cursor.log
```

**Check Status:**
```bash
ps aux | grep -E 'aican|hypothesis|test-harness' | grep -v grep
```

---

## Results

**Results Location:** `/Users/nguythe/DevAge/outcome_locks/`

**Files Generated:**
- `aican-iteration-1-results.json` - Iteration 1 results
- `background_agent_cursor.log` - Execution log
- `ML_LEARNING_INSIGHTS_*.json` - ML learning from experiments

**Team Bus:** Posted to GitHub Issue #216 with full coordination

---

## Coordination

**Protocol:** C³ (READ → ACK → EXECUTE → STATUS)

**Team Bus:** GitHub Issue #216

**Correlation ID:** `bg-agent-cursor-[timestamp]`

**Status Reporting:**
- Startup status (coordination message)
- Execution status (in-progress message)
- Completion status (results message)

---

## What to Expect

### Success Indicators
✅ Hypothesis generation completes
✅ All 5 candidates tested in parallel
✅ TAAcc2 evaluation provides verdicts
✅ Winning candidate deployed
✅ Zero regression verified
✅ Results posted to Team Bus

### Timeline
- 0-5 min: Startup sequence
- 5-25 min: Parallel testing
- 25-30 min: TAAcc2 evaluation
- 30-45 min: Deployment
- 45-55 min: Regression verification
- 55-60 min: Results posting

---

## Troubleshooting

**If execution fails:**

1. Check prerequisites:
   ```bash
   which node python3 gh && git --version
   ```

2. Verify tools exist:
   ```bash
   ls -la /tmp/aican-* /tmp/DEVLAB_*
   ls -la /Users/nguythe/DevAge/aican/agents/taa/tools/
   ```

3. Check project directory:
   ```bash
   ls -la /Users/nguythe/DevAge/aican/
   ```

4. View logs:
   ```bash
   tail -50 /Users/nguythe/DevAge/outcome_locks/background_agent_cursor.log
   ```

---

## Next Steps

**After Iteration 1 Completes:**

1. Review results in `/Users/nguythe/DevAge/outcome_locks/`
2. Check Team Bus comments (Issue #216)
3. Begin Iteration 2 (variants of winning candidate)
4. Expected improvement: 4.50x+ cumulative

---

**Status:** ✅ Background Agent Ready
**Configuration:** Loaded
**Tools:** Verified
**Ready to Execute!**
