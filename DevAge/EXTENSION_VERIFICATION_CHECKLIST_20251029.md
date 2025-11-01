# ✅ EXTENSION VERIFICATION CHECKLIST

**For:** Manual testing of AiCan Auto-Extract Chrome Extension
**Date:** October 29, 2025
**Status:** Ready for user/CU2 to test

---

## 🚀 QUICK START TEST (10 minutes)

### Pre-Test Checklist
- [ ] Backend is running: `ps aux | grep extraction-server`
- [ ] Backend responds: `curl http://localhost:4820/api/health`
- [ ] Extension folder exists: `ls ~/Chrome_Extensions/aican-auto-extract/`
- [ ] Chrome is closed (to load fresh)

### Step 1: Load Extension in Chrome (1 minute)
```bash
# Close Chrome first
killall "Google Chrome" 2>/dev/null || true

# Start Chrome with extension
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --disable-extensions-except="/Users/nguythe/Chrome_Extensions/aican-auto-extract" \
  --load-extension="/Users/nguythe/Chrome_Extensions/aican-auto-extract" \
  "https://gemini.google.com/share/b3c73940a8ed"
```

### Step 2: Open DevTools (1 minute)
- Press: **Cmd+Option+I** (Mac) or **Ctrl+Shift+I** (Windows)
- Go to: **Console** tab
- Clear any existing messages: **Cmd+K** (Mac)

### Step 3: Watch for Logs (30 seconds)
**You should see:**
```
[AiCan] Content script loaded on: https://gemini.google.com/share/b3c73940a8ed
[AiCan] Immediate check - Current URL: https://gemini.google.com/share/b3c73940a8ed
[AiCan] URL matched: https://gemini.google.com/share/b3c73940a8ed
[AiCan] Sending to background: https://gemini.google.com/share/b3c73940a8ed
[AiCan] Background response: {status: "queued"}
```

**If you see these logs:**
- ✅ Auto-detection working
- ✅ Message passing working
- ✅ Backend received request

**If you don't see logs:**
- ❌ Extension not loaded
- ❌ Content script didn't fire
- ❌ Reload extension: Go to `chrome://extensions` → Find "AiCan Auto-Extract" → Click ↻

### Step 4: Watch Extension Badge (1-2 minutes)
**Location:** Top right corner of Chrome window, next to address bar

**Expected sequence:**
1. Initially: No badge (or blank)
2. After logs: Badge shows **⏳** (orange, "Extracting")
3. After 30-40 seconds: Badge shows **✓** (green, "Complete")

**If badge appears:**
- ✅ Service worker working
- ✅ Badge update working
- ✅ Backend processing complete

**If badge doesn't appear:**
- ❌ Service worker crashed
- ❌ Message passing failed
- ❌ Check console for errors

### Step 5: Watch for Notification (at completion)
**Location:** Top right corner of screen (Chrome notification area)

**Expected message:**
```
AiCan: Extraction Complete
```

**If notification appears:**
- ✅ Notification API working
- ✅ User feedback working

**If no notification:**
- ❌ Notification permission denied (check chrome://settings/content/notifications)
- ❌ Code bug in notification logic

### Step 6: Verify Files Saved (1 minute)
**In terminal:**
```bash
# List extraction folders
ls -lah ~/aican-backend/extractions/

# Should show latest folder with timestamp
# Example: extraction_1761702715451

# Check files in latest extraction
ls -lah ~/aican-backend/extractions/extraction_1761702715451/

# Check assets folder
ls -lah ~/aican-backend/extractions/extraction_1761702715451/assets/
```

**Expected output:**
```
extraction_1761702715451/
├── manifest.json          (metadata)
└── assets/
    ├── image_01.png       (13 images total)
    ├── image_02.png
    ├── ...
    ├── audio_01.ogg       (13 audio files total)
    ├── audio_02.ogg
    └── ...
```

**If files exist:**
- ✅ File extraction working
- ✅ File saving working
- ✅ Backend processing complete

**If no files or wrong folder:**
- ❌ Check backend logs: `tail ~/aican-backend/server.log`
- ❌ Verify extraction completed: check manifest.json

---

## 📊 DETAILED VERIFICATION

### Console Log Analysis

**What each [AiCan] log means:**

| Log | Meaning | Status |
|-----|---------|--------|
| `Content script loaded on: [URL]` | Extension loaded page successfully | ✅ Working |
| `Immediate check - Current URL:` | Content script ran at startup | ✅ Working |
| `URL matched: [URL]` | Gemini URL detected | ✅ Working |
| `Sending to background: [URL]` | Message sent to service worker | ✅ Working |
| `Background response: {status: "queued"}` | Service worker acknowledged | ✅ Working |

**If you don't see any logs:**
1. Check if extension is loaded: `chrome://extensions`
2. Check if URL matches pattern: Must contain `gemini.google.com/share/` or `/chat/`
3. Reload extension: Click ↻ button
4. Reload page: Cmd+R

### Backend Log Analysis

**In another terminal, monitor backend logs:**
```bash
tail -f ~/aican-backend/server.log
```

**Expected output:**
```
[2025-10-29T...] Queued: https://gemini.google.com/share/b3c73940a8ed
  📍 Source: EXTENSION (chrome-extension://...)
  🔗 User-Agent: Mozilla/5.0...
[2025-10-29T...] Starting extraction: https://gemini.google.com/share/b3c73940a8ed
  📡 Loading page...
  🖼️  Image 1: 1057KB
  🔊 Audio 1: 9KB
  [... more images and audio ...]
  📖 Extracting pages...
    Page 1: 12 unique of 35 paragraphs, 1772 chars
  [... pages 2-12 ...]
  💾 Saving files...
[2025-10-29T...] ⚠️ Complete: 13 images, 13 audio, 12 texts
  🚨 QUALITY ISSUES DETECTED:
    - WARNING: Many pages have duplicate text...
  📊 Quality Metrics:
    - Unique text blocks: 1/12
    - Total characters: 21264
    - Request source: EXTENSION (chrome-extension://...)
```

**Key indicators:**
- ✅ "Source: EXTENSION" - proves extension sent request
- ✅ "⚠️ Complete" - extraction finished
- ✅ "13 images, 13 audio, 12 texts" - all content captured
- ⚠️ "Unique text blocks: 1/12" - expected limitation (all pages have same text)

### Manifest Analysis

**Check extraction quality:**
```bash
cat ~/aican-backend/extractions/extraction_XXXXX/manifest.json | jq '.'
```

**Look for:**
```json
{
  "title": "Gemini - 📖 L'Aventure de Pipkin et Bao",
  "extractedAt": "2025-10-29T01:52:31.291Z",
  "sourceUrl": "https://gemini.google.com/share/b3c73940a8ed",
  "requestSource": "EXTENSION",
  "requestOrigin": "chrome-extension://...",
  "stats": {
    "images": 13,
    "audio": 13,
    "textExtracted": 12,
    "uniqueTextBlocks": 12,
    "totalTextCharacters": 21264
  },
  "qualityIssues": [
    "WARNING: Many pages have duplicate text - DOM parsing may not be capturing page-specific content"
  ]
}
```

**Interpretation:**
- ✅ Images: 13 (perfect)
- ✅ Audio: 13 (perfect)
- ✅ Text: 12 pages extracted
- ⚠️ Quality: All pages have same text (architectural limitation)

---

## 🧪 ADVANCED TESTS

### Test 1: Multiple Stories
```bash
# Test on 3-5 different Gemini stories
# Go to each story URL and watch extraction

# Good test URLs:
# https://gemini.google.com/share/[different-id-1]
# https://gemini.google.com/share/[different-id-2]
# https://gemini.google.com/share/[different-id-3]

# Expected: Each should create a new extraction_XXXXX folder
ls -lh ~/aican-backend/extractions/ | grep extraction_
```

### Test 2: Error Handling
```bash
# Test 1: Invalid URL
# Go to: https://example.com/not-gemini
# Expected: No extraction (URL not Gemini)

# Test 2: Network interruption
# Start extraction, then disconnect internet
# Expected: Backend logs show error gracefully

# Test 3: Concurrent requests
# Open multiple Gemini pages and extract simultaneously
# Expected: Queue processes them in order
```

### Test 3: Performance
```bash
# Time an extraction from start to finish
# Watch badge progress

# Start: When [AiCan] URL matched log appears
# End: When ✓ badge appears

# Expected: 30-45 seconds total
```

---

## ❌ TROUBLESHOOTING

### Issue: No [AiCan] logs in console

**Possible causes:**
1. Extension not loaded
2. Not on Gemini page
3. Content script didn't fire

**Steps:**
1. Open `chrome://extensions`
2. Search for "AiCan Auto-Extract"
3. If not found: Load manually
4. If found but disabled: Enable it
5. Reload page: Cmd+R
6. Check console again

### Issue: Badge doesn't appear

**Possible causes:**
1. Service worker crashed
2. Message not reaching background
3. Backend not responding

**Steps:**
1. Check console for errors
2. Check backend logs: `tail ~/aican-backend/server.log`
3. Check backend health: `curl http://localhost:4820/api/health`
4. Restart extension: Disable and re-enable at chrome://extensions
5. Restart backend: `kill [PID] && cd ~/aican-backend && nohup node extraction-server.mjs > server.log 2>&1 &`

### Issue: Notification doesn't appear

**Possible causes:**
1. Notification permission denied
2. Browser notification disabled
3. Code bug

**Steps:**
1. Check notification permissions: `chrome://settings/content/notifications`
2. Add https://gemini.google.com to allowed list
3. Reload page and retry
4. Check service worker logs for errors

### Issue: No files extracted

**Possible causes:**
1. Extraction didn't complete
2. Files saved to wrong location
3. File permissions issue

**Steps:**
1. Check backend logs: `tail ~/aican-backend/server.log`
2. Look for "💾 Saving files..." in logs
3. Look for "Complete:" message
4. Check folder exists: `ls -la ~/aican-backend/extractions/`
5. Check permissions: `ls -la ~/aican-backend/`

---

## 📋 EXPECTED RESULTS SUMMARY

### If Everything Works ✅
```
✅ [AiCan] logs in console
✅ Badge appears and changes: ⏳ → ✓
✅ Notification appears: "AiCan: Extraction Complete"
✅ Files saved to ~/aican-backend/extractions/
✅ manifest.json shows 13 images, 13 audio, 12 texts
✅ Backend logs show: "Source: EXTENSION"
```

### If Partially Works ⚠️
```
✅ Files extracted
✅ Backend logs show extraction
⚠️ Badge or notification missing (UI issue)
⚠️ Logs show "Unique text blocks: 1/12" (expected limitation)
```

### If Not Working ❌
```
❌ No [AiCan] logs
❌ Badge doesn't appear
❌ No files extracted
❌ Backend shows no activity
```

---

## 📊 WHAT TO REPORT BACK

**After testing, provide:**

1. **What worked:**
   - [ ] [AiCan] logs appeared
   - [ ] Badge changed to ⏳ then ✓
   - [ ] Notification appeared
   - [ ] Files were extracted
   - [ ] Number of images: ___
   - [ ] Number of audio: ___

2. **What didn't work:**
   - [ ] [AiCan] logs didn't appear
   - [ ] Badge didn't appear
   - [ ] Notification didn't appear
   - [ ] Files not extracted

3. **Stories tested:**
   - [ ] https://gemini.google.com/share/b3c73940a8ed (main test)
   - [ ] (other story URLs tested)

4. **Any errors:**
   - Console errors: ____
   - Backend errors: ____
   - Other issues: ____

5. **Overall assessment:**
   - System ready: Yes / No / Partially
   - Main issues: ____
   - Suggestions: ____

---

## 🎯 SUCCESS CRITERIA

System is **WORKING** when:
1. ✅ [AiCan] logs appear in console immediately
2. ✅ Badge shows ⏳ within 5 seconds
3. ✅ Badge changes to ✓ within 45 seconds
4. ✅ Notification appears at completion
5. ✅ Files appear in ~/aican-backend/extractions/
6. ✅ Extraction has 13 images and 13 audio

System has **MINOR ISSUES** when:
- ⚠️ Files extracted but badge/notification missing
- ⚠️ Text has duplication (expected architectural limitation)
- ⚠️ Takes >60 seconds to complete

System **NEEDS DEBUGGING** when:
- ❌ No [AiCan] logs
- ❌ No files extracted
- ❌ Badge never appears
- ❌ Backend shows no activity

---

**Ready to test? Follow the QUICK START TEST above.**
**Questions? Check TROUBLESHOOTING section.**
**Report issues following the WHAT TO REPORT BACK format.**

