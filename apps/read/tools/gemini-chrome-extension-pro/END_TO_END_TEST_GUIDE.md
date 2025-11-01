# 🧪 End-to-End Testing Guide
**Gemini Storybook Extractor v2.5.1**

---

## **Test Objective**

Validate that the v2.5.1 MergeProof release achieves:
- ✅ 95%+ extraction reliability
- ✅ Text extraction working
- ✅ Dynamic wait times functional
- ✅ Audio duration detected
- ✅ Zero regression from v2.5.0

---

## **Prerequisites**

1. ✅ Extension loaded in Chrome (`chrome://extensions`)
2. ✅ Developer mode enabled
3. ✅ Extension pinned to toolbar
4. ✅ Test URL ready: `https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba`

---

## **Test Cases**

### **TEST 1: Manual Extraction (Critical Path)**

**Objective:** Verify basic extraction works

**Steps:**
1. Navigate to test URL
2. Click extension icon
3. Click "▶ Start Capture"
4. Wait for completion (should see asset count increase)
5. Click "⏹ Stop & Export"
6. ZIP file downloads

**Success Criteria:**
- ✅ ZIP file downloaded
- ✅ Contains `manifest.json`
- ✅ Contains `assets/` folder
- ✅ Contains images (13 expected)
- ✅ Contains audio (13 expected)

**Validation:**
```bash
# Extract ZIP
unzip -d test-output gemini-storybook-*.zip

# Verify structure
ls test-output/
# Expected: manifest.json, assets/, captions.srt, index.html

# Count assets
ls test-output/assets/ | wc -l
# Expected: 26 (13 images + 13 audio)

# Check manifest version
cat test-output/manifest.json | jq -r '.meta.extractorVersion'
# Expected: "2.5.1"
```

---

### **TEST 2: OpenStoryManifest v2.5.1 Schema**

**Objective:** Verify new fields are present

**Steps:**
1. Extract ZIP from TEST 1
2. Open `manifest.json`
3. Validate schema

**Success Criteria:**

```bash
# Check new fields exist
cat test-output/manifest.json | jq '
{
  language: .language,
  slide_caption: .slides[0].caption,
  slide_captionLanguage: .slides[0].captionLanguage,
  slide_captionConfidence: .slides[0].captionConfidence,
  slide_audioDuration: .slides[0].audioDuration,
  meta_audioLanguages: .meta.audioLanguages,
  meta_consistencyScore: .meta.consistencyScore,
  meta_textExtractionEnabled: .meta.textExtractionEnabled,
  meta_dynamicWaitEnabled: .meta.dynamicWaitEnabled,
  meta_extractorVersion: .meta.extractorVersion
}'
```

**Expected Output:**
```json
{
  "language": "en" or "fr",
  "slide_caption": "Some text" or "",
  "slide_captionLanguage": "en" or "fr",
  "slide_captionConfidence": 0-1,
  "slide_audioDuration": >0,
  "meta_audioLanguages": [],
  "meta_consistencyScore": 0.8-1.0,
  "meta_textExtractionEnabled": true,
  "meta_dynamicWaitEnabled": true,
  "meta_extractorVersion": "2.5.1"
}
```

---

### **TEST 3: Dynamic Wait Times**

**Objective:** Verify waits adapt to network speed

**Steps:**
1. Open Chrome DevTools → Console
2. Start extraction
3. Watch console logs

**Success Criteria:**
```
Expected logs:
"[Gemini Extractor v2.5.1]"
"⏳ Waiting dynamically for assets to load..."
"✅ Dynamic wait: XXXms, Y assets, status: idle_detected"
```

**Validation:**
- ✅ Wait times should vary (not always 5500ms)
- ✅ Status should be "idle_detected" or "timeout"
- ✅ Assets detected should be > 0

**Fast Network:** Wait time 1.5s-3s  
**Slow Network:** Wait time 8s-12s

---

### **TEST 4: Text Extraction**

**Objective:** Verify captions are extracted

**Steps:**
1. Extract ZIP
2. Check manifest.json for captions

**Success Criteria:**
```bash
# Check if captions extracted
cat test-output/manifest.json | jq '.slides[0:3] | .[] | .caption'

# Expected: At least some slides have non-empty text
# (Some slides may be image-only, that's OK)
```

**Validation:**
- ✅ At least 50% of slides have non-empty captions
- ✅ Caption language detected (en/fr/es/de/etc)
- ✅ Confidence score present (0-1)

---

### **TEST 5: Audio Duration Detection**

**Objective:** Verify actual duration detected (not always 4.0s)

**Steps:**
1. Check manifest.json

**Success Criteria:**
```bash
# Check audio durations
cat test-output/manifest.json | jq '.slides[] | .audioDuration' | sort | uniq

# Expected: Multiple different values (not all 4.0)
# Real audio files have varied durations
```

**Validation:**
- ✅ At least 3 different duration values
- ✅ Durations are realistic (1s-10s range)
- ✅ Not all exactly 4.0

---

### **TEST 6: SRT Caption Generation**

**Objective:** Verify SRT file generated

**Steps:**
1. Extract ZIP
2. Check `captions.srt`

**Success Criteria:**
```bash
# Verify SRT file
cat test-output/captions.srt | head -20

# Expected format:
# 1
# 00:00:00,000 --> 00:00:04,000
# [Caption text]
#
# 2
# 00:00:04,000 --> 00:00:08,000
# [Caption text]
```

**Validation:**
- ✅ SRT file exists
- ✅ Contains 13 entries (one per slide)
- ✅ Timing uses actual audio durations (if detected)
- ✅ Captions match extracted text

---

### **TEST 7: Zero Regression (Backward Compatibility)**

**Objective:** Verify v2.5.0 features still work

**Steps:**
1. Disable dynamic waits (Settings → Advanced)
2. Run extraction with fixed timing

**Success Criteria:**
- ✅ Extraction still completes
- ✅ Fixed 5.5s waits used
- ✅ Console shows "Waiting 5500ms for content"
- ✅ Output identical to v2.5.0

---

### **TEST 8: Reliability (10 Extractions)**

**Objective:** Verify 95%+ success rate

**Steps:**
1. Run 10 extractions on same URL
2. Count successes

**Success Criteria:**
- ✅ At least 9/10 succeed (90%)
- ✅ Target: 10/10 (100%)
- ✅ Failures have clear error messages

**Validation Script:**
```bash
#!/bin/bash
SUCCESS=0
TOTAL=10

for i in $(seq 1 $TOTAL); do
  echo "Test $i/$TOTAL..."
  # Manual: Click Start → Wait → Stop → Export
  read -p "Success? (y/n): " result
  if [ "$result" = "y" ]; then
    SUCCESS=$((SUCCESS + 1))
  fi
done

echo "Success rate: $SUCCESS/$TOTAL ($(echo "scale=1; $SUCCESS*100/$TOTAL" | bc)%)"
```

---

### **TEST 9: Book Viewer (UI Validation)**

**Objective:** Verify image fills page edge-to-edge

**Steps:**
1. Extract ZIP
2. Open `index.html` in browser
3. Inspect left page

**Success Criteria:**
- ✅ Image fills entire left page (no whitespace)
- ✅ background-size: 100% 100% applied
- ✅ Image not distorted (acceptable aspect ratio change)

**Visual Check:**
- Navigate through pages
- Each page shows image on left, text on right
- No cream/white space around images

---

### **TEST 10: Auto-Mode (Optional)**

**Objective:** Verify auto-capture works

**Steps:**
1. Enable auto-mode in Settings
2. Open test URL in new tab
3. Wait for auto-capture

**Success Criteria:**
- ✅ Capture starts automatically
- ✅ No manual clicks required
- ✅ Completes successfully

---

## **Acceptance Criteria Summary**

| Test | Critical | Pass Threshold |
|------|----------|----------------|
| Manual Extraction | ✅ P0 | 100% |
| Schema Validation | ✅ P0 | 100% |
| Dynamic Waits | ✅ P1 | 90% |
| Text Extraction | ✅ P1 | 50%+ slides |
| Audio Duration | ✅ P1 | 3+ unique values |
| SRT Generation | ✅ P1 | Valid format |
| Zero Regression | ✅ P0 | 100% |
| Reliability | ✅ P0 | 95%+ (9/10) |
| Book Viewer | ✅ P2 | Visual pass |
| Auto-Mode | ⚠️ P2 | Optional |

**Overall Pass:** Must pass all P0 tests + 75% of P1 tests

---

## **Failure Analysis**

If tests fail:

1. **Check console logs** for errors
2. **Verify module loading:** Look for "TextExtractor" and "DynamicWaitManager" in logs
3. **Try fallback mode:** Disable dynamic waits
4. **Check network:** Slow networks may timeout
5. **Report:** Create issue with console logs + manifest.json

---

## **Reporting**

### **Success Report Template:**

```markdown
## ✅ v2.5.1 Test Report

**Date:** YYYY-MM-DD
**Tester:** [Name]
**Test URL:** https://gemini.google.com/gem/storybook/...

### Results:
- Manual Extraction: ✅ PASS
- Schema Validation: ✅ PASS
- Dynamic Waits: ✅ PASS
- Text Extraction: ✅ PASS (X/13 slides)
- Audio Duration: ✅ PASS (Y unique values)
- SRT Generation: ✅ PASS
- Zero Regression: ✅ PASS
- Reliability: ✅ PASS (X/10 success)
- Book Viewer: ✅ PASS
- Auto-Mode: ✅ PASS / ⚠️ SKIP

**Overall:** ✅ PRODUCTION READY

**Notes:** [Any observations]
```

---

**Next:** After passing tests, proceed to YouTube validation

**Status:** Ready for testing  
**Expected Duration:** 30-60 minutes  
**Success Rate Target:** 95%+

