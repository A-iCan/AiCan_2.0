# 🧪 **Chrome Extension Testing Guide**

**Purpose:** Rapid experimentation with different versions  
**Method:** Scientific comparison with controlled variables  
**Goal:** Data-driven decisions (KEEP/INTEGRATE/OMIT)

---

## 🎯 **QUICK START:**

### **3 Versions Ready to Test:**

1. **v1.0** (Baseline) - `/tools/gemini-chrome-extension/`
2. **v2.0** (Optimized) - `/tools/gemini-chrome-extension-v2/`
3. **v2.1-exp** (Text Extraction) - `/tools/gemini-chrome-extension-v2.1-exp/`

---

## 📊 **TEST PROTOCOL:**

### **Test Story:**
https://gemini.google.com/share/b3c73940a8ed  
**Pages:** 13  
**Expected Assets:** 13 images + 13 audio = 26 total

---

### **STEP-BY-STEP TEST:**

#### **Test v1.0 (Baseline):**

```bash
1. Chrome → chrome://extensions
2. Enable Developer mode
3. Load unpacked → select: /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension/
4. Pin extension
5. Open: https://gemini.google.com/share/b3c73940a8ed
6. Click extension icon
7. Click "Start Capture"
8. START TIMER ⏱️
9. Wait for completion
10. Click "Stop & Export"
11. STOP TIMER ⏱️
12. Save ZIP file
```

**Record:**
```
Version: v1.0
Start: ____
End: ____
Duration: ____ seconds
Assets in ZIP: ____ images + ____ audio
ZIP size: ____ MB
Success: ✅ / ❌
Notes: ________________
```

---

#### **Test v2.0 (Optimized):**

```bash
1. Remove v1.0 extension
2. Load unpacked → select: /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2/
3. Pin extension
4. Open same story URL
5. Click extension icon
6. Click "Start Capture"
7. START TIMER ⏱️
8. Wait for completion
9. Click "Stop & Export"
10. STOP TIMER ⏱️
11. Save ZIP file
```

**Record:**
```
Version: v2.0
Start: ____
End: ____
Duration: ____ seconds
Assets in ZIP: ____ images + ____ audio
ZIP size: ____ MB
Success: ✅ / ❌
Notes: ________________
```

---

#### **Test v2.1-exp (Text Extraction):**

```bash
1. Remove v2.0 extension
2. Load unpacked → select: /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2.1-exp/
3. Pin extension
4. Open same story URL
5. Click extension icon
6. Click "Start Capture"
7. START TIMER ⏱️
8. Open DevTools (F12) → Console
9. Look for "🧪 [EXP] Text extraction" logs
10. Wait for completion
11. Click "Stop & Export"
12. STOP TIMER ⏱️
13. Save ZIP file
14. Unzip and check info.json for text field
```

**Record:**
```
Version: v2.1-exp
Start: ____
End: ____
Duration: ____ seconds
Assets in ZIP: ____ images + ____ audio
ZIP size: ____ MB
Text extracted: ✅ / ❌
Text accuracy: ____ % (compare with original)
Text extraction time: ____ ms per page (from console)
Success: ✅ / ❌
Notes: ________________
```

---

## 📊 **COMPARISON TEMPLATE:**

```
RESULTS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Version | Time | Assets | ZIP Size | Text | Success
v1.0    | ___s | __/26  | ___ MB   | N/A  | ✅/❌
v2.0    | ___s | __/26  | ___ MB   | N/A  | ✅/❌
v2.1-exp| ___s | __/26  | ___ MB   | ✅/❌ | ✅/❌

IMPROVEMENT vs v1.0:
v2.0:    ___% faster, ___% more reliable
v2.1-exp: ___% faster, ___% more reliable, TEXT: ✅/❌

DECISION:
v2.0:     KEEP / INTEGRATE / OMIT
v2.1-exp: KEEP / INTEGRATE / OMIT
```

---

## 🔬 **DETAILED VALIDATION:**

### **Check ZIP Contents:**

```bash
# Unzip each version's output
cd ~/Downloads
unzip -l gemini-storybook-v1.zip
unzip -l gemini-storybook-v2.zip
unzip -l gemini-storybook-v2.1.zip

# Count assets
unzip gemini-storybook-v2.zip
ls -la assets/ | wc -l
# Should be 26 (13 images + 13 audio)

# Check info.json (v2.1-exp only)
cat info.json | jq '.storyCandidate'
cat info.json | jq '.pageTexts' # Should have text array
```

---

### **Verify Assets Work:**

```bash
# Quick test: Open extracted HTML
open index.html

# Check if images load
# Check if audio plays
# Check if navigation works
```

---

## 🎯 **CONSOLE LOG ANALYSIS:**

### **What to Look For:**

**v1.0:**
```
[Gemini Extractor] Starting capture...
[Gemini Extractor] Capturing...
[Gemini Extractor] Complete
```

**v2.0:**
```
[Gemini Extractor v2] 🚀 Starting auto-drive...
[Gemini Extractor v2] ✅ React app initialized
[Gemini Extractor v2] ✅ Found via selector [1/10]: button[aria-label*="Listen" i]
[Gemini Extractor v2] ✅ Clicked Listen/Play button successfully
[Gemini Extractor v2] 📄 Current page: 1 / 13
[Gemini Extractor v2] ✅ Advanced to page 2
...
[Gemini Extractor v2] ✅ Auto-drive complete!
[Background v2] 📦 Captured: image_01.png (234.5 KB)
[Background v2] 📦 Captured: audio_01.ogg (156.2 KB)
```

**v2.1-exp:**
```
[Gemini Extractor v2.1-exp] 🧪 [EXP] Extracting page text...
[Gemini Extractor v2.1-exp] 🧪 [EXP] Found 1 text elements via: #app-root p
[Gemini Extractor v2.1-exp] 🧪 [EXP] Text extraction complete: 145 chars in 12ms
```

---

## 📊 **EXPECTED RESULTS:**

### **v1.0 (Baseline):**
```
Time: ~180s (3 min)
Assets: 20-24/26 (80-90% capture rate)
Selector failures: 2-3 (from logs)
Success rate: 80%
```

### **v2.0 (Optimized):**
```
Time: ~105s (1.75 min)
Assets: 26/26 (100% capture rate)
Selector failures: 0
Success rate: 100%
Improvement: 42% faster, 100% reliable
```

### **v2.1-exp (Text Extraction):**
```
Time: ~130s (2.2 min)
Assets: 26/26 (100% capture rate)
Text: ✅ (if successful)
Text accuracy: >90% (if successful)
Overhead: +25s (vs v2.0)
Success rate: 100% (if working)
```

---

## ✅ **SUCCESS CRITERIA:**

### **v2.0 Must Prove:**
- ✅ Time < 120s (2 min)
- ✅ Assets = 26/26 (100%)
- ✅ Zero selector failures
- ✅ ZIP size ~10-15 MB
- ✅ Extracted content plays correctly

### **v2.1-exp Must Prove:**
- ✅ Time < 150s (2.5 min)
- ✅ Text extraction works
- ✅ Text accuracy >90%
- ✅ Overhead <30s vs v2.0
- ✅ No crashes

---

## 🚨 **FAILURE SCENARIOS:**

### **If v2.0 Fails:**
```
Possible causes:
- Selectors don't match actual page (Google changed UI)
- Timing too short (React not rendered)
- Network too slow (assets not loaded)

Actions:
1. Check console for selector failures
2. Increase per-page wait (5500ms → 8000ms)
3. Check DevTools → Network to see if assets loading
4. Fallback to v1.0 if critical
```

### **If v2.1-exp Fails:**
```
Possible causes:
- Text selectors don't match page structure
- Text mixed with UI elements
- Text extraction too slow

Actions:
1. Check console for "🧪 [EXP]" logs
2. Verify text extracted (should show character count)
3. Check info.json for pageTexts field
4. If text wrong: Refine selectors
5. If text slow: Optimize algorithm
6. Decision: OMIT if not working
```

---

## 🔬 **DETAILED METRICS TO COLLECT:**

### **Performance Metrics:**
```
Total Time: ____s (start click to ZIP download)
  - Initial load: ____s (page → React ready)
  - Listen click: ____s (button found)
  - Pagination: ____s (all pages)
  - Finalize: ____s (ZIP creation)
```

### **Accuracy Metrics:**
```
Assets:
  - Images: __/13
  - Audio: __/13
  - CSS: __/__
  - Total: __/26

Text (v2.1-exp only):
  - Pages with text: __/13
  - Avg text length: ____ chars
  - Accuracy: ____% (manual comparison)
```

### **Reliability Metrics:**
```
Selector Success:
  - Listen button: ✅/❌ (which selector worked?)
  - Next button: ✅/❌ (which selector worked?)
  - Page indicator: ✅/❌

Network Capture:
  - Image failures: ____
  - Audio failures: ____
  - Total failures: ____
```

---

## 🎯 **RECOMMENDATION ENGINE:**

### **Decision Tree:**

```
Did v2.0 capture all 26 assets?
├─ YES: Did it finish in <2 min?
│   ├─ YES: KEEP v2.0 as production ✅
│   └─ NO: Investigate timing, consider INTEGRATE
└─ NO: How many assets missing?
    ├─ 1-2: INTEGRATE (fix selectors)
    ├─ 3-5: OMIT (revert to v1.0)
    └─ >5: OMIT (fundamental issue)

Did v2.1-exp extract text?
├─ YES: Is text accuracy >90%?
│   ├─ YES: Is overhead <30s?
│   │   ├─ YES: KEEP v2.1-exp ✅
│   │   └─ NO: INTEGRATE (optimize extraction)
│   └─ NO: INTEGRATE (refine selectors)
└─ NO: Did it crash?
    ├─ YES: OMIT (too buggy)
    └─ NO: INTEGRATE (fix extraction logic)
```

---

## 📝 **TEST REPORT TEMPLATE:**

```markdown
# Chrome Extension Test Report

**Date:** ____  
**Tester:** ____  
**Test Story:** https://gemini.google.com/share/b3c73940a8ed  

## Test Results

### v1.0 (Baseline)
- Duration: ____s
- Assets: __/26
- Success: ✅/❌
- Notes: ________________

### v2.0 (Optimized)
- Duration: ____s
- Assets: __/26
- Success: ✅/❌
- Improvement vs v1.0: ____%
- Notes: ________________

### v2.1-exp (Text Extraction)
- Duration: ____s
- Assets: __/26
- Text extracted: ✅/❌
- Text accuracy: ____%
- Overhead vs v2.0: ____s
- Success: ✅/❌
- Notes: ________________

## Recommendations

**v2.0:**
- [ ] KEEP (production-ready)
- [ ] INTEGRATE (needs fixes)
- [ ] OMIT (revert to v1.0)
- Reason: ________________

**v2.1-exp:**
- [ ] KEEP (merge to production)
- [ ] INTEGRATE (fix and merge)
- [ ] OMIT (discard)
- Reason: ________________

## Next Steps
________________
```

---

## 🚀 **READY TO TEST!**

**Current Status:**
- ✅ 3 versions created
- ✅ Test protocol defined
- ✅ Success criteria documented
- ✅ Decision framework ready

**Start Testing:**
```bash
# Option 1: Manual comparison
Load v1.0 → Test → Record metrics
Load v2.0 → Test → Record metrics
Load v2.1-exp → Test → Record metrics
Compare results → Make decision

# Option 2: Side-by-side (different Chrome profiles)
Terminal 1: Load v1.0 in profile 1
Terminal 2: Load v2.0 in profile 2
Test simultaneously → Compare
```

**After testing, fill out the template and make data-driven decisions!** 📊

