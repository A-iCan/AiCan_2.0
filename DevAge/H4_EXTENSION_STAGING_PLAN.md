# H4: Chrome Extension - Staging Plan

## Objective
Load extension bundle in Chrome developer mode, verify all permissions work, test functionality, then prepare for Chrome Web Store submission.

## Current Status
- ❌ Previous test: Grep on source code for permission usage
- ❌ Evidence quality: Source analysis, NOT bundle/runtime verification
- 🟡 Classification: INTEGRATE (staging, Chrome DevTools verification required)

## Staging Architecture

### 1. Extension Structure (Current)
```
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/chrome-extension/
├── manifest.json          (Manifest v3, minimal permissions)
├── service_worker.js      (Background script)
├── content_script.js      (Injected into tabs)
├── popup.js              (Popup UI)
├── popup.html            (Popup template)
├── icons/                (Extension icons)
└── src/                  (Source code)
```

### 2. Manifest v3 Validation

**Current Permissions** (verified 2025-10-30):
```json
{
  "permissions": ["storage", "activeTab", "scripting"],
  "host_permissions": [
    "https://gemini.google.com/*",
    "https://*/*",
    "http://*/*"
  ]
}
```

**Principle of Least Privilege Check**:
- ✅ `storage`: Used for caching story state (content_script.js:21)
- ✅ `activeTab`: Used to inject into current tab
- ✅ `scripting`: Used for message passing
- ✅ `host_permissions`: Gemini.google.com target, wildcard for fallback

**Unused Permissions (removed in SVC 0.88 commit)**:
- ~~`notifications`~~ - Removed (never called)
- ~~`downloads`~~ - Removed (never used)
- ~~`offscreen`~~ - Removed (not needed)
- ~~`permissions`~~ - Removed (redundant)
- ~~`tabCapture`~~ - Removed (not audio/video capture)

### 3. Chrome DevTools Testing

#### 3a: Load Unpacked Extension
```bash
# Steps for manual testing:
1. Open chrome://extensions/
2. Enable "Developer mode" (toggle, top right)
3. Click "Load unpacked"
4. Select: /Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/chrome-extension/
5. Note extension ID assigned
```

#### 3b: Runtime Permission Verification

**Test 1: Storage API**
```javascript
// In DevTools Console (on chrome-extension:// URL)
chrome.storage.sync.set({test: 'value'}, () => {
  chrome.storage.sync.get(['test'], (result) => {
    console.log('Storage test:', result.test === 'value' ? '✅ PASS' : '❌ FAIL');
  });
});
```

**Test 2: Content Script Injection**
```javascript
// Navigate to https://gemini.google.com
// Check DevTools Console for "🎬 AiCan: Story Ready" message
// Expected: Red dot appears when story detected
```

**Test 3: Message Passing**
```javascript
// Service worker sends message to content script
chrome.tabs.query({url: "https://gemini.google.com/*"}, (tabs) => {
  if (tabs.length) {
    chrome.tabs.sendMessage(tabs[0].id,
      {type: "AICAN_STORY_READY?"},
      (response) => {
        console.log('Message test:', response.ready ? '✅ PASS' : '❌ FAIL');
      }
    );
  }
});
```

**Test 4: Scripting API**
```javascript
// Verify active tab can be scripted
chrome.scripting.executeScript({
  target: {tabId: currentTabId},
  function: () => {console.log('Script executed')}
});
```

### 4. Bundle Analysis

When packaged, verify:
- [ ] All JS is present (minified versions)
- [ ] No eval() or Function() dynamic code
- [ ] No external CDN dependencies
- [ ] Service worker registrations correct
- [ ] Content script paths correct
- [ ] Icon files included and referenced

**Command** (after packaging):
```bash
# Create extension.crx
npx crx create /Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/chrome-extension

# Analyze bundle
unzip -l extension.crx | grep -E "(\.js|\.json|\.html|\.png)"
```

### 5. Chrome Web Store Submission Checklist

#### Store Listing (Required)
- [ ] Extension name: "AiCan Rec — Auto Pipeline"
- [ ] Short description (132 chars max)
- [ ] Full description (4000 chars max)
- [ ] Category: "Productivity"
- [ ] Language: English
- [ ] Detailed item description
- [ ] Screenshots (4 required, 1280x800)
- [ ] Video demo (optional but recommended)
- [ ] Support email

#### Privacy & Compliance
- [ ] Privacy policy URL (required)
- [ ] Homepage URL
- [ ] Support email
- [ ] Permissions justified (PRIVACY_JUSTIFICATION.md exists)
- [ ] No tracking/analytics
- [ ] No personal data collection

#### Technical
- [ ] Manifest v3 compliant
- [ ] Content Security Policy correct
- [ ] No deprecated APIs
- [ ] No eval() or dynamic code
- [ ] Keyboard shortcuts documented
- [ ] Accessibility tested (WCAG 2.1 AA)

### 6. Test Scenarios

#### 6a: Basic Functionality
```
1. Load extension in Chrome
2. Navigate to https://gemini.google.com
3. Create Gemini story with 3+ images
4. Verify "🎬 AiCan: Story Ready" appears
5. Click banner to trigger pipeline (or test message)
6. Verify no console errors
```

#### 6b: Permission Usage
```
1. Storage: Save/retrieve state (click banner, refresh page, state persists)
2. ActiveTab: Auto-inject without user permission each time
3. Scripting: Message passing from service worker ↔ content script
4. Host permissions: Only match gemini.google.com + fallback
```

#### 6c: Edge Cases
```
1. Multiple tabs with Gemini stories open
2. Disable/re-enable extension
3. Update extension to newer version
4. Test in Incognito mode (check manifest allowlist)
5. Performance: No memory leaks, CPU spike
```

## Success Criteria

| Criteria | Target | Status |
|----------|--------|--------|
| Loads in Chrome unpacked | ✅ YES | PENDING |
| No permission errors | ✅ 0 | PENDING |
| Storage API works | ✅ PASS | PENDING |
| Content script injects | ✅ YES | PENDING |
| Message passing works | ✅ PASS | PENDING |
| All manifest settings valid | ✅ YES | PENDING |
| No console errors | ✅ CLEAN | PENDING |
| Chrome Web Store submission | ✅ ACCEPTED | PENDING |

## Deployment Steps

### Phase 1: Load Unpacked (5 min)
- Enable Developer Mode in chrome://extensions
- Load unpacked folder
- Verify extension ID appears

### Phase 2: Runtime Testing (10 min)
- Test each permission API call
- Verify message passing
- Check storage persistence

### Phase 3: Functional Testing (10 min)
- Navigate to Gemini.google.com
- Create test story
- Verify banner appears and works

### Phase 4: Chrome Web Store (Optional)
- Create listing
- Upload extension.crx
- Submit for review (~3 days)

## Real Testing Evidence

Will collect:
- [ ] Chrome DevTools screenshots (extension loaded)
- [ ] Console logs (permission verification results)
- [ ] Message passing test results
- [ ] Storage API test results
- [ ] Scripting API test results
- [ ] Chrome Web Store submission confirmation
- [ ] Review status (if submitted)

## Post-Staging Decision

✅ **IF ALL TESTS PASS**:
- Extension verified in Chrome runtime
- All permissions validated
- Functionality confirmed
- Ready for Web Store submission
- Reclassify H4 to DEPLOYED

❌ **IF ANY TEST FAILS**:
- Document failure reason
- Fix in source code
- Re-test before submission
- Do NOT submit to Web Store until all pass

---

**Testing Environment**: Chrome browser (local)
**Real Browser**: Chrome runtime, actual permissions
**Timeline**: 25 minutes total
**Evidence Quality**: HIGH (actual runtime, real permissions, functional test)
