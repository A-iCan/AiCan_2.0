# 🤖 AUTOMATED TESTING FOR AICAN READ

**Zero manual steps. Full automation.**

---

## 🎯 WHAT THIS DOES

### **Fully Automated:**
1. ✅ Starts dev server automatically
2. ✅ Opens browser automatically  
3. ✅ Generates test stories
4. ✅ Validates store state
5. ✅ Validates manifest data
6. ✅ Validates DOM rendering
7. ✅ Checks images display
8. ✅ Checks audio works
9. ✅ Takes screenshots
10. ✅ Generates HTML report

### **Zero Manual Work:**
- No opening browser manually
- No console commands manually
- No copy-paste diagnostics
- No screenshot taking manually

---

## 🚀 RUN AUTOMATION

### **One Command:**

```bash
./scripts/run-automated-tests.sh
```

**That's it.** Everything else is automatic.

---

## 📊 WHAT YOU GET

### **1. Diagnostic Report** (`test-results/diagnostic-report.json`)

```json
{
  "timestamp": "2025-10-28T...",
  "store": {
    "exists": true,
    "manifest": {
      "slidesCount": 3
    }
  },
  "dom": {
    "imageElements": 1,
    "audioElements": 1
  },
  "diagnosis": {
    "dataInStore": true,
    "imagesInDOM": true,
    "audioInDOM": true,
    "imagesRendering": true
  }
}
```

### **2. Screenshots** (`test-results/screenshots/`)

- `story-generated.png` - Full page after generation
- `first-image-closeup.png` - Close-up of image element
- `playing-state.png` - UI during audio playback

### **3. HTML Report** (`http://localhost:9323`)

Interactive report showing:
- ✅ Which tests passed
- ❌ Which tests failed
- 📸 Screenshots of failures
- 🎥 Video recordings (on failure)
- 📝 Console logs
- ⏱️ Timing data

---

## 🔬 TESTS INCLUDED

### **Test Suite 1: Diagnostic (5 tests)**

1. Store exists and is accessible
2. Generate story and check store
3. Check if images exist in store
4. Check if images render in DOM
5. Full diagnostic report

### **Test Suite 2: Visual Validation (3 tests)**

1. Generate story and validate visual output
2. Check audio playback capability
3. Test Play button functionality

---

## 📈 SUCCESS CRITERIA

### **✅ PASS if:**

- Store exists: `true`
- Data in store: `dataInStore: true`
- Images in DOM: `imagesInDOM > 0`
- Audio in DOM: `audioInDOM > 0`
- Images rendering: `imagesRendering: true`

### **❌ FAIL if:**

- Store doesn't exist
- No data after generation
- Images in store but not in DOM (viewer issue)
- Images in DOM but not rendering (data URI issue)

---

## 🎯 IDENTIFYING ROOT CAUSE

### **Scenario A: Data not in store**

```json
{
  "diagnosis": {
    "dataInStore": false  // ❌ Problem here
  }
}
```

**Root Cause:** API not returning data OR normalization failing

**Fix:** Check `api/generateStory.js` and `manifestNormalize.ts`

---

### **Scenario B: Data in store, not in DOM**

```json
{
  "diagnosis": {
    "dataInStore": true,  // ✅ OK
    "imagesInDOM": false  // ❌ Problem here
  }
}
```

**Root Cause:** Viewer not rendering from store

**Fix:** Check `StoryViewer.tsx` - is it reading `manifest.slides`?

---

### **Scenario C: Data in DOM, not rendering**

```json
{
  "diagnosis": {
    "dataInStore": true,   // ✅ OK
    "imagesInDOM": true,   // ✅ OK
    "imagesRendering": false  // ❌ Problem here
  }
}
```

**Root Cause:** Invalid data URI or image decode error

**Fix:** Check data URI format in `dataUri.ts`

---

## 🔄 CONTINUOUS TESTING

### **Run After Every Change:**

```bash
# Make code changes
git add .
git commit -m "fix: your change"

# Validate automatically
./scripts/run-automated-tests.sh

# If tests pass:
git push

# If tests fail:
# - Review HTML report
# - Check screenshots
# - Fix issue
# - Run tests again
```

### **Integration with Scientific Method:**

```
GENERATE → TEST (automated) → OUTCOME (report) → LEARN
    ↓           ↓                  ↓                ↓
  Code      ./run-tests.sh    JSON + screenshots  Fix
```

---

## 📊 PERFORMANCE METRICS

### **Test Execution Time:**

| Test Suite | Tests | Avg Time |
|------------|-------|----------|
| Diagnostic | 5 | ~45s |
| Visual | 3 | ~30s |
| **Total** | **8** | **~75s** |

**Under 2 minutes** from start to full report.

---

## 🎓 COMPARISON

### **Manual Debugging:**

```
1. Open terminal
2. cd to project
3. npm run dev
4. Wait for server
5. Open browser
6. Navigate to app
7. F12 console
8. Paste diagnostic script
9. Copy output
10. Take screenshots
11. Compare results
12. Document findings

Time: ~10 minutes
Reproducibility: Low
Automation: 0%
```

### **Automated Testing:**

```
1. ./scripts/run-automated-tests.sh

Time: ~2 minutes
Reproducibility: 100%
Automation: 100%
```

**Time Saved: 8 minutes per test run** ⭐

---

## 🚨 TROUBLESHOOTING

### **If "Port 3003 already in use":**

```bash
lsof -ti:3003 | xargs kill -9
./scripts/run-automated-tests.sh
```

### **If Playwright not installed:**

```bash
npx playwright install chromium --with-deps
./scripts/run-automated-tests.sh
```

### **If tests timeout:**

Increase timeout in `playwright.config.ts`:
```typescript
timeout: 60000, // 60 seconds per test
```

---

## 📋 NEXT STEPS

### **After Running Tests:**

1. **View HTML Report:** `http://localhost:9323`
2. **Check Diagnostic JSON:** `cat test-results/diagnostic-report.json`
3. **Review Screenshots:** `open test-results/screenshots/`
4. **Identify Root Cause:** Compare expected vs actual
5. **Make Targeted Fix:** Based on evidence
6. **Re-run Tests:** Validate fix works

---

## ✅ SUCCESS EXAMPLE

```json
{
  "diagnosis": {
    "dataInStore": true,      // ✅
    "imagesInDOM": true,      // ✅
    "audioInDOM": true,       // ✅
    "imagesRendering": true   // ✅
  }
}
```

**All checks pass = App is working!** 🎉

---

## ❌ FAILURE EXAMPLE

```json
{
  "diagnosis": {
    "dataInStore": true,      // ✅
    "imagesInDOM": false,     // ❌ PROBLEM
    "audioInDOM": false,      // ❌ PROBLEM
    "imagesRendering": false  // ❌ CONSEQUENCE
  }
}
```

**Data exists but not rendering = Viewer integration issue**

---

## 🎯 FINAL NOTE

**This is what automation looks like:**

- ✅ One command runs everything
- ✅ Reports what's broken
- ✅ Shows you evidence (screenshots, JSON)
- ✅ Reproducible every time
- ✅ No manual steps

**No more:**
- ❌ "Did you check X?"
- ❌ "Can you run Y?"
- ❌ "Copy and paste Z"

**Just:**
- ✅ Run script
- ✅ Read report
- ✅ Fix issue
- ✅ Done

---

**Run now:**

```bash
./scripts/run-automated-tests.sh
```

