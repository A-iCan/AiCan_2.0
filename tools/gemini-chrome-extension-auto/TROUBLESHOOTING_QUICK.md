# 🔧 Quick Troubleshooting: chrome.runtime undefined

## Error You're Seeing:
```
Uncaught TypeError: Cannot read properties of undefined (reading 'sendMessage')
```

## Cause:
Extension context not available to content script.

## Fix (Try These in Order):

### 1. Reload Extension ⭐ **MOST COMMON**
```
1. Go to chrome://extensions
2. Find "AiCan Read - Gemini Auto Capture"
3. Click RELOAD button (🔄 icon)
4. Refresh your Gemini page (F5)
```

### 2. Check Extension Status
```
At chrome://extensions:
- Is extension ENABLED? (toggle should be blue/on)
- Does it show "Errors" button? (if yes, click to see details)
- Is Service worker "inactive"? (click to inspect)
```

### 3. Remove and Reload
```
1. Click "Remove" on extension
2. Click "Load unpacked" again
3. Select folder: 
   /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-auto
4. Refresh Gemini page
```

### 4. Check Console for Extension Messages
```
After reload, in Gemini page console (F12), you should see:
✅ [AiCan] messages
or
❌ [AiCan] Extension context not available

If you see the error message, extension isn't loading properly.
```

### 5. Verify manifest.json
```
Check that manifest.json has no JSON errors:
cat manifest.json | jq .

Should output valid JSON, no errors.
```

### 6. Check Service Worker Console
```
1. chrome://extensions
2. Click "Service worker" link (blue text)
3. Check console for errors
4. Should see debugger attachment messages
```

---

## ✅ After Fix Works:

You should see in page console:
```
[AiCan] Extension initialized
```

And no more chrome.runtime errors!

---

## 🆘 If Still Broken:

1. Share screenshot of chrome://extensions page
2. Share service worker console output
3. Share page console full error
4. I'll debug further!

