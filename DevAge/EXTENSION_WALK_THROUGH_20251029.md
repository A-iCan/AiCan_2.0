# 🔧 CHROME EXTENSION WALK-THROUGH - Complete Step-by-Step

**Extension Name:** AiCan Auto-Extract
**Manifest Version:** 3 (Modern Chrome Extension)
**Purpose:** Auto-detect Gemini Storybook URLs and extract media

---

## 📋 OVERVIEW - How It Works

```
User visits Gemini page
    ↓
Content script loads (content.js)
    ↓
Auto-detects URL with regex pattern
    ↓
Sends message to Service Worker (sw.js)
    ↓
Service Worker calls backend API (localhost:4820)
    ↓
Backend extracts images, audio, text
    ↓
Service Worker updates badge and notification
    ↓
User sees ⏳ → ✓ badge change
```

---

## 📁 FILE STRUCTURE

```
aican-auto-extract/
├── manifest.json       ← Extension configuration
├── content.js          ← Runs on Gemini pages (auto-detection)
├── sw.js              ← Service Worker (message handling)
├── popup.html         ← Extension popup UI
├── popup.js           ← Popup interaction logic
└── docs/              ← Testing and debugging guides
```

---

## 🔑 KEY CONCEPTS

### 1. Manifest (manifest.json)
**What it is:** Blueprint for the extension
**Location:** Lines 1-31

**Key permissions:**
```json
"permissions": [
  "storage",           // Can store data
  "activeTab",         // Access to active tab
  "scripting",         // Can execute scripts
  "notifications",     // Can show notifications
  "tabs"               // Can read tab info
]
```

**Host permissions:**
```json
"host_permissions": [
  "https://gemini.google.com/*",  // Can run on Gemini
  "http://localhost:4820/*"        // Can call backend API
]
```

**Content script:**
```json
"content_scripts": [{
  "matches": ["https://gemini.google.com/*"],  // Only on Gemini
  "js": ["content.js"],                        // What to load
  "run_at": "document_start"                   // When to load
}]
```

**Service worker:**
```json
"background": {
  "service_worker": "sw.js"  // Handles background tasks
}
```

**Action (popup):**
```json
"action": {
  "default_popup": "popup.html",      // Click extension icon
  "default_title": "AiCan Auto-Extract"
}
```

---

## 📍 CONTENT SCRIPT (content.js) - Runs on Gemini Pages

### Purpose
- Detect when user is on a Gemini storybook
- Extract the URL
- Send message to service worker

### Lines 1-13: Logging and URL Detection

```javascript
console.log('[AiCan] Content script loaded on:', window.location.href);

function getCurrentURL() {
  const match = window.location.href.match(/gemini\.google\.com\/(share|chat)\/([a-zA-Z0-9]+)/);
  // Pattern explanation:
  // /gemini\.google\.com\/ - matches literal "gemini.google.com/"
  // (share|chat)            - matches EITHER "/share/" OR "/chat/"
  // \/([a-zA-Z0-9]+)        - captures the ID (alphanumeric characters)
```

**Examples of URLs that match:**
```
https://gemini.google.com/share/b3c73940a8ed        ✅ MATCH
https://gemini.google.com/chat/xyz123               ✅ MATCH
https://gemini.google.com/gem/storybook/abc         ❌ NO MATCH
https://example.com/share/something                 ❌ NO MATCH (wrong domain)
```

### Lines 15-34: Send Message to Service Worker

```javascript
function sendToBackground(url) {
  console.log('[AiCan] Sending to background:', url);
  try {
    chrome.runtime.sendMessage({
      type: 'AUTO_EXTRACT',    // Type of message
      url: url,                // URL to extract
      timestamp: Date.now()    // When sent
    }, (response) => {
      // This callback fires when service worker responds
      if (chrome.runtime.lastError) {
        console.error('[AiCan] Chrome error:', chrome.runtime.lastError);
      } else if (response) {
        console.log('[AiCan] Background response:', response);
      }
    });
  } catch (error) {
    console.error('[AiCan] Error sending message:', error);
  }
}
```

**Flow:**
1. Create message object with type, url, timestamp
2. Send via `chrome.runtime.sendMessage()`
3. Wait for response from service worker
4. Log success or error

### Lines 36-42: Immediate Check (On Script Load)

```javascript
// Check immediately when script loads
const immediateURL = getCurrentURL();
if (immediateURL) {
  console.log('[AiCan] Found URL immediately, sending...');
  sendToBackground(immediateURL);
}
```

**Why this?** Content script runs at `document_start`, which is EARLY. If user is already on a Gemini page, this detects it immediately.

### Lines 44-54: Detect on Page Load

```javascript
window.addEventListener('load', () => {
  console.log('[AiCan] Page load event fired');
  const url = getCurrentURL();
  if (url) {
    console.log('[AiCan] Load: Detected URL:', url);
    sendToBackground(url);
  }
});
```

**Why?** Page load fires when DOM is fully ready. Another chance to detect if first check missed it.

### Lines 56-64: Detect During Document Load

```javascript
if (document.readyState === 'loading') {
  console.log('[AiCan] Document still loading, checking for URL...');
  const url = getCurrentURL();
  if (url) {
    console.log('[AiCan] Early: Detected URL:', url);
    sendToBackground(url);
  }
}
```

**Why?** Catches pages that load synchronously without explicit events.

### Lines 66-79: Detect URL Changes

```javascript
let lastUrl = window.location.href;
setInterval(() => {
  if (window.location.href !== lastUrl) {
    console.log('[AiCan] URL changed to:', window.location.href);
    lastUrl = window.location.href;
    const url = getCurrentURL();
    if (url) {
      console.log('[AiCan] URL change: Detected URL:', url);
      sendToBackground(url);
    }
  }
}, 1000);  // Check every 1 second
```

**Why?** Gemini uses client-side navigation. URL changes without page reload. This detects those SPA (Single Page App) navigation events.

### Lines 81-93: Detect Share Button Clicks

```javascript
document.addEventListener('click', (e) => {
  if (e.target && (e.target.innerText?.includes('Share') ||
                   e.target.closest('[aria-label*="Share"]'))) {
    console.log('[AiCan] Share button clicked');
    setTimeout(() => {
      const url = getCurrentURL();
      if (url) {
        console.log('[AiCan] Share: Detected URL:', url);
        sendToBackground(url);
      }
    }, 500);  // Wait 500ms for URL to update
  }
});
```

**Why?** When user clicks "Share", the URL changes. This detects that click event and extracts the new URL after waiting for it to update.

---

## 🎛️ SERVICE WORKER (sw.js) - Handles Messages and API Calls

### Purpose
- Receive messages from content script
- Call backend API
- Update badge and notifications
- Track extraction status

### Lines 1-51: Message Listener

```javascript
console.log('[AiCan SW] Service worker started');

const STATE = new Map();  // Store tab → {url, status, manifest}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  // This fires every time content.js sends a message

  try {
    if (msg.type === 'AUTO_EXTRACT') {
      // AUTO_EXTRACT message from content.js

      // Get tab ID (where message came from)
      let tabId = null;
      if (sender && sender.tab && sender.tab.id) {
        tabId = sender.tab.id;
      } else if (msg.tabId) {
        tabId = msg.tabId;  // Fallback if sender.tab missing
      }

      if (tabId && msg.url) {
        // Valid message, start extraction
        console.log('[AiCan SW] Starting extraction for tab', tabId);
        handleExtraction(tabId, msg.url);
        sendResponse({ status: 'queued', tabId });  // Tell content.js we got it
      } else {
        sendResponse({ status: 'error', error: 'Missing data' });
      }
    }

    if (msg.type === 'GET_STATUS') {
      // Popup asking for current status

      const tabId = msg.tabId || (sender && sender.tab && sender.tab.id);
      if (tabId) {
        const state = STATE.get(tabId) || { status: 'idle' };
        sendResponse(state);  // Send current state to popup
      }
    }
  } catch (error) {
    console.error('[AiCan SW] Message handler error:', error);
    sendResponse({ status: 'error', error: error.message });
  }

  return true;  // Keep message channel open for async response
});
```

**Message flow:**
```
content.js sends:
  {
    type: 'AUTO_EXTRACT',
    url: 'https://gemini.google.com/share/...',
    timestamp: 1234567890
  }
         ↓
sw.js receives and validates
         ↓
Extracts tabId from sender
         ↓
Calls handleExtraction(tabId, url)
         ↓
Responds to content.js with {status: 'queued'}
```

### Lines 53-123: Handle Extraction Function

```javascript
async function handleExtraction(tabId, url) {
  // Set initial status
  STATE.set(tabId, { url, status: 'extracting' });

  // Update badge to ⏳ (orange)
  await chrome.action.setBadgeText({ text: '⏳', tabId });
  await chrome.action.setBadgeBackgroundColor({ color: '#FF9800', tabId });

  try {
    // Call backend API
    const response = await fetch('http://localhost:4820/api/extract', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const { manifest } = await response.json();

    // Success! Update state
    STATE.set(tabId, { url, status: 'complete', manifest });

    // Update badge to ✓ (green)
    await chrome.action.setBadgeText({ text: '✓', tabId });
    await chrome.action.setBadgeBackgroundColor({ color: '#4CAF50', tabId });

    // Show notification
    chrome.notifications.create({
      type: 'basic',
      title: 'AiCan: Extraction Complete',
      message: 'Storybook ready to render'
    });

  } catch (error) {
    // Error! Update state
    STATE.set(tabId, { url, status: 'error', error: error.message });

    // Update badge to ✗ (red)
    await chrome.action.setBadgeText({ text: '✗', tabId });
    await chrome.action.setBadgeBackgroundColor({ color: '#F44336', tabId });

    // Show error notification
    chrome.notifications.create({
      type: 'basic',
      title: 'AiCan: Extraction Failed',
      message: error.message
    });
  }
}
```

**Extraction flow:**
```
handleExtraction called
  ↓
badge = ⏳ (orange, "Extracting")
  ↓
POST to backend /api/extract
  ↓
Wait for response...
  ↓
Success?
  ├─→ YES: badge = ✓ (green), show notification
  └─→ NO:  badge = ✗ (red), show error
```

---

## 🎨 POPUP UI (popup.html + popup.js) - Extension Icon

### Purpose
- Show current status when user clicks extension icon
- Provide "Extract Now" button for manual extraction
- Display current extraction state

### Lines 1-46 (popup.js): Popup Logic

```javascript
document.addEventListener('DOMContentLoaded', async () => {
  // Get current active tab
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  console.log('[AiCan Popup] Tab:', tab.id, tab.url);

  // Ask service worker for current status
  chrome.runtime.sendMessage(
    { type: 'GET_STATUS', tabId: tab.id },
    (state) => {
      const box = document.getElementById('status');

      // Display different message based on status
      if (state.status === 'complete') {
        box.className = 'status-box status-complete';
        box.innerHTML = '✅ <strong>Ready to Render</strong>';
      } else if (state.status === 'extracting') {
        box.className = 'status-box status-extracting';
        box.innerHTML = '⏳ <strong>Extracting...</strong>';
      } else if (state.status === 'error') {
        box.className = 'status-box status-error';
        box.innerHTML = `❌ <strong>Error</strong><br>${state.error}`;
      } else {
        box.className = 'status-box status-idle';
        box.innerHTML = '⏸ No extraction yet';
      }
    }
  );

  // Manual extract button
  document.getElementById('manualBtn').onclick = () => {
    console.log('[AiCan Popup] Manual extract clicked');
    chrome.runtime.sendMessage({
      type: 'AUTO_EXTRACT',
      url: tab.url,
      tabId: tab.id,
      manual: true
    }, (response) => {
      console.log('[AiCan Popup] Response:', response);
    });
  };
});
```

**Popup flow:**
```
User clicks extension icon
  ↓
popup.html loads
  ↓
popup.js DOMContentLoaded fires
  ↓
Get current tab
  ↓
Ask service worker: "What's the status for this tab?"
  ↓
Display status:
  - Complete? Show ✅ with green background
  - Extracting? Show ⏳ with blue background
  - Error? Show ❌ with red background, error message
  - Idle? Show default gray background
  ↓
User can click "Extract Now" button
  ↓
Sends AUTO_EXTRACT message to service worker
```

---

## 🔄 COMPLETE USER JOURNEY

### Scenario 1: Auto-Detection

```
1. User opens Chrome
   ↓
2. User navigates to: https://gemini.google.com/share/abc123
   ↓
3. content.js loads at "document_start"
   Console: "[AiCan] Content script loaded on: https://gemini.google.com/share/abc123"
   ↓
4. content.js runs immediate check
   Console: "[AiCan] URL matched: https://gemini.google.com/share/abc123"
   ↓
5. content.js sends message to service worker
   Console: "[AiCan] Sending to background: https://gemini.google.com/share/abc123"
   ↓
6. sw.js receives message
   Console: "[AiCan SW] Message received: AUTO_EXTRACT"
   ↓
7. sw.js calls backend API
   POST http://localhost:4820/api/extract
   ↓
8. Badge changes to ⏳ (orange)
   ↓
9. Backend extracts images, audio, text
   Backend logs: "Starting extraction..."
   ↓
10. Backend completes (38 seconds later)
    Backend logs: "✅ Complete: 13 images, 13 audio, 12 texts"
    ↓
11. sw.js receives response
    ↓
12. Badge changes to ✓ (green)
    ↓
13. Notification appears: "AiCan: Extraction Complete"
    ↓
14. User can access files at: ~/aican-backend/extractions/extraction_[timestamp]/
```

### Scenario 2: Manual Extraction via Popup

```
1. User clicks extension icon (top right)
   ↓
2. Popup appears
   ↓
3. popup.js requests status from service worker
   ↓
4. Status displayed (idle, extracting, complete, or error)
   ↓
5. User clicks "Extract Now" button
   ↓
6. popup.js sends AUTO_EXTRACT message with current tab URL
   ↓
7. Same as Auto-Detection steps 7-14 above
```

### Scenario 3: URL Change (SPA Navigation)

```
1. User on Gemini page with extraction complete (badge ✓)
   ↓
2. User clicks link to different story
   ↓
3. Gemini navigates (no page reload, just URL change)
   ↓
4. content.js URL change detector fires every 1 second
   Console: "[AiCan] URL changed to: https://gemini.google.com/share/xyz789"
   ↓
5. content.js detects NEW URL matches Gemini pattern
   Console: "[AiCan] URL matched: https://gemini.google.com/share/xyz789"
   ↓
6. content.js sends message with NEW URL
   ↓
7-14. Same extraction flow as Scenario 1
```

---

## 🧪 WHAT HAPPENS IF SOMETHING GOES WRONG

### Issue 1: URL Doesn't Match Pattern

**What you'd see in console:**
```
[AiCan] Content script loaded on: https://gemini.google.com/some/other/path
[AiCan] No Gemini URL match in: https://gemini.google.com/some/other/path
```

**Why:** URL doesn't contain `/share/` or `/chat/` with alphanumeric ID

**Solution:** Navigate to a `/share/` URL like: `https://gemini.google.com/share/abc123`

### Issue 2: Message Not Reaching Service Worker

**What you'd see:**
```
[AiCan] Sending to background: https://gemini.google.com/share/abc123
[AiCan] Chrome error: {message: 'Extension context invalidated'}
```

**Why:** Extension crashed or was reloaded

**Solution:** Reload extension at `chrome://extensions`

### Issue 3: Backend API Not Responding

**What you'd see in sw.js logs:**
```
[AiCan SW] Starting extraction for tab X, URL: https://...
(long pause)
❌ Failed: Failed to fetch
```

**Why:** Backend not running or on wrong port

**Solution:**
```bash
ps aux | grep extraction-server  # Check if running
curl http://localhost:4820/api/health  # Test connection
```

### Issue 4: Badge Appears but No Notification

**What you'd see:**
- Badge changes ⏳ → ✓
- No notification popup

**Why:** Notification permissions denied

**Solution:**
- Chrome settings → Privacy → Notifications
- Add `gemini.google.com` to allowed list
- Or click lock icon in URL bar → Notifications → Allow

---

## 🔍 DEBUGGING WITH CONSOLE LOGS

### View Logs

**Content Script Logs:**
```
1. Go to Gemini page
2. Open DevTools: Cmd+Option+I (Mac) or Ctrl+Shift+I (Windows)
3. Console tab shows: [AiCan] messages
```

**Service Worker Logs:**
```
1. Go to chrome://extensions
2. Find "AiCan Auto-Extract"
3. Click "Service worker" link
4. New window opens with [AiCan SW] logs
```

**Backend Logs:**
```bash
tail -f ~/aican-backend/server.log
```

### Log Examples to Look For

**Everything Working:**
```
[AiCan] Content script loaded on: https://gemini.google.com/share/b3c73940a8ed
[AiCan] URL matched: https://gemini.google.com/share/b3c73940a8ed
[AiCan] Sending to background: https://gemini.google.com/share/b3c73940a8ed
[AiCan] Background response: {status: "queued", tabId: X}

[AiCan SW] Message received: AUTO_EXTRACT
[AiCan SW] Starting extraction for tab X, URL: https://...
[AiCan SW] Extraction complete for tab X
```

**Missing Auto-Detection:**
```
[AiCan] Content script loaded on: https://gemini.google.com/share/b3c73940a8ed
[AiCan] No Gemini URL match in: https://gemini.google.com/share/b3c73940a8ed
↑ URL pattern doesn't match regex!
```

---

## 📊 ARCHITECTURE SUMMARY

```
Extension Architecture:
┌─────────────────────────────────────────┐
│         manifest.json                   │
│  (Extension blueprint)                  │
└─────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────┐
    │ Content Script (content.js)     │
    │ ├─ URL detection               │
    │ ├─ 5 detection methods         │
    │ └─ Send to background          │
    └────────────────────────────────┘
         ↓ chrome.runtime.sendMessage()
    ┌────────────────────────────────┐
    │ Service Worker (sw.js)          │
    │ ├─ Receive messages            │
    │ ├─ Call backend API            │
    │ ├─ Update badge                │
    │ └─ Show notifications          │
    └────────────────────────────────┘
         ↓ fetch() to localhost:4820
    ┌────────────────────────────────┐
    │ Backend (extraction-server.mjs)│
    │ ├─ Extract images              │
    │ ├─ Extract audio               │
    │ ├─ Extract text                │
    │ └─ Return manifest             │
    └────────────────────────────────┘
         ↓ response.json()
    ┌────────────────────────────────┐
    │ Popup (popup.html + popup.js)  │
    │ ├─ Show status                 │
    │ ├─ Manual extract button       │
    │ └─ Display notifications       │
    └────────────────────────────────┘
```

---

## ✅ TESTING CHECKLIST

When you manually test, watch for:

```
☐ Console shows [AiCan] logs
☐ URL correctly matches regex pattern
☐ Message sent to background
☐ Badge appears ⏳ (orange)
☐ Backend receives request (check backend logs)
☐ Backend extracts files (13 images, 13 audio)
☐ Badge changes to ✓ (green)
☐ Notification appears
☐ Files exist in ~/aican-backend/extractions/
☐ Manifest has correct data
```

---

**Extension Type:** Manifest V3 (Latest Chrome Standard)
**Author:** CC (Claude Code Implementation) + CU2 (Enhancements)
**Status:** ✅ Ready for user testing
**Confidence:** 80% (UI verified, needs real Chrome test)

