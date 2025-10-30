# AiCan Read — Gemini Auto Capture Extension

**Version:** 0.3.0  
**Author:** CG (Claude Gemini)  
**Architecture:** CDP-based capture + backend POST  
**Status:** Ready for testing

---

## 🎯 What This Does

Automatically captures **images**, **audio**, and **text** from Gemini Storybook pages and POSTs them to your backend for processing.

### Key Features:
- ✅ **CDP capture** (chrome.debugger) - bypasses DOM limitations
- ✅ **Auto-POST** to backend after idle (configurable)
- ✅ **Lean client** - backend handles rendering
- ✅ **Authenticated sessions** - works in your browser with your Google auth

---

## 📁 Files

- `manifest.json` - Extension configuration
- `sw.js` - Service worker (CDP capture + orchestration)
- `content.js` - Content script (text extraction)
- `README.md` - This file

---

## 🚀 Installation

1. Open Chrome → `chrome://extensions`
2. Enable **Developer mode** (top right)
3. Click **Load unpacked**
4. Select this directory: `/Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-auto`

---

## ⚙️ Configuration

1. Click extension icon → **Options**
2. Set **BACKEND_URL**: `http://localhost:4820/api/pipeline` (or your backend URL)
3. Enable **Auto-post after idle** (recommended)
4. Set **Idle seconds**: 8 (default, adjust if needed)
5. Click **Save**

---

## 📖 Usage

1. Go to `gemini.google.com` and create a storybook
2. Extension automatically captures assets as pages load
3. After 8 seconds of idle, extension POSTs manifest to backend
4. Backend renders video using existing pipeline

---

## 🔧 Backend Integration

### Expected POST Format:
```json
POST /api/pipeline
Content-Type: application/json

{
  "manifest": {
    "title": "Gemini Story",
    "createdAt": "2025-10-29T...",
    "slides": [
      {
        "id": "1",
        "title": "Page 1",
        "caption": "Once upon a time...",
        "image": "data:image/png;base64,...",
        "audio": "data:audio/ogg;base64,..."
      }
    ]
  }
}
```

### Backend Should:
1. Parse manifest
2. Extract data URIs → write files
3. Generate OpenStoryManifest
4. Call existing render pipeline
5. Return status

---

## 🐛 Debugging

### Check Extension Console:
1. Go to `chrome://extensions`
2. Click **Service worker** link
3. Check console for logs: `[AiCan] ...`

### Manual Export:
Open DevTools Console on Gemini page:
```javascript
chrome.runtime.sendMessage({type: 'export:now'})
```

---

## 📊 Expected Performance

### Asset Capture Rate:
- **Images:** ≥90% (CDP-based)
- **Audio:** ≥90% (CDP-based)
- **Text:** ≥95% (DOM-based)

### Known Limitations:
- **8-second association window** (adjust if needed)
- **Blob-only audio** edge case (rare, can add fallback)
- **Gemini DOM changes** (might break text extraction)

---

## 🔬 Testing Strategy

1. **Initial test:** 3 URLs (validate basic functionality)
2. **Success criteria:** ≥90% asset capture, ≥95% text capture
3. **If successful:** Expand to 10 URLs
4. **Statistical validation:** n≥30 (optional)

---

## ✅ Next Steps

1. Load extension in Chrome
2. Configure backend URL
3. CC2 adds POST endpoint to extraction-server.mjs
4. Test on Gemini storybook
5. Validate video output

---

## 🤝 Credits

**Architecture:** CG (Claude Gemini)  
**Integration:** CU2 (Cursor) + CC2 (Claude Code)  
**Framework:** AiCan Dev Scientific Method

---

**Status:** Ready for testing (Phase 1) ✅

