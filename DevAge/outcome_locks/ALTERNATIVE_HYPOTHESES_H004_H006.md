# Alternative Hypotheses - Extension Context Fix

**Created**: 2025-10-29T10:12:00Z  
**Agent**: CU2  
**Context**: If H001+H002+H003 fail, ready for rapid iteration

---

## H004: Long-Lived Port Connection

### Hypothesis
Using `chrome.runtime.connect()` to establish persistent port maintains connection even when service worker restarts.

### Implementation (15 minutes)
```javascript
// content.js
let port = null;

function establishPort() {
  try {
    port = chrome.runtime.connect({ name: 'aican-persistent' });
    
    port.onDisconnect.addListener(() => {
      console.warn('[AiCan] Port disconnected, reconnecting...');
      setTimeout(establishPort, 1000);
    });
    
    port.onMessage.addListener((msg) => {
      console.log('[AiCan] Received:', msg);
    });
    
    console.log('[AiCan] Port established');
  } catch (e) {
    console.error('[AiCan] Port failed:', e);
    setTimeout(establishPort, 2000);
  }
}

function sendViaPort(msg) {
  if (!port) {
    establishPort();
    setTimeout(() => sendViaPort(msg), 1000);
    return;
  }
  
  try {
    port.postMessage(msg);
  } catch (e) {
    console.error('[AiCan] Send failed:', e);
    establishPort();
  }
}
```

### Advantages
- Persistent connection survives SW restarts
- Automatic reconnection
- Chrome-recommended pattern

### Disadvantages
- More complex than sendMessage
- Requires refactoring SW message handler

### Confidence: 0.75

---

## H005: Content-Script-Only Architecture

### Hypothesis
Move all capture logic to content script, eliminate service worker dependency entirely.

### Implementation (30 minutes)
```javascript
// content.js only - no SW needed
const capturedAssets = [];
const slides = [];

// Intercept fetch requests using Fetch API interception
const originalFetch = window.fetch;
window.fetch = async function(...args) {
  const response = await originalFetch(...args);
  const url = args[0];
  
  if (url.includes('googleusercontent.com') || 
      url.includes('clients6.google.com')) {
    const clone = response.clone();
    const blob = await clone.blob();
    // Store asset
    capturedAssets.push({url, blob});
  }
  
  return response;
};

// Detect slides and associate assets
// POST directly to backend when idle
```

### Advantages
- No service worker = no termination issue
- No debugger = no "not attached" errors
- Simpler architecture

### Disadvantages
- Cannot use Network.getResponseBody (requires debugger)
- Fetch interception less reliable than CDP
- Misses some asset types

### Confidence: 0.60

---

## H006: Chrome Alarms API

### Hypothesis
Use chrome.alarms API for periodic health checks and reattachment, more battery-efficient than setInterval.

### Implementation (10 minutes)

**manifest.json**:
```json
{
  "permissions": ["debugger", "storage", "activeTab", "alarms"]
}
```

**sw.js**:
```javascript
// Create alarm on install
chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create('keep-alive', { periodInMinutes: 0.33 }); // 20s
});

// Handle alarm
chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === 'keep-alive') {
    console.log('[AiCan SW] Keep-alive (alarms API)');
    
    // Check and reattach debuggers
    for (const [tabId, st] of S.entries()) {
      if (!st.attached) {
        attach(tabId).catch(console.error);
      }
    }
  }
});
```

### Advantages
- Chrome-recommended for periodic tasks
- Better battery life than setInterval
- Survives SW restarts

### Disadvantages
- Requires manifest permission change
- User must accept new permission
- Minimum interval 1 minute (we need 20s)

### Confidence: 0.70

---

## Decision Matrix

| Hypothesis | Complexity | Confidence | Time | Requires |
|------------|------------|------------|------|----------|
| H004 (Port) | Medium | 0.75 | 15min | Code refactor |
| H005 (Content-only) | High | 0.60 | 30min | Architecture change |
| H006 (Alarms) | Low | 0.70 | 10min | Manifest change |

---

## Recommended Order

1. **If H003 fails**: Try H006 first (quickest, clean approach)
2. **If H006 fails**: Try H004 (higher confidence)
3. **If H004 fails**: Try H005 (last resort, architecture change)

---

## Test Protocol for Each

### H004 Test
- Look for: `[AiCan] Port established` and `[AiCan] Port disconnected, reconnecting...`
- Success: Messages flow via port.postMessage

### H005 Test  
- Look for: Assets captured via fetch interception
- Success: No SW errors at all

### H006 Test
- Look for: `[AiCan SW] Keep-alive (alarms API)` every 20s
- Success: No context errors, regular health checks

---

**Prepared by CU2 - Ready for rapid iteration if H003 fails**

