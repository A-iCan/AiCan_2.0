# 📦 **How to Install and Test Chrome Extensions**

**Quick guide to load and test different versions**

---

## 🚀 **METHOD 1: Load Single Version**

### **For Testing v2.0 (Recommended):**

```bash
1. Open Chrome
2. Navigate to: chrome://extensions
3. Toggle "Developer mode" (top right corner)
4. Click "Load unpacked" button
5. Navigate to: /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2/
6. Click "Select"
7. Extension should appear in list
8. Click "Pin" icon (puzzle piece) to pin to toolbar
```

---

## 🧪 **METHOD 2: Load Multiple Versions (Side-by-Side)**

### **For Comparing v1.0 vs v2.0:**

You can load BOTH extensions at the same time!

```bash
# Load v1.0:
1. chrome://extensions
2. Load unpacked → select: tools/gemini-chrome-extension/

# Load v2.0:
3. Load unpacked → select: tools/gemini-chrome-extension-v2/

# Both will appear in extension list!
# Pin both to toolbar
# Test them on same URL to compare
```

**To tell them apart:**
- v1.0: "Gemini Storybook Reconstructor (MV3)"
- v2.0: "Gemini Storybook Extractor v2 (Optimized)"

---

## 🔄 **METHOD 3: Switch Between Versions**

### **Quick Version Switching:**

```bash
# Disable current version:
1. chrome://extensions
2. Find extension
3. Toggle OFF

# Enable different version:
4. Load unpacked → select different folder
5. Toggle ON
```

---

## 🎯 **TEST ON GEMINI STORYBOOK:**

### **Test URL:**
```
https://gemini.google.com/share/b3c73940a8ed
```

### **Quick Test (v2.0):**

```bash
1. Install v2.0 extension (method 1 above)
2. Open test URL
3. Click extension icon in toolbar
4. Click "▶ Start Capture"
5. Watch console (F12) for logs:
   - "🚀 Starting auto-drive..."
   - "✅ React app initialized"
   - "✅ Clicked Listen/Play button"
   - "✅ Advanced to page 2"
   - ... (13 pages)
   - "✅ Auto-drive complete!"
6. Click "⏹ Stop & Export"
7. Save ZIP file
8. Open ZIP → Open index.html
9. Verify:
   ✅ Images display
   ✅ Audio plays
   ✅ All 13 pages present
```

**Expected time:** ~1.75 minutes

---

## ⚙️ **CONFIGURE SETTINGS (v2.0+):**

### **Enable Auto-Mode:**

```bash
1. Click extension icon
2. Click "⚙️ Settings & Auto-Mode"
3. Check "Auto-capture on Gemini Storybook pages"
4. Set "Max Pages": 48
5. Set "Wait per Page (ms)": 5500
6. Click "💾 Save Settings"
7. Close popup

# Now test auto-mode:
8. Open new tab
9. Navigate to: https://gemini.google.com/share/b3c73940a8ed
10. Extension should auto-start (no clicks needed!)
11. Watch extension icon for progress
12. Wait for completion notification
13. ZIP will auto-download
```

**Expected:** Zero clicks needed!

---

## 🔍 **DEBUGGING:**

### **Check Console Logs:**

```bash
# While extension is running:
1. Press F12 (open DevTools)
2. Click "Console" tab
3. Filter: type "[Gemini" in search box
4. Watch for:
   ✅ Green checkmarks = success
   ⚠️ Yellow warnings = issues (but continuing)
   ❌ Red errors = failures
```

**Example Good Logs:**
```
[Gemini Extractor v2] 🚀 Starting auto-drive...
[Gemini Extractor v2] ✅ React app initialized
[Gemini Extractor v2] ✅ Found via selector [1/10]: button[aria-label*="Listen" i]
[Gemini Extractor v2] ✅ Clicked Listen/Play button successfully
```

**Example Problem Logs:**
```
❌ Could not find Listen/Play button with any selector
⚠️ Selector failed [10/10]: button:contains("Play")
```

---

### **Check Background Service Worker:**

```bash
1. chrome://extensions
2. Find extension
3. Click "service worker" link (under "Inspect views")
4. Console opens for background script
5. Watch for:
   - [Background v2] messages
   - Asset capture logs
   - ZIP creation logs
```

---

## 📊 **VERIFY CAPTURED ASSETS:**

### **Quick Check:**

```bash
# After capture, unzip the file
cd ~/Downloads
unzip gemini-storybook-*.zip -d test-extraction

# Check structure
cd test-extraction
ls -la
# Should see:
# - index.html
# - assets/
# - info.json

# Count assets
ls assets/ | wc -l
# Should be: 26 (13 images + 13 audio)

# Check info.json
cat info.json | python3 -m json.tool
# Should show:
# - metadata.assetCount: 26
# - originalToLocal: { ... }
# - storyCandidate: {...} (maybe)
```

---

## 🎯 **TROUBLESHOOTING:**

### **Problem: Extension Won't Load**

**Solution:**
```bash
1. Check manifest.json is valid:
   cat tools/gemini-chrome-extension-v2/manifest.json | python3 -m json.tool

2. Check for syntax errors in .js files:
   node --check tools/gemini-chrome-extension-v2/background.js
   node --check tools/gemini-chrome-extension-v2/content.js
   node --check tools/gemini-chrome-extension-v2/popup.js

3. Reload extension:
   chrome://extensions → Click reload button
```

### **Problem: CDP Won't Attach**

**Error:** "Cannot attach to this target"

**Solution:**
```bash
1. Close DevTools if open on that tab
2. Reload the page
3. Try clicking Start again

# CDP can't attach if DevTools is already attached
```

### **Problem: No Assets Captured**

**Solution:**
```bash
1. Check console for network errors
2. Increase "Wait per Page" to 8000ms
3. Check if page actually loaded images/audio
4. Try on different story URL
```

---

## 📖 **PATHS REFERENCE:**

```bash
# Extension folders:
/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension/          # v1.0
/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2/       # v2.0
/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2.1-exp/ # v2.1-exp

# Test story:
https://gemini.google.com/share/b3c73940a8ed

# Sample extraction:
/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-extractor/COMPLETE-PACKAGE-FINAL/
```

---

## ✅ **READY TO TEST!**

**Quickest test (30 seconds):**
```bash
1. chrome://extensions
2. Developer mode ON
3. Load unpacked → select: tools/gemini-chrome-extension-v2/
4. Open: https://gemini.google.com/share/b3c73940a8ed
5. Click extension → Start Capture
6. Wait ~1.75 min
7. Click Stop & Export
8. Open ZIP → Verify images + audio work!
```

**If that works, you're ready to start experimenting with v2.1-exp!** 🧪

