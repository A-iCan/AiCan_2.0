# 🔧 Troubleshooting Guide

**Extension:** AiCan Read - Gemini Auto Capture v0.3.0  
**Last Updated:** October 29, 2025

---

## 🚨 COMMON ISSUES

### Issue #1: Extension Not Loading

**Symptoms:**
- Extension doesn't appear in `chrome://extensions`
- Load error when trying to load unpacked
- Gray icon in toolbar

**Causes & Solutions:**

**Cause 1: Manifest errors**
```bash
# Check manifest is valid JSON
cd /path/to/extension
cat manifest.json | jq .

# If error, fix JSON syntax
# Common: Missing comma, extra comma, wrong quotes
```

**Cause 2: Missing files**
```bash
# Verify all required files exist
ls -l manifest.json sw.js content.js
# All should show file sizes
```

**Cause 3: Chrome version too old**
- Manifest V3 requires Chrome 88+
- Update Chrome to latest version

---

### Issue #2: Extension Loaded But Not Working

**Symptoms:**
- Extension appears in list
- No console messages on Gemini pages
- No asset capture happening

**Debug Steps:**

**Step 1: Check service worker**
```
1. Go to chrome://extensions
2. Find "AiCan Read - Gemini Auto Capture"
3. Click "Service worker" link
4. Check console for errors
```

**Step 2: Check content script injection**
```
1. Go to gemini.google.com
2. Open DevTools (F12)
3. Look for [AiCan] messages in console
4. If none, content script not injected
```

**Step 3: Check permissions**
```
1. Open manifest.json
2. Verify permissions include: "debugger", "activeTab", "scripting", "storage"
3. Verify host_permissions include: "https://gemini.google.com/*"
```

---

### Issue #3: Assets Not Being Captured

**Symptoms:**
- Extension detects storybook
- But images/audio = 0 in manifest
- Console shows capture attempts but no success

**Causes & Solutions:**

**Cause 1: Debugger not attached**
```javascript
// Check service worker console for:
// "Debugger attached" message
// If missing, check if another debugger already attached
```

**Solution:**
```
1. Close all DevTools
2. Reload extension
3. Navigate to Gemini page again
4. Extension should attach debugger
```

**Cause 2: Wrong origins filtered**
```javascript
// Check sw.js ORIGINS set
const ORIGINS = new Set([
  'gemini.google.com',
  'clients6.google.com',
  'www.gstatic.com',
  'lh3.googleusercontent.com'
]);
// If assets from different origin, add to set
```

**Cause 3: Assets loaded before debugger attached**
```javascript
// Solution: Increase wait time
// Or reload page after debugger attached
```

---

### Issue #4: Text Extraction Failing

**Symptoms:**
- Images/audio captured OK
- But text = empty or wrong

**Causes & Solutions:**

**Cause 1: DOM structure changed**
```javascript
// Check content.js selectors
// Gemini might have updated their HTML

// Try in console:
document.querySelectorAll('p, div, span')
  .map(el => el.innerText)
  .filter(t => t && t.length > 50)
// If returns text, selectors work
```

**Cause 2: Text not loaded yet**
```javascript
// Add more wait time
// Or use MutationObserver (already implemented)
```

**Cause 3: Page number detection broken**
```javascript
// Check for "Page X of Y" element
[...document.querySelectorAll('*')]
  .find(el => /Page\s+\d+\s+of\s+\d+/.test(el.textContent))
// If null, detection logic needs update
```

---

### Issue #5: POST to Backend Failing

**Symptoms:**
- Assets captured successfully
- Console shows "POST failed" error
- Backend not receiving manifest

**Causes & Solutions:**

**Cause 1: Backend not running**
```bash
# Check backend status
ps aux | grep extraction-server
lsof -i :4820

# If not running, start it
cd /path/to/backend
node extraction-server.mjs
```

**Cause 2: Wrong BACKEND_URL**
```
1. Click extension icon
2. Click "Options"
3. Verify BACKEND_URL = http://localhost:4820/api/pipeline
4. Save if changed
```

**Cause 3: Endpoint not implemented**
```bash
# Test endpoint manually
curl -X POST http://localhost:4820/api/pipeline \
  -H "Content-Type: application/json" \
  -d '{"manifest":{"title":"Test","slides":[]}}'

# Should return 200, not 404
```

**Cause 4: CORS issues**
```javascript
// Backend needs to accept extension origin
// Add CORS headers:
res.setHeader('Access-Control-Allow-Origin', '*');
res.setHeader('Access-Control-Allow-Methods', 'POST');
res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
```

---

### Issue #6: Extension Crashes/Freezes

**Symptoms:**
- Extension stops responding
- Service worker shows "inactive"
- Have to reload extension

**Causes & Solutions:**

**Cause 1: Memory leak**
```javascript
// Check memory in Task Manager
// Chrome > Task Manager > Extension process
// If >500MB, might be leak

// Solution: Reload extension
// Report to developer
```

**Cause 2: Infinite loop**
```javascript
// Check service worker console
// Look for repeating messages
// Or frozen console

// Solution: Fix logic in sw.js or content.js
```

**Cause 3: Too many assets**
```javascript
// If storybook has 100+ pages
// Extension might overwhelm

// Solution: Add size limits in sw.js
// Or process in batches
```

---

### Issue #7: Data URIs Too Large

**Symptoms:**
- POST request fails
- Console: "Request entity too large"
- Backend rejects manifest

**Causes & Solutions:**

**Cause 1: Backend size limit**
```javascript
// Increase limit in backend
app.post('/api/pipeline', express.json({ limit: '50mb' }), ...)
// Default is 100kb, too small for base64 images
```

**Cause 2: Too many slides**
```javascript
// If storybook has 50+ pages with images
// Manifest could be 20-30MB

// Solution: Stream assets instead of single POST
// Or compress images before encoding
```

---

## 🔍 DEBUGGING TECHNIQUES

### Technique 1: Console Logging

**Service Worker:**
```javascript
// Add to sw.js
console.log('[AiCan Debug]', 'Event:', event);
console.log('[AiCan Debug]', 'State:', st);
```

**Content Script:**
```javascript
// Add to content.js
console.log('[AiCan Content]', 'Detected:', info);
```

### Technique 2: Check State

**Service Worker State:**
```javascript
// In service worker console:
console.log('All states:', S);
console.log('Tab state:', S.get(TAB_ID));
```

### Technique 3: Manual Triggers

**Force Export:**
```javascript
// In page console:
chrome.runtime.sendMessage({type: 'export:now'});
```

### Technique 4: Network Inspection

**CDP Responses:**
```javascript
// Check pending requests
console.log('Pending:', pending);

// Check captured assets
console.log('Assets:', state(tabId).assets);
```

---

## 📋 DIAGNOSTIC CHECKLIST

When reporting issues, provide:

- [ ] Extension version (from manifest.json)
- [ ] Chrome version (chrome://version)
- [ ] Backend status (running/not running)
- [ ] Backend port (4820 or other)
- [ ] Exact error messages (copy from console)
- [ ] Steps to reproduce (exact URL, actions)
- [ ] Screenshots (if visual issue)
- [ ] Console logs (service worker + page)

---

## 🛠️ QUICK FIXES

### Fix 1: Clean Reload
```
1. Go to chrome://extensions
2. Find extension
3. Click "Remove"
4. Click "Load unpacked"
5. Select extension folder
6. Test again
```

### Fix 2: Reset Storage
```javascript
// In service worker console:
chrome.storage.sync.clear();
chrome.storage.local.clear();
// Then reload extension
```

### Fix 3: Clear Tabs
```javascript
// In service worker console:
S.clear();
// Then navigate to new Gemini page
```

### Fix 4: Restart Backend
```bash
# Kill backend
pkill -f extraction-server

# Restart
cd /path/to/backend
node extraction-server.mjs &

# Verify
lsof -i :4820
```

---

## 🚑 EMERGENCY PROCEDURES

### Emergency 1: Extension Completely Broken

```
1. Remove extension (chrome://extensions)
2. Download fresh copy from repo
3. Reload unpacked
4. Reconfigure options
5. Test on simple storybook
```

### Emergency 2: Backend Corrupted

```bash
# Stop backend
pkill -f extraction-server

# Check for corrupt files
ls -lh /path/to/extractions/

# Clear corrupted extractions (if safe)
rm -rf /path/to/extractions/corrupt-*

# Restart backend
node extraction-server.mjs
```

### Emergency 3: Chrome Issues

```
1. Close all Chrome windows
2. Restart Chrome
3. Reload extension
4. Test in Incognito (if needed)
5. If still broken, reinstall Chrome
```

---

## 📞 GETTING HELP

### Self-Help Resources

1. **Extension README:** Check for known issues
2. **Test script:** Run `./test-extension.sh`
3. **This guide:** Search for your issue above

### Team Help

**For extension issues:**
- Contact: CU2 (Cursor)
- Via: Bus message or document
- Include: Diagnostic checklist

**For backend issues:**
- Contact: CC2 (Claude Code)
- Via: Bus message
- Include: Backend logs

**For urgent issues:**
- Post to bus with `priority: "P0"`
- Include full diagnostic info
- Tag multiple team members

---

## 📝 KNOWN ISSUES

### Known Issue #1: Text Duplication
**Status:** Being fixed in Stream 2  
**Workaround:** Accept for now, will be fixed  
**ETA:** Week 2-3

### Known Issue #2: Blob-only Audio
**Status:** Edge case, rare  
**Workaround:** Extension might miss these  
**ETA:** Future enhancement

### Known Issue #3: file:// URLs
**Status:** MV3 limitation  
**Workaround:** Use http/https viewer  
**ETA:** Alternative approach in consolidation

---

## 🔄 REPORTING NEW ISSUES

**Format:**
```markdown
## Issue: [Short Description]

**Symptoms:**
- What you see
- What's broken

**Steps to Reproduce:**
1. Do this
2. Then this
3. See error

**Expected:**
What should happen

**Actual:**
What actually happens

**Environment:**
- Extension version: 0.3.0
- Chrome version: 120.0.6099.109
- Backend status: Running/Not running
- OS: macOS/Windows/Linux

**Logs:**
```
[Paste console logs here]
```

**Status:** NEW
```

**Post to:** Bus or GitHub issue

---

**Need help? Check FAQ first, then contact team!** 🚀

