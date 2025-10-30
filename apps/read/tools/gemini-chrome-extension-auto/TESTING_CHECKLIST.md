# ✅ Extension Testing Checklist

**Version:** 0.3.0  
**Extension:** AiCan Read - Gemini Auto Capture  
**Testing Date:** _____  
**Tester:** _____

---

## 🎯 PRE-TEST SETUP

### Backend Verification
- [ ] CC2 backend running (check: `ps aux | grep extraction-server`)
- [ ] Port 4820 listening (check: `lsof -i :4820`)
- [ ] POST `/api/pipeline` endpoint added
- [ ] Test endpoint with curl (see below)

### Extension Setup
- [ ] Chrome installed (latest version)
- [ ] Developer mode enabled (`chrome://extensions`)
- [ ] Extension loaded unpacked
- [ ] Extension shows in extensions list
- [ ] No load errors in console

### Configuration
- [ ] Open extension Options
- [ ] BACKEND_URL set: `http://localhost:4820/api/pipeline`
- [ ] Auto-post enabled: ✓
- [ ] Idle seconds: 8 (default)
- [ ] Settings saved successfully

---

## 🧪 TEST 1: Backend Endpoint (Pre-extension)

**Purpose:** Verify backend receives and processes manifest

```bash
# Test POST endpoint with sample data
curl -X POST http://localhost:4820/api/pipeline \
  -H "Content-Type: application/json" \
  -d '{
    "manifest": {
      "title": "Test Story",
      "createdAt": "2025-10-29T00:00:00Z",
      "slides": [
        {
          "id": "1",
          "title": "Page 1",
          "caption": "Test caption",
          "image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
          "audio": null
        }
      ]
    }
  }'
```

**Expected:**
- [ ] HTTP 200 response
- [ ] Files written to disk
- [ ] Manifest generated
- [ ] No errors in backend logs

---

## 🧪 TEST 2: Extension Detection

**Purpose:** Verify extension activates on Gemini page

**Steps:**
1. [ ] Open Chrome DevTools (F12)
2. [ ] Go to Console tab
3. [ ] Navigate to: `https://gemini.google.com`
4. [ ] Look for: `[AiCan] ...` messages

**Expected:**
- [ ] `storybook:detected` message sent
- [ ] Service worker attached debugger (check in `chrome://extensions`)
- [ ] No console errors

---

## 🧪 TEST 3: Storybook Generation & Capture

**Purpose:** Full end-to-end capture test

**Steps:**
1. [ ] Go to `gemini.google.com`
2. [ ] Prompt: "Create a 5-page children's story about a curious cat"
3. [ ] Wait for storybook to generate
4. [ ] Navigate through all pages
5. [ ] Wait 8 seconds after last page
6. [ ] Check DevTools console for POST message

**Expected:**
- [ ] Extension captures assets (check console logs)
- [ ] POST sent to backend after 8s idle
- [ ] Backend receives manifest
- [ ] Files written to extraction directory
- [ ] No errors in console or backend

**Success Metrics:**
- Images captured: ___ / 5 (target: ≥90% = 5)
- Audio captured: ___ / 5 (target: ≥90% = 5)
- Text captured: ___ / 5 (target: ≥95% = 5)
- POST successful: Yes / No

---

## 🧪 TEST 4: Asset Quality

**Purpose:** Verify captured assets are usable

**Steps:**
1. [ ] Navigate to extraction output directory
2. [ ] Open images in viewer
3. [ ] Play audio files
4. [ ] Read manifest.json

**Expected:**
- [ ] Images are valid PNG/JPG (viewable)
- [ ] Audio is valid OGG/MP3 (playable)
- [ ] Manifest contains all slide data
- [ ] Text is readable (not garbled)
- [ ] Data URIs decoded correctly

---

## 🧪 TEST 5: Video Rendering (If Pipeline Integrated)

**Purpose:** Verify backend renders video from manifest

**Steps:**
1. [ ] Check if video file generated
2. [ ] Play video (VLC, browser, etc.)
3. [ ] Verify video quality

**Expected:**
- [ ] Video file exists (output.mp4)
- [ ] Video plays without errors
- [ ] Images displayed correctly
- [ ] Audio synced with images
- [ ] Text captions visible (if SRT used)

---

## 🧪 TEST 6: Error Handling

**Purpose:** Verify graceful failures

**Test 6A: Invalid URL**
- [ ] Go to non-storybook Gemini page
- [ ] Verify extension doesn't crash
- [ ] No errors in console

**Test 6B: Network Failure**
- [ ] Stop backend (kill extraction-server.mjs)
- [ ] Trigger extraction
- [ ] Check console for error message
- [ ] Verify extension doesn't crash

**Test 6C: Empty Storybook**
- [ ] Generate 1-page story
- [ ] Verify extension handles gracefully
- [ ] At least 1 slide captured

---

## 🧪 TEST 7: Performance

**Purpose:** Verify acceptable performance

**Metrics:**
- Time to capture (start to POST): ___ seconds (target: <30s)
- Backend processing time: ___ seconds (target: <60s)
- Total time to video: ___ seconds (target: <120s)
- Extension memory usage: ___ MB (check in Task Manager)

---

## 🧪 TEST 8: Multiple Storybooks

**Purpose:** Verify extension handles multiple sessions

**Steps:**
1. [ ] Generate storybook #1 (capture + POST)
2. [ ] Navigate away
3. [ ] Generate storybook #2 (capture + POST)
4. [ ] Verify both processed separately

**Expected:**
- [ ] Two separate extraction directories
- [ ] No data mixing between storybooks
- [ ] Both POSTs successful

---

## 📊 FINAL CHECKLIST

### Must Pass:
- [ ] Backend endpoint works (TEST 1)
- [ ] Extension detects storybooks (TEST 2)
- [ ] End-to-end capture works (TEST 3)
- [ ] Assets are valid (TEST 4)

### Should Pass:
- [ ] Video renders (TEST 5 - if integrated)
- [ ] Error handling works (TEST 6)
- [ ] Performance acceptable (TEST 7)

### Nice to Have:
- [ ] Multiple storybooks work (TEST 8)

---

## 🐛 ISSUES FOUND

**Issue #1:**
- Description: ___
- Severity: Critical / High / Medium / Low
- Reproducible: Yes / No
- Workaround: ___

**Issue #2:**
- Description: ___
- Severity: Critical / High / Medium / Low
- Reproducible: Yes / No
- Workaround: ___

---

## 📋 TEST RESULTS SUMMARY

**Date:** _____  
**Tester:** _____  
**Tests Passed:** ___ / 8  
**Tests Failed:** ___ / 8  
**Critical Issues:** ___  
**Overall Status:** PASS / FAIL / PARTIAL

**Recommendation:**
- [ ] APPROVE for production
- [ ] APPROVE with known issues
- [ ] REJECT - critical issues found
- [ ] NEEDS MORE TESTING

**Notes:**
___

---

## 📞 SUPPORT

**If issues found:**
1. Check console logs (extension + backend)
2. Document exact steps to reproduce
3. Capture screenshots/recordings
4. Report to: CU2 (Cursor) or CC2 (Claude Code)

**Quick Debug Commands:**
```bash
# Check backend status
ps aux | grep extraction-server
lsof -i :4820

# Check backend logs
tail -f /path/to/backend/logs.txt

# Restart backend
pkill -f extraction-server
node extraction-server.mjs

# Reload extension
chrome://extensions → Click "Reload"
```

