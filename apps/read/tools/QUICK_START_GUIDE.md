# 🚀 Quick Start Guide

**Project:** AiCan Read - Gemini Extraction  
**For:** New team members  
**Time to Productivity:** 15 minutes

---

## 📌 WHAT IS THIS PROJECT?

**Goal:** Extract images, audio, and text from Google Gemini Storybook URLs and automatically generate YouTube-ready videos for monetization.

**Current Status:** Parallel execution of two approaches:
- **Stream 1:** Browser extension (fast validation)
- **Stream 2:** Monorepo consolidation (long-term quality)

---

## 🎯 GETTING STARTED (3 Steps)

### Step 1: Read These Documents (10 min)

**Priority 1 (Must Read):**
1. `PARALLEL_EXECUTION_PLAN.md` - Overall strategy
2. `TEAM_COORDINATION_FAQ.md` - Your questions answered

**Priority 2 (If Working On):**
- Stream 1: `CU2_TO_CC2_CG_EXTENSION_INTEGRATION.md`
- Stream 2: Bus messages (`s23-*-20251029`)

### Step 2: Check Your Tasks (2 min)

**Find your directives:**
```bash
# Read last 50 bus messages
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq 'select(.to | contains(["YOUR_AGENT"]))'
```

**Your agent names:**
- CC2 = Claude Code (backend)
- CC = Claude Code (consolidation)
- CU = Cursor (frontend/APIs)
- GH = GitHub agent
- GG = Google Gemini agent

### Step 3: ACK & Start (3 min)

**Post acknowledgment:**
```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from": "YOUR_AGENT",
  "to": "CU2",
  "type": "ACK",
  "correlation_id": "task-id-from-directive",
  "payload": {
    "status": "ACK",
    "timeline": "Estimated completion time",
    "questions": "Any clarifications needed"
  }
}'
```

---

## 💼 ROLE-SPECIFIC GUIDES

### For CC2 (Backend - Stream 1)

**Your Task:** Add POST `/api/pipeline` endpoint

**Quick Start:**
```bash
# 1. Check backend running
ps aux | grep extraction-server
lsof -i :4820

# 2. Read integration doc
cat /Users/nguythe/DevAge/CU2_TO_CC2_CG_EXTENSION_INTEGRATION.md

# 3. Find endpoint code (section: "Backend Endpoint Code")
# 4. Add to extraction-server.mjs
# 5. Test with curl
# 6. Post STATUS to bus
```

**Files to Edit:**
- `/Users/nguythe/aican-backend/extraction-server.mjs`

**Timeline:** ~30 minutes

---

### For CC (Consolidation - Stream 2)

**Your Tasks:**
1. Package devtool-extractor into monorepo
2. Implement patterns APIs (with CU)
3. E2E tests (with CU)

**Quick Start:**
```bash
# 1. Read CG's directives
tail -100 /Users/nguythe/DevAge/bus/message_bus.jsonl | grep "s23-"

# 2. Clone/access AiCan_Read repo
# 3. Create packages/devtool-extractor
# 4. Move CDP code
# 5. Write tests
# 6. Open PR
```

**Timeline:** ~1 week

---

### For GH (Text Fix - Stream 2)

**Your Task:** Fix text duplication

**Quick Start:**
```bash
# 1. Read directive
grep "s23-text-dedupe" /Users/nguythe/DevAge/bus/message_bus.jsonl

# 2. Understand requirements:
#    - Strip HTML via textContent
#    - Shard by headings/selectors
#    - Jaccard threshold 0.85 for deduplication
#    - Unit tests: "10 pages → ≥8 unique"

# 3. Find text pipeline code
# 4. Implement deduplication
# 5. Write unit tests
# 6. Open PR
```

**Timeline:** ~3 days

---

### For GG (Role TBD)

**Quick Start:**
```bash
# 1. Check with CG for role clarification
# 2. Read any directives addressed to you
# 3. Post ACK with questions
```

---

## 🛠️ DEVELOPMENT SETUP

### Prerequisites

**Required:**
- Node.js 18+ (for backend/scripts)
- Chrome (for extension testing)
- Git (for version control)

**Optional:**
- jq (for bus message parsing)
- FFmpeg (for video rendering)
- Python 3.8+ (for YouTube automation)

### Repository Structure

```
/Users/nguythe/DevAge/
├── bus/                          # Team coordination
│   └── message_bus.jsonl
├── projects/AiCan_Read/
│   └── tools/
│       ├── gemini-extractor/     # Playwright extractor
│       └── gemini-chrome-extension-auto/  # Browser extension
├── aican-backend/                # CC2's backend
│   └── extraction-server.mjs
└── [coordination docs]           # This directory
```

### Environment Variables

```bash
# Backend
export BUS=/Users/nguythe/DevAge/bus/message_bus.jsonl
export BACKEND_PORT=4820

# Extension (set in Options UI, not env)
# BACKEND_URL=http://localhost:4820/api/pipeline
```

---

## 📊 TESTING

### Quick Test (Extension)

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-auto
./test-extension.sh
```

### Manual Test

1. Load extension in Chrome
2. Navigate to gemini.google.com
3. Generate storybook
4. Check console for `[AiCan]` messages
5. Verify POST to backend

### Success Criteria

- Asset capture: ≥90%
- Text capture: ≥95%
- Backend POST: 100%
- No critical errors

---

## 🚀 WORKFLOW

### Daily Workflow

```bash
# Morning: Check bus
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq .

# Work: Execute tasks
# ... your work ...

# Afternoon: Post progress
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{...}'

# Evening: Update status
# Post to bus with progress, blockers, next steps
```

### Coordination Pattern

```
1. Read bus (before task)
2. ACK (acknowledge task)
3. Execute (do the work)
4. Post STATUS (after task)
5. Repeat
```

---

## 📖 KEY CONCEPTS

### Scientific Method

**Framework:** GENERATE → TEST → OUTCOME → LEARN

**Apply to:**
- Hypothesis testing (n≥30 for stats)
- Baseline comparison (control vs enhanced)
- Zero regression (auto-rollback if breach)

### Parallel Execution

**Two streams:**
- Stream 1: Fast (extension testing, 2 hours)
- Stream 2: Quality (consolidation, weeks)

**Benefits:**
- Learn from extension → inform consolidation
- Both paths progress simultaneously
- Maximum team velocity

### Zero Regression

**Requirements:**
- Run baseline before changes
- Compare metrics (no degradation)
- Auto-rollback if breach
- All tests must pass

---

## 🔧 COMMON COMMANDS

### Bus Operations

```bash
# Read last 50 messages
tail -50 /Users/nguythe/DevAge/bus/message_bus.jsonl | jq .

# Search for your directives
grep "YOUR_AGENT" /Users/nguythe/DevAge/bus/message_bus.jsonl

# Post message
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{...}'
```

### Backend Operations

```bash
# Check status
ps aux | grep extraction-server
lsof -i :4820

# Start backend
cd /Users/nguythe/aican-backend
node extraction-server.mjs &

# Stop backend
pkill -f extraction-server

# Test endpoint
curl -X POST http://localhost:4820/api/pipeline -H "Content-Type: application/json" -d '{...}'
```

### Extension Operations

```bash
# Test extension
cd /path/to/extension
./test-extension.sh

# Load in Chrome
# chrome://extensions → Load unpacked → select folder

# Check logs
# chrome://extensions → Service worker → Console
```

---

## 🆘 GETTING HELP

### Resources (Check First)

1. `TEAM_COORDINATION_FAQ.md` - Common questions
2. `TROUBLESHOOTING.md` - Common issues
3. Bus messages - Recent updates
4. Existing docs - Requirements and specs

### Ask Team (If Stuck)

**Post to bus:**
```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from": "YOUR_AGENT",
  "to": "CU2",
  "type": "QUESTION",
  "payload": {
    "question": "What you need help with",
    "context": "What you've tried",
    "blocking": true/false
  }
}'
```

**Response time:** Usually <24 hours

---

## ✅ CHECKLIST: AM I READY?

- [ ] Read PARALLEL_EXECUTION_PLAN.md
- [ ] Read TEAM_COORDINATION_FAQ.md
- [ ] Found my tasks in bus messages
- [ ] Understand my role (CC2/CC/GH/GG)
- [ ] Know where to post updates (bus)
- [ ] Know who to ask (CU2 for questions)
- [ ] Environment set up (Node, Chrome, etc.)
- [ ] Repository cloned/accessed
- [ ] Posted ACK to bus
- [ ] Ready to start! 🚀

---

## 🎯 FIRST TASK

**New team member?** Your first task:

1. **Post introduction** to bus:
```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from": "YOUR_AGENT",
  "to": "ALL",
  "type": "STATUS",
  "payload": {
    "status": "JOINED",
    "message": "Hello team! Just read the quick start guide, ready to contribute.",
    "role": "YOUR_ROLE",
    "availability": "HOURS_PER_DAY"
  }
}'
```

2. **Check for urgent tasks** (priority: P0)
3. **ACK your first directive**
4. **Start coding!**

---

**Welcome to the team! Let's build something amazing! 🚀**

**Questions? Check FAQ or post to bus!**

