# 🧪 Chrome Extension Testing Guide - AiCan Rec v1.2.2

**Extension:** AiCan Rec (Screen/Video Recorder)  
**Version:** v1.2.2  
**Source:** `/Users/nguythe/DevAge/chrome-extension/`  
**Test Date:** October 27, 2025

---

## 📋 PRE-FLIGHT CHECKLIST

Before loading the extension, verify:

- [ ] Chrome browser installed (v120+)
- [ ] Developer mode available
- [ ] Extension source files present
- [ ] manifest.json valid
- [ ] All required files exist

---

## 🚀 INSTALLATION STEPS

### Method 1: Load Unpacked Extension (Recommended for Testing)

1. **Open Chrome Extensions Page**
   ```
   Navigate to: chrome://extensions/
   Or: Menu > Extensions > Manage Extensions
   ```

2. **Enable Developer Mode**
   - Toggle "Developer mode" in top-right corner
   - This reveals "Load unpacked" button

3. **Load Extension**
   - Click "Load unpacked"
   - Navigate to: `/Users/nguythe/DevAge/chrome-extension/`
   - Click "Select"

4. **Verify Installation**
   - Extension should appear in list
   - Extension ID will be generated
   - Icon should appear in toolbar

### Method 2: Load from ZIP (Alternative)

1. **Extract ZIP**
   ```bash
   cd /Users/nguythe/DevAge
   unzip -q aican-rec-v1.2.2.zip -d /tmp/aican-test
   ```

2. **Follow Method 1 steps** but select `/tmp/aican-test/`

---

## 🧪 FUNCTIONAL TESTS

### Test 1: Extension Loads Successfully ✓

**Steps:**
1. Load extension via Method 1
2. Check for errors in Extensions page

**Expected:**
- ✅ No errors shown
- ✅ Extension icon visible in toolbar
- ✅ Status shows "Enabled"

**Verification:**
```bash
# Check console for errors
# Open: chrome://extensions/ > AiCan Rec > Details > Inspect views: service worker
```

---

### Test 2: Popup Opens ✓

**Steps:**
1. Click extension icon in toolbar
2. Popup should open

**Expected:**
- ✅ Popup window appears
- ✅ UI loads without errors
- ✅ Shows either "Activate" or "Usage" section
- ✅ No console errors (F12 in popup)

**Verify Elements:**
- [ ] License activation section (if first use)
- [ ] OR Usage controls (if dev mode / licensed)
- [ ] Start button
- [ ] Stop button
- [ ] Dev mode toggle
- [ ] Export telemetry button

---

### Test 3: Dev Mode Activation ✓

**Steps:**
1. Open popup
2. If in "Activate" view, click "Enable Dev Mode"
3. OR toggle "Dev Mode" switch in usage view

**Expected:**
- ✅ Status changes to "Dev Mode"
- ✅ Usage controls become visible
- ✅ No license required for testing

**Storage Check:**
```javascript
// In popup console:
chrome.storage.local.get(['devMode'], (result) => {
  console.log('Dev Mode:', result.devMode);
});
```

---

### Test 4: Recording Start/Stop ✓

**Steps:**
1. Ensure dev mode enabled
2. Navigate to test page: `https://example.com`
3. Click extension icon
4. Click "Start" button
5. Wait 5 seconds
6. Click "Stop" button

**Expected:**
- ✅ Start button triggers recording
- ✅ Service worker receives message
- ✅ Content script injected (or already present)
- ✅ Stop button stops recording
- ✅ Download dialog appears (WebM file)

**Console Checks:**
```javascript
// In service worker console (chrome://extensions/ > Inspect views)
// Look for:
[AiCan] popup message handling
[AiCan] Content script injected
[AiCan] Start message sent
[AiCan] Stop message sent
```

---

### Test 5: URL Parameter Hook ✓

**Steps:**
1. Navigate to: `https://example.com?aican_run=1`
2. Wait for page to load completely

**Expected:**
- ✅ Service worker detects `?aican_run=1` parameter
- ✅ Automatic recording starts
- ✅ Badge or notification indicates recording

**Service Worker Logs:**
```
[AiCan] Trigger detected on https://example.com?aican_run=1
[AiCan] License check...
[AiCan] Start message sent to content script
```

---

### Test 6: Telemetry Collection ✓

**Steps:**
1. Perform several actions (start/stop recording)
2. Open popup
3. Click "Export Telemetry" button

**Expected:**
- ✅ JSON file downloads
- ✅ Contains event logs with timestamps
- ✅ Includes: extension_installed, capture_start, capture_complete, etc.

**Sample Telemetry:**
```json
[
  {
    "event": "capture_start",
    "tab_id": 123,
    "url": "https://example.com",
    "timestamp": "2025-10-27T08:45:00Z"
  },
  {
    "event": "capture_complete",
    "duration_ms": 5000,
    "success": true,
    "timestamp": "2025-10-27T08:45:05Z"
  }
]
```

---

### Test 7: Heartbeat Monitoring ✓

**Steps:**
1. Leave extension active for 10 minutes
2. Check service worker console

**Expected:**
- ✅ Heartbeat logs every 5 minutes
- ✅ Service worker stays alive (MV3 event-driven)
- ✅ No crashes or restarts

**Console Output:**
```
[AiCan] Initial heartbeat sent: heartbeat_12345
[AiCan] Heartbeat OK: heartbeat_12346
[AiCan] Heartbeat OK: heartbeat_12347
```

---

### Test 8: License Verification (Optional) ✓

**Steps:**
1. Disable dev mode
2. Enter test license key (or leave empty)
3. Click "Activate"

**Expected:**
- ⚠️ If no key: Still works (fail-open for dev)
- ⚠️ If invalid key: Warning but still works (fail-open)
- ✅ If valid key: "Valid (verified)" status

**Note:** Current implementation is fail-open for testing. Production should be fail-closed.

---

## 🐛 COMMON ISSUES & FIXES

### Issue 1: Extension Won't Load

**Symptoms:**
- "Manifest file is missing or unreadable"
- "Invalid manifest"

**Fixes:**
```bash
# Verify manifest.json is valid
cd /Users/nguythe/DevAge/chrome-extension
cat manifest.json | python3 -m json.tool

# Check file permissions
ls -la manifest.json
```

---

### Issue 2: Service Worker Crashes

**Symptoms:**
- "Service worker (Inactive)"
- No logs in service worker console

**Fixes:**
1. Click "Errors" button in chrome://extensions/
2. Check for syntax errors
3. Reload extension (click refresh icon)
4. Check background script: `src/background/sw.js`

---

### Issue 3: Recording Doesn't Start

**Symptoms:**
- Click "Start" but nothing happens
- No download after "Stop"

**Debug:**
```javascript
// In service worker console:
chrome.tabs.query({ active: true, lastFocusedWindow: true }, (tabs) => {
  console.log('Active tab:', tabs[0]);
  chrome.tabs.sendMessage(tabs[0].id, { type: 'AICAN_START' }, (response) => {
    console.log('Response:', response);
  });
});
```

**Common Causes:**
- Content script not injected
- Permissions issue (blocked by CSP)
- Tab URL not http/https (chrome://, file://, etc.)

---

### Issue 4: Content Script Not Injecting

**Symptoms:**
- Error: "Could not establish connection"
- No response from content script

**Fixes:**
1. Check host_permissions in manifest.json
2. Verify content script path: `src/content/main.js`
3. Check if page blocks content scripts (CSP)
4. Try manual injection from service worker

---

### Issue 5: Popup Doesn't Open

**Symptoms:**
- Click icon, nothing happens
- Console errors in popup

**Fixes:**
1. Check popup.html path in manifest.json
2. Open popup console (right-click extension > Inspect popup)
3. Look for JavaScript errors
4. Verify popup.js is loaded

---

## 📊 TEST RESULTS LOG

### Test Execution Record

| Test # | Test Name | Status | Notes | Timestamp |
|--------|-----------|--------|-------|-----------|
| 1 | Extension Loads | ⏳ Pending | | |
| 2 | Popup Opens | ⏳ Pending | | |
| 3 | Dev Mode | ⏳ Pending | | |
| 4 | Recording | ⏳ Pending | | |
| 5 | URL Hook | ⏳ Pending | | |
| 6 | Telemetry | ⏳ Pending | | |
| 7 | Heartbeat | ⏳ Pending | | |
| 8 | License | ⏳ Pending | | |

---

## 🔍 VERIFICATION COMMANDS

### Check Extension Files

```bash
# List all extension files
cd /Users/nguythe/DevAge/chrome-extension
find . -type f ! -path "*/node_modules/*" ! -path "*/archive/*" ! -path "*/.DS_Store"

# Verify manifest version
cat manifest.json | grep '"version"'

# Check file sizes
ls -lh *.js *.html
ls -lh src/background/*.js
ls -lh src/content/*.js
```

### Validate Manifest

```bash
# Pretty-print and validate JSON
cd /Users/nguythe/DevAge/chrome-extension
python3 << 'EOF'
import json
with open('manifest.json', 'r') as f:
    manifest = json.load(f)
    print(f"Extension: {manifest['name']}")
    print(f"Version: {manifest['version']}")
    print(f"Manifest V{manifest['manifest_version']}")
    print(f"Permissions: {len(manifest['permissions'])}")
    print(f"Host Permissions: {len(manifest.get('host_permissions', []))}")
EOF
```

---

## 📋 SUCCESS CRITERIA

Extension passes if:

- ✅ Loads without errors in chrome://extensions/
- ✅ Popup opens and displays correctly
- ✅ Dev mode can be enabled
- ✅ Recording starts and stops
- ✅ WebM file downloads after recording
- ✅ Telemetry exports as JSON
- ✅ No console errors in normal operation
- ✅ Service worker remains active

**Minimum Pass Rate:** 7/8 tests (87.5%)

---

## 🚀 NEXT STEPS AFTER TESTING

### If Tests Pass ✅

1. Document test results in this file
2. Update TRACK_1_TEST_RESULTS.md
3. Test on multiple websites (5+)
4. Test edge cases (long recordings, errors)
5. Ready for production use

### If Tests Fail ❌

1. Document failures
2. Debug issues using console logs
3. Fix code in source files
4. Reload extension (click refresh in chrome://extensions/)
5. Retest failed scenarios

---

## 📞 HELP & DEBUGGING

### Service Worker Console

1. Go to: `chrome://extensions/`
2. Find "AiCan Rec"
3. Click "Inspect views: service worker"
4. Console shows all background script logs

### Popup Console

1. Right-click extension icon
2. Select "Inspect popup"
3. Console shows popup script logs

### Content Script Console

1. Open DevTools on any page (F12)
2. Content script logs appear in page console
3. Look for `[AiCan]` prefixed messages

---

**Test Guide Version:** 1.0  
**Last Updated:** 2025-10-27  
**Extension Version:** v1.2.2  
**Ready to test!** 🧪

