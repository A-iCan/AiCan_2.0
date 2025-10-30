# AiCan Storybook Extension - Testing Guide

## 🎯 Testing Objective

Validate that the AiCan Storybook Extension functions correctly in a real browser environment before deploying to Gumroad.

---

## Prerequisites

- Chrome browser (latest version)
- DevTools (press F12)
- Gemini account access
- Extension package: `/tmp/aican-read-extension-v1.0.zip`

---

## Part 1: Load Extension in Chrome

### Step 1: Extract the Extension Package
```bash
cd /tmp
unzip -q aican-read-extension-v1.0.zip -d aican-extension-test
cd aican-extension-test
ls -la
```

Expected output: Should show `.next/`, `public/`, `package.json`

### Step 2: Open Chrome Extensions Page
1. Open Chrome
2. Go to: `chrome://extensions/`
3. Toggle **Developer mode** (top right corner)
4. Click **Load unpacked**

### Step 3: Select Extension Directory
- Navigate to: `/tmp/aican-extension-test/.next`
- Click **Select Folder**

### Expected Result
- Extension should appear in list
- Extension ID: (alphanumeric string)
- Status: **Enabled**
- Icons: Should display correctly

---

## Part 2: Verify Extension Installation

### Step 1: Check Chrome Extension Icon
- Look at top-right of Chrome
- Should see AiCan extension icon
- Click it to see extension popup

### Step 2: Open Extension Details
1. Go back to `chrome://extensions/`
2. Click on your extension
3. Check:
   - ✅ Extension ID (note this)
   - ✅ Version: 1.0.0
   - ✅ Permissions listed
   - ✅ Host permissions: gemini.google.com

### Step 3: Check Console for Errors
1. Go to `chrome://extensions/`
2. Find your extension
3. Click **Details**
4. Scroll to **Inspect views**
5. Click **service_worker**
6. Watch console for any errors

**Expected**: No red errors, just regular logs

---

## Part 3: Test on Gemini Page

### ⚠️ CRITICAL: Use the CORRECT Page!

❌ **WRONG**: `gemini.google.com/share/` (read-only)
✅ **RIGHT**: `gemini.google.com/app` (active creation)

### Step 1: Navigate to Correct Page
```
https://gemini.google.com/app
```

### Step 2: Open DevTools
Press `F12` to open Developer Tools

### Step 3: Set Up Console Filtering
1. Go to **Console** tab
2. Find the **Filter** box (usually top right)
3. Type: `[AiCan]`
4. Press Enter

This filters console to show ONLY extension logs

### Step 4: Clear Console
- Click the **🚫** icon (clear button)
- Start with clean slate

### Step 5: Create a Storybook
In the Gemini prompt at bottom, type:
```
Create a 3-page story about a robot exploring space
```

Click the send button (paper airplane icon)

### Step 6: WATCH CONSOLE in Real-Time

You should see logs like:
```
[AiCan] Content script loaded on: gemini.google.com
[AiCan SW] Debugger attached to tab 123
[AiCan SW] H001: Keep-alive pinging
[AiCan SW] H002: Debugger auto-reattach
[AiCan SW] H003: Message queue processing
[AiCan SW] H004: URL validation (pass)
[AiCan SW] H005: Asset check (3 images, 1 audio)
[AiCan SW] Sending manifest...
```

### Step 7: Monitor Network Tab
1. Click **Network** tab
2. Filter to **Fetch/XHR**
3. Look for POST request to backend
4. Expected status: **200** (success), **404** (backend down), or **413** (size limit)

### Step 8: Wait for Completion
- Let Gemini finish generating (usually 30-60 seconds)
- Watch for all logs to complete
- Note any errors in red

---

## Part 4: Expected Test Results

### ✅ Success Indicators

All of these should appear in console:
```
✅ [AiCan] Content script loaded
✅ [AiCan SW] Debugger attached
✅ [AiCan SW] H001: Keep-alive
✅ [AiCan SW] H002: Auto-reattach
✅ [AiCan SW] H003: Message queue
✅ [AiCan SW] H004: URL validation
✅ [AiCan SW] H005: Asset check
✅ [AiCan SW] Sending manifest
✅ Network POST status: 200 (or 404 if backend not running)
```

### ❌ Failure Indicators

**If you see:**

| Issue | Cause | Fix |
|-------|-------|-----|
| No `[AiCan]` logs | Extension not loaded | Reload extension (F5 on extensions page) |
| `[AiCan]` but no `[AiCan SW]` | Service worker not waking | Restart extension: Disable/Enable on extensions page |
| 413 Payload Too Large | Asset size exceeds limit | Expected - CC1 can implement streaming |
| 404 Not Found | Backend not running | Start backend service on port 4820 |
| `Error: Debugger detach` | Debugger lost connection | H002 should auto-reattach automatically |

---

## Part 5: Detailed Test Cases

### Test Case 1: Basic Extension Loading
**Objective**: Verify extension loads without errors

**Steps**:
1. Navigate to `chrome://extensions/`
2. Verify extension appears and is enabled
3. Check Service Worker logs for errors

**Expected Result**: ✅ Extension listed, no red errors

---

### Test Case 2: Content Script Injection
**Objective**: Verify content script injects into page

**Steps**:
1. Go to `gemini.google.com/app`
2. Open Console
3. Paste: `console.log('Current page:', window.location.href)`
4. Press Enter

**Expected Result**: ✅ Logs show `gemini.google.com/app`

---

### Test Case 3: Debugger Attachment
**Objective**: Verify debugger attaches during storybook creation

**Steps**:
1. Open Console on Gemini page
2. Filter to `[AiCan SW]`
3. Create storybook
4. Look for: `[AiCan SW] Debugger attached to tab XXX`

**Expected Result**: ✅ Debugger attachment logged within 5 seconds

---

### Test Case 4: Asset Capture
**Objective**: Verify assets are captured

**Steps**:
1. Watch console during storybook generation
2. Look for: `[AiCan SW] H005: Asset check`
3. Should show image and audio counts

**Expected Result**: ✅ Shows "Images: 3, Audio: 1" (or similar)

---

### Test Case 5: Manifest Upload
**Objective**: Verify manifest is sent to backend

**Steps**:
1. Open Network tab
2. Filter to Fetch/XHR
3. Create storybook
4. Look for POST request
5. Check response status and body

**Expected Result**: ✅ POST request visible, status 200 or 404 or 413

---

## Part 6: Troubleshooting Guide

### Problem: No Console Logs Appearing

**Diagnosis Steps**:
1. Is page `gemini.google.com/app`? (NOT `/share/`)
2. Is extension enabled? (Check `chrome://extensions/`)
3. Is Service Worker running? (Check Inspector)

**Solutions**:
- [ ] Navigate to correct page: `gemini.google.com/app`
- [ ] Hard refresh: `Cmd+Shift+R`
- [ ] Reload extension: Disable/Enable on extensions page
- [ ] Restart Chrome completely

---

### Problem: Service Worker Logs Empty

**Cause**: Service worker not waking up to page updates

**Solution**:
1. Go to `chrome://extensions/`
2. Find your extension
3. Click **Details**
4. Scroll down to **Inspect views**
5. Click **service_worker**
6. Keep this window open while testing

---

### Problem: 413 Payload Too Large Error

**Cause**: Asset bundle exceeds server limit

**Status**: Expected behavior - CC1 can implement streaming

**Workaround**: Test with smaller storybook (1-2 pages)

---

### Problem: 404 Not Found Error

**Cause**: Backend not running or wrong port

**Check**:
```bash
# Is backend running?
lsof -i :4820
```

If no output, backend is not running

---

## Part 7: Test Report Template

Use this to document your test results:

```
TEST EXECUTION REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Date: [DATE]
Tester: [YOUR NAME]
Chrome Version: [VERSION]

EXTENSION LOADING:
[ ] Extension appears in chrome://extensions/
[ ] Extension enabled without errors
[ ] Service Worker shows no red errors

PAGE DETECTION:
[ ] Navigated to gemini.google.com/app (NOT /share/)
[ ] Console shows window.location correct
[ ] Chrome icon shows extension loaded

STORYBOOK CREATION:
[ ] Created test storybook (3-page robot story)
[ ] Storybook generated successfully
[ ] All pages rendered

CONSOLE LOGGING:
[ ] [AiCan] Content script loaded ✓/✗
[ ] [AiCan SW] Debugger attached ✓/✗
[ ] [AiCan SW] H001 Keep-alive ✓/✗
[ ] [AiCan SW] H002 Auto-reattach ✓/✗
[ ] [AiCan SW] H003 Message queue ✓/✗
[ ] [AiCan SW] H004 URL validation ✓/✗
[ ] [AiCan SW] H005 Asset check ✓/✗

NETWORK:
[ ] POST request visible in Network tab
[ ] Status code: [200/404/413/other]
[ ] Response contains JSON

OVERALL RESULT:
✅ PASS / ⚠️ PARTIAL / ❌ FAIL

Notes:
[YOUR OBSERVATIONS]
```

---

## Part 8: Quick Test Checklist

For quick testing, use this checklist:

- [ ] Extension loads on `chrome://extensions/`
- [ ] Navigate to `gemini.google.com/app`
- [ ] Filter console to `[AiCan]`
- [ ] Create test storybook
- [ ] See `[AiCan SW] Debugger attached` in console
- [ ] See POST request in Network tab
- [ ] No red errors in console

**If all checked**: ✅ **EXTENSION WORKING**

---

## Part 9: Next Steps After Testing

### If Testing Passes ✅
1. Document results
2. Report success on coordination bus
3. Proceed with Gumroad deployment
4. Set pricing and publish

### If Testing Fails ❌
1. Document specific failure
2. Check troubleshooting guide
3. Report issue on coordination bus
4. CC1 and CU2 will investigate

---

## Support

If you encounter issues during testing:

1. **Check console logs** - Filter to `[AiCan]` for extension-specific logs
2. **Check Network tab** - Look for POST requests and status codes
3. **Restart extension** - Disable/Enable on `chrome://extensions/`
4. **Report findings** - Document exactly what you see and post to coordination bus

Team members ready to help:
- **CC**: Build system and technical issues
- **CC1**: Streaming upload (if 413 errors)
- **CU2**: Extension debugging support

---

**Last Updated**: 2025-10-29
**Status**: Ready for testing
**Package**: `/tmp/aican-read-extension-v1.0.zip`
