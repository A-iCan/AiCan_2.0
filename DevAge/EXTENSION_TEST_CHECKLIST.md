# ✅ AiCan Rec Extension - Quick Test Checklist

**Version:** v1.2.2  
**Test Date:** _________  
**Tester:** _________

---

## 🚀 INSTALLATION (5 min)

- [ ] **Open Chrome extensions page** (`chrome://extensions/`)
- [ ] **Enable Developer Mode** (toggle in top-right)
- [ ] **Click "Load unpacked"**
- [ ] **Select folder:** `/Users/nguythe/DevAge/chrome-extension/`
- [ ] **Verify:** Extension appears with no errors
- [ ] **Verify:** Extension icon visible in toolbar

**Notes:** _________________________________

---

## 🧪 BASIC TESTS (10 min)

### Test 1: Popup Opens
- [ ] Click extension icon in toolbar
- [ ] Popup window opens
- [ ] UI displays correctly (no broken images/layout)
- [ ] No console errors (right-click popup > Inspect)

**Status:** ⬜ Pass  ⬜ Fail  
**Notes:** _________________________________

---

### Test 2: Dev Mode Activation
- [ ] In popup, click "Enable Dev Mode" (if in activation screen)
- [ ] OR toggle "Dev Mode" switch (if in usage screen)
- [ ] Status shows "Dev Mode"
- [ ] Usage controls become visible

**Status:** ⬜ Pass  ⬜ Fail  
**Notes:** _________________________________

---

### Test 3: Recording Test (Basic)
- [ ] Open test page: `https://example.com`
- [ ] Click extension icon
- [ ] Click "Start" button
- [ ] **Expected:** Recording indication (badge/icon change)
- [ ] Wait 5 seconds
- [ ] Click "Stop" button
- [ ] **Expected:** Download dialog for .webm file
- [ ] **Verify:** File downloads and plays correctly

**Status:** ⬜ Pass  ⬜ Fail  
**File downloaded:** ⬜ Yes  ⬜ No  
**File size:** _______ KB  
**Playable:** ⬜ Yes  ⬜ No  
**Notes:** _________________________________

---

### Test 4: Service Worker Check
- [ ] Go to `chrome://extensions/`
- [ ] Find AiCan Rec extension
- [ ] Click "Inspect views: service worker"
- [ ] Console opens with service worker logs
- [ ] Look for initialization message: `[AiCan] Service worker initialized`
- [ ] **No errors** in console

**Status:** ⬜ Pass  ⬜ Fail  
**Errors found:** _________________________________

---

### Test 5: URL Parameter Hook
- [ ] Navigate to: `https://example.com?aican_run=1`
- [ ] Page loads completely
- [ ] Check service worker console for: `[AiCan] Trigger detected`
- [ ] Recording should auto-start (if dev mode enabled)

**Status:** ⬜ Pass  ⬜ Fail  
**Notes:** _________________________________

---

## 🔍 ADVANCED TESTS (Optional - 15 min)

### Test 6: Multiple Tabs
- [ ] Open 3 tabs with different websites
- [ ] Try recording in each tab
- [ ] Verify recording works on different sites

**Status:** ⬜ Pass  ⬜ Fail  
**Sites tested:** _________________________________

---

### Test 7: Telemetry Export
- [ ] Perform 2-3 recordings
- [ ] Open popup
- [ ] Click "Export Telemetry" button
- [ ] JSON file downloads
- [ ] Open file and verify it contains events

**Status:** ⬜ Pass  ⬜ Fail  
**Events found:** _________________________________

---

### Test 8: Long Recording
- [ ] Start recording
- [ ] Let run for 30+ seconds
- [ ] Stop recording
- [ ] Verify file downloads and plays correctly

**Status:** ⬜ Pass  ⬜ Fail  
**Duration:** _______ seconds  
**File size:** _______ MB  

---

## 📊 TEST SUMMARY

**Tests Passed:** _____ / 8  
**Pass Rate:** _____ %  
**Critical Issues:** _________________________________  
**Minor Issues:** _________________________________  

---

## 🐛 ISSUES FOUND

### Issue 1
**Severity:** ⬜ Critical  ⬜ Major  ⬜ Minor  
**Description:** _________________________________  
**Steps to reproduce:** _________________________________  

### Issue 2
**Severity:** ⬜ Critical  ⬜ Major  ⬜ Minor  
**Description:** _________________________________  
**Steps to reproduce:** _________________________________  

---

## ✅ FINAL VERDICT

**Extension Status:**  
⬜ PRODUCTION READY (7-8 tests passed)  
⬜ NEEDS FIXES (4-6 tests passed)  
⬜ MAJOR ISSUES (0-3 tests passed)  

**Recommendation:** _________________________________

---

## 📝 ADDITIONAL NOTES

_________________________________  
_________________________________  
_________________________________  

---

**Test completed:** ___________  
**Signature:** ___________

