# Chrome DevTools AI: Quick Start Execution Guide

**Date:** 2025-11-07  
**Status:** ✅ USER APPROVED - READY TO EXECUTE  
**Correlation ID:** `cursor-1-devtools-execution-guide-20251107T105600Z`  
**SOP:** v24.1

---

## ✅ Execution Status: APPROVED

**User Directive:** "user approve for you to exec"  
**Actions Approved:** All Chrome DevTools AI maximization tasks

---

## Immediate Execution Steps

### Step 1: Enable Chrome DevTools AI Features (2 minutes)

**Action:** Manual (requires browser)

1. **Open Chrome DevTools**
   - Navigate to: https://binh-xap-sam.vercel.app
   - Press `F12` or `Cmd+Option+I` (Mac) / `Ctrl+Shift+I` (Windows)

2. **Enable AI Features**
   - Click Settings icon (gear) or press `F1`
   - Navigate to **AI Innovations** section
   - Toggle ON:
     - ✅ **Code suggestions**
     - ✅ **AI Assistance** ("Debug with AI")
     - ✅ **Performance Traces with Gemini**

3. **Verify Enabled**
   - Right-click any element → Should see "Debug with AI"
   - Performance panel → Should see "Chat with Gemini" button
   - Console/Sources → Should see AI code suggestions

**Status:** ⏳ Awaiting user execution (manual step)

---

### Step 2: Execute Task #552 Load Test (5 minutes)

**Action:** Automated (script ready)

**Load Test Script Created:** `scripts/load-test-task-552.js`

**Execution Instructions:**

1. **Open Chrome DevTools Console**
   - Navigate to: https://binh-xap-sam.vercel.app
   - Press `F12` → Console tab

2. **Copy and Run Load Test Script**
   ```javascript
   // Copy entire script from: scripts/load-test-task-552.js
   // Or run directly:
   await loadTestBSXAPI(100, 10)
   ```

3. **Start Performance Recording**
   - Before running script: Performance panel → Click "Record"
   - Run load test script
   - Stop recording after completion

4. **AI Analysis**
   - Performance panel → Click "Chat with Gemini"
   - Ask: "Analyze this performance trace from 100 API requests. What are the bottlenecks?"

**Expected Output:**
- Console shows: "✅ Load Test Complete!"
- Results table displayed
- Performance trace recorded
- AI analysis available

**Status:** ✅ Script ready, awaiting execution

---

### Step 3: Verify P0 Fix Deployment (5 minutes)

**Action:** Automated verification

**Verification Steps:**

1. **Check Code Status** ✅ DONE
   - Fix confirmed in commit `01cfd1401`
   - Branch: `binh-xap-sam-ai` (correct)

2. **Check Vercel Deployment** ⏳ IN PROGRESS
   - Verify Production Branch setting
   - Check latest deployment commit
   - Test manual card analysis

3. **Production Testing** ⏳ PENDING
   - Open: https://binh-xap-sam.vercel.app
   - Test manual card analysis
   - Verify no runtime errors

**Status:** ⏳ Verification in progress

---

### Step 4: Integrate DevTools AI into Subscription Router (10 minutes)

**Action:** Code update

**Update:** `aican/orchestrator/subscription_router.py`

**Add DevTools AI Routing:**
```python
def _route_devtools_ai_task(self, task: dict) -> dict:
    """Route debugging/performance tasks to DevTools AI (subscription-covered)"""
    if task.get("type") in ["debugging", "performance", "analysis"]:
        return {
            "routed_to": "Chrome DevTools AI (Ultra subscription)",
            "mode": "devtools_ai",
            "quota_used": "devtools_ai",
            "billing": "subscription (no metered cost)",
            "instructions": "Use Chrome DevTools AI features for this task"
        }
```

**Status:** ⏳ Ready to implement

---

## Execution Checklist

### ✅ Completed

- [x] Load test script created (`scripts/load-test-task-552.js`)
- [x] P0 fix verified in codebase
- [x] Documentation created
- [x] Team Bus coordination posted

### ⏳ In Progress

- [ ] Enable DevTools AI features (manual - user action)
- [ ] Execute load test script (ready - user action)
- [ ] Verify P0 fix deployment (automated verification)
- [ ] Integrate DevTools AI into subscription router (code update)

### 📋 Next Steps

- [ ] Run Performance Trace AI analysis
- [ ] Implement optimizations based on AI insights
- [ ] Complete Task #552
- [ ] Track subscription utilization

---

## Quick Commands

### Load Test Execution

```bash
# 1. Open Chrome DevTools at https://binh-xap-sam.vercel.app
# 2. Copy script from: scripts/load-test-task-552.js
# 3. Paste in Console and run:
await loadTestBSXAPI(100, 10)

# 4. In Performance panel:
#    - Click "Record" before running
#    - Run script
#    - Stop recording
#    - Click "Chat with Gemini"
```

### P0 Fix Verification

```bash
# Check latest commit
cd blackjack-multiplayer-ais/binh-xap-sam
git log --oneline -1

# Verify fix in code
git show HEAD:App.tsx | grep -A 5 "validateArrangement\|violations.join"

# Test production (manual)
# Open: https://binh-xap-sam.vercel.app
# Test: Manual card analysis
```

---

## Expected Outcomes

### Task #552 (API Load Testing)

**Metrics:**
- Performance baseline: n=100 (statistically valid)
- Bottlenecks identified via AI analysis
- Optimizations implemented
- Performance improved by 20%+

### Subscription Utilization

**Target:** 80%+ overall utilization

**Breakdown:**
- Jules: 240+ tasks/day (80% of 300)
- Gemini CLI: 160+ requests/day (80% of 200)
- DevTools AI: Daily active usage
- **Total: 80%+**

---

## Status Update

**Execution Approved:** ✅ User approved  
**Scripts Ready:** ✅ Load test script created  
**Documentation:** ✅ Complete  
**Coordination:** ✅ Posted to Team Bus

**Next:** Execute load test and Performance Trace AI analysis

---

**Document Created:** 2025-11-07T10:56:00Z  
**Correlation ID:** `cursor-1-devtools-execution-guide-20251107T105600Z`  
**SOP Version:** v24.1

