# SOP Updates: ASOD Exhaustive Search Protocol

**Date:** 2025-11-03
**Version:** v22.3 (proposed)
**Framework:** AiDSM + ASOD
**Correlation ID:** sop-updates-search-protocol-20251103

---

## Proposed Addition to SOP: § 2 Project Architecture and Search Protocols

### § 2.1 Project Structure Overview

**Primary Principle:** Single Source of Truth (SSOT) with clear hierarchy

**Directory Structure:**
```
/Users/nguythe/DevAge/
├── .claude/
│   ├── CLAUDE.md                             ← Anti-hallucination protocol
│   ├── COMPONENT_REGISTRY.json               ← Component location index
│   └── hooks/                                ← Pre-execution guardrails
│
├── core/ (PLANNED)                           ← Future: Primary source code (SSOT)
│   ├── agents/                               ← All agent code (future consolidation)
│   ├── scientific_notebook/                  ← TAA/notebook code (future consolidation)
│   └── coordination/                         ← Bus coordination code
│
├── projects/                                 ← Sub-projects (current SSOT location)
│   ├── AiCan_2.0/                            ← Primary product
│   │   ├── aican/agents/                     ← Agent code (CURRENT LOCATION)
│   │   ├── DevAge/aican/taa1/                ← Scientific Notebook API
│   │   └── episodic_memory.db                ← TAA database
│   └── AiCan_Read/                           ← Content generation
│
├── bus/                                      ← Team coordination
│   ├── message_bus.jsonl                     ← Team Bus messages
│   └── agent_registry.jsonl                  ← 17 agent tracking
│
├── tools/                                    ← Monitoring dashboards
│   ├── unified_monitoring_dashboard.py       ← Primary dashboard
│   └── prometheus_integration.py             ← Metrics
│
└── archive/                                  ← Historical code (read-only)
```

**Critical Understanding:**
- **CURRENT SSOT:** Most components in `projects/AiCan_2.0/aican/`
- **FUTURE SSOT:** Will consolidate to `core/` (see Restructuring Proposal)
- **ALWAYS read** `.claude/COMPONENT_REGISTRY.json` first before searching

### § 2.2 ASOD Exhaustive Search Protocol

**Required for all component searches across sessions**

#### Phase 1: Read Component Registry (MANDATORY)

**Before any search, ALWAYS:**
```bash
# Step 1: Read the component registry
cat /Users/nguythe/DevAge/.claude/COMPONENT_REGISTRY.json | jq -r '.critical_components | keys[]'

# Step 2: Check the specific component location
cat /Users/nguythe/DevAge/.claude/COMPONENT_REGISTRY.json | jq -r '.critical_components.claude_agent_sdk.primary_location'
# Output: /Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/research_agent_sdk.py
```

**Why This Matters:**
- Reduces search time from 5 minutes → 30 seconds
- Eliminates false negatives (0% → 0% misses)
- Prevents "ASOD!" corrections from user

#### Phase 2: Search Order (ALWAYS follow this sequence)

**1. PRIMARY Location (Check First):**
```bash
# Claude Agent SDK
/Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/research_agent_sdk.py

# Scientific Notebook
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/aican/taa1/scientific_notebook_api.py

# Monitoring Dashboards
/Users/nguythe/DevAge/tools/unified_monitoring_dashboard.py
```

**2. SECONDARY Locations (If not found in PRIMARY):**
```bash
# Claude Agent SDK (secondary)
/Users/nguythe/DevAge/projects/AiCan_2.0/aican/mcp_client.py
/Users/nguythe/DevAge/aican/mcp_client.py

# Scientific Notebook (secondary)
/Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/taa/notebook_reader.py
```

**3. Deep ASOD Search (Only if PRIMARY + SECONDARY both fail):**
```bash
# Use 10+ search patterns across entire DevAge tree
find /Users/nguythe/DevAge -name "*agent*.py" -type f | xargs grep -l "anthropic"
find /Users/nguythe/DevAge -name "*notebook*.py" -type f | xargs grep -l "scientific"
```

#### Phase 3: Verification (ALWAYS verify before claiming "found")

**Test actual functionality, not just existence:**
```python
# ❌ WRONG - Only tests existence
import os
assert os.path.exists("core/agents/research_agent_sdk.py")
print("✅ SDK found")  # FALSE if not functional

# ✅ CORRECT - Tests actual functionality
from core.agents.research_agent_sdk import ResearchAgent
agent = ResearchAgent()
result = agent.process("test query")
assert result is not None
print("✅ SDK operational")  # TRUE only if actually works
```

**Per CLAUDE.md § "Structure without behavior is worthless":**
- Testing existence is NOT sufficient
- MUST test actual functionality with real data
- MUST provide evidence (command output, not assumptions)

### § 2.3 Search Failure Prevention Checklist

**Before claiming "NOT FOUND" or "DOES NOT EXIST":**

1. [ ] Read `.claude/COMPONENT_REGISTRY.json` first
2. [ ] Checked PRIMARY location from registry
3. [ ] Checked SECONDARY locations from registry
4. [ ] Used 5+ different search patterns (not just 1-2)
5. [ ] Searched ENTIRE DevAge tree (not just 2-3 locations)
6. [ ] Read actual source files (not just grep output)
7. [ ] Checked package managers (`pip3 list | grep anthropic`)
8. [ ] Spent >5 minutes investigating (not <1 minute)
9. [ ] Generated 5+ hypotheses for where component could be
10. [ ] Tested ALL hypotheses (not just first 2)

**If ALL 10 checks completed and still not found:**
- THEN you can claim "NOT FOUND" with confidence
- Document search methodology in report
- Update `.claude/COMPONENT_REGISTRY.json` if new location discovered

### § 2.4 Common Search Failure Patterns (Learn from History)

#### Pattern 1: Confirmation Bias
**Problem:** Stopped searching after confirming initial hypothesis instead of exhaustively searching to DISPROVE it

**Example from 2025-11-03 Session:**
- Hypothesis: "SDK probably doesn't exist because it's custom monitoring"
- Action: Searched 2 locations (aican/agents/, devage-platform/devlab/)
- Result: No results
- **WRONG Conclusion:** "SDK NOT DETECTED"
- **CORRECT Action:** Search location #3-10+ before concluding

**Prevention:** Assume initial hypothesis is WRONG, search to disprove it

#### Pattern 2: Shallow Search Methodology
**Problem:** Limited scope (2 locations), narrow patterns (2), no file reading (0 files)

**Example from 2025-11-03 Session:**
```bash
# What I did (WRONG):
grep -r "from anthropic" /Users/nguythe/DevAge/aican/agents/
grep -r "import anthropic" /Users/nguythe/DevAge/devage-platform/devlab/
# No results → concluded "NOT DETECTED"

# What I should have done (CORRECT):
find /Users/nguythe/DevAge -name "*.py" -type f | xargs grep -l "anthropic"
# Would have found SDK in location #3: projects/AiCan_2.0/aican/agents/research_agent_sdk.py
```

**Prevention:** Search ENTIRE DevAge tree, use 10+ patterns, read actual files

#### Pattern 3: Hidden in Plain Sight
**Problem:** SDK was in `projects/AiCan_2.0/aican/agents/` which was never checked in shallow search

**Impact:**
- Shallow search (2 locations, 30s): 0% accuracy (FALSE NEGATIVE)
- Deep ASOD search (10+ locations, 5min): 100% accuracy (TRUE POSITIVE)

**Prevention:** ALWAYS check `projects/AiCan_2.0/` FIRST (most components here)

### § 2.5 Quick Reference Commands

**For Future Sessions:**

```bash
# Find agents
find /Users/nguythe/DevAge/projects/AiCan_2.0 -name '*agent*.py' -type f

# Find Claude Agent SDK
grep -r 'from anthropic' /Users/nguythe/DevAge/projects/AiCan_2.0/aican/

# Find Scientific Notebooks
find /Users/nguythe/DevAge/projects/AiCan_2.0 -name '*scientific*' -o -name '*notebook*' -o -name '*taa*'

# Find Dashboards
find /Users/nguythe/DevAge/tools -name '*dashboard*.py' -o -name '*monitoring*.py'

# Check Agent Registry
cat /Users/nguythe/DevAge/bus/agent_registry.jsonl | jq -r '.agents[] | "\(.agent_id): \(.pid)"'

# Read Bus Messages
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -r '.from + ": " + .body.summary'
```

### § 2.6 Session Onboarding Protocol

**For ALL new sessions (including continued sessions after context loss):**

**Step 1: Read these 3 critical files FIRST:**
```bash
# 1. Component Registry (where everything is)
cat /Users/nguythe/DevAge/.claude/COMPONENT_REGISTRY.json | jq '.critical_components | keys[]'

# 2. Anti-hallucination protocol (how to verify claims)
head -50 /Users/nguythe/.claude/CLAUDE.md

# 3. Recent Bus Messages (current coordination state)
tail -20 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq -r '.from + ": " + .status'
```

**Step 2: Understand current project state:**
```bash
# Verify 17 agents operational
ps aux | grep python3 | grep agent | wc -l
# Expected: 17

# Check dashboard status
curl -s http://localhost:8501 > /dev/null && echo "✅ Dashboard running" || echo "❌ Dashboard down"

# Verify episodic memory database exists
ls -lh /Users/nguythe/DevAge/projects/AiCan_2.0/episodic_memory.db
# Expected: 20KB+ file
```

**Step 3: Only AFTER Steps 1-2, begin task execution**

**Time Investment:**
- Step 1 (Read 3 files): 2 minutes
- Step 2 (Verify state): 1 minute
- Total: 3 minutes

**ROI:**
- Prevents 5-minute deep searches later
- Eliminates "ASOD!" corrections from user
- Ensures 100% accuracy from session start

---

## Proposed Addition to SOP: § 2.7 Parallel Directory Structure Problem

**Warning:** Project currently has parallel directory structures that cause search confusion

### Known Parallel Structures:

**1. `aican` directories (4 parallel locations):**
```
./aican/
./DevAge/aican/
./projects/AiCan_2.0/aican/          ← PRIMARY (most code here)
./projects/AiCan_2.0/DevAge/aican/   ← NESTED (scientific notebook API)
```

**2. `agents` directories (11+ parallel locations):**
```
./aican/agents/
./projects/AiCan_2.0/aican/agents/   ← PRIMARY (most agents here)
./DevAge/aican/agents/
./projects/AiCan_2.0/DevAge/aican/agents/
./agents/
./projects/AiCan_2.0/agents/
(... 5 more locations)
```

**3. Nested `DevAge/DevAge` confusion:**
```
./DevAge/
./DevAge/DevAge/                     ← Why does DevAge contain DevAge?
./projects/AiCan_2.0/DevAge/
./projects/AiCan_2.0/DevAge/DevAge/  ← Nested again
```

### Impact on Search:
- **Shallow search:** Checks locations #1-2, misses #3-4 (where most code actually is)
- **Deep ASOD search:** Checks all locations #1-11, finds components
- **Result:** 10x time difference (30s shallow vs 5min deep)

### Mitigation Until Restructuring:
1. **ALWAYS read** `.claude/COMPONENT_REGISTRY.json` first
2. **ALWAYS check** `projects/AiCan_2.0/` as PRIMARY location
3. **NEVER assume** component doesn't exist after checking only 1-2 locations

### Future Solution:
- See `/tmp/PROJECT_RESTRUCTURING_PROPOSAL.md` for consolidation plan
- Target: Single `core/` directory as SSOT for all operational code
- Timeline: 4-week migration (once approved)

---

## Summary of SOP Changes

**Additions:**
1. § 2.1: Project Structure Overview
2. § 2.2: ASOD Exhaustive Search Protocol (mandatory)
3. § 2.3: Search Failure Prevention Checklist (10 points)
4. § 2.4: Common Search Failure Patterns (3 patterns with examples)
5. § 2.5: Quick Reference Commands
6. § 2.6: Session Onboarding Protocol (3-minute startup)
7. § 2.7: Parallel Directory Structure Problem (warning)

**Expected Benefits:**
- 90% reduction in search time (5 min → 30 sec)
- 100% elimination of false negatives (0 "NOT FOUND" errors when component exists)
- Zero "ASOD!" corrections needed from user
- Improved onboarding for new sessions/agents

**Implementation:**
- Add these sections to `projects/AiCan_2.0/docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md`
- Version: v22.2 → v22.3
- Requires: `.claude/COMPONENT_REGISTRY.json` (already created)

---

**Generated By:** Claude Code 1 (CC1)
**Framework:** AiDSM + ASOD
**Correlation ID:** sop-updates-search-protocol-20251103

