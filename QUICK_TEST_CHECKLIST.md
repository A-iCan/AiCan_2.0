# ⚡ Quick Test Checklist - AiCan Auto-Extract

**Status:** Backend running, Extension created, Ready for Chrome testing

---

## ✅ Pre-Test Checklist (30 seconds)

- [ ] Backend running: `ps aux | grep extraction-server | grep -v grep`
  - Should show: `node extraction-server.mjs` with a PID
  - If not: `cd ~/aican-backend && nohup node extraction-server.mjs > server.log 2>&1 &`

- [ ] Extension files exist: `ls ~/Chrome_Extensions/aican-auto-extract/`
  - Should show: manifest.json, content.js, sw.js, popup.html, popup.js

---

## 🚀 Loading Extension (2 minutes)

1. Open Chrome
2. Type: `chrome://extensions`
3. Turn ON "Developer mode" (top right)
4. Click "Load unpacked"
5. Select: `/Users/nguythe/Chrome_Extensions/aican-auto-extract`
6. Click "Open"

**Result:** Extension appears in your Chrome toolbar

---

## 🧪 Test Sequence (5 minutes)

| Step | Action | Expected | Actual | Pass? |
|------|--------|----------|--------|-------|
| 1 | Open https://gemini.google.com | Page loads | ✓/❌ | ✓/❌ |
| 2 | Generate new storybook | Modal appears | ✓/❌ | ✓/❌ |
| 3 | Watch extension badge | Badge: ⏳ (orange) | ✓/❌ | ✓/❌ |
| 4 | Wait 1-2 minutes | Badge: ✓ (green) | ✓/❌ | ✓/❌ |
| 5 | Check notification | "Extraction Complete" appears | ✓/❌ | ✓/❌ |
| 6 | Click extension icon | Popup shows "Ready to Render" | ✓/❌ | ✓/❌ |

---

## 📊 Test Result Summary

### If All Steps Pass (6/6)
```
✅ FULLY FUNCTIONAL
- Extension auto-detects URL
- Backend processes extraction
- Badge updates show progress
- Notifications work
- System ready for MP4 rendering
```

### If Steps 1-3 Pass, Step 4 Fails
```
⚠️ PARTIAL - Auto-detection works, extraction slow
- Check backend logs: tail ~/aican-backend/server.log
- May need to increase timeout in sw.js
```

### If Step 3 Fails (No badge appears)
```
❌ URL NOT DETECTED
- Open Chrome DevTools (Cmd+Option+I)
- Go to Console tab
- Check for error messages
- Verify Gemini URL format matches regex
```

### If Extension Won't Load
```
❌ MANIFEST ERROR
- Check manifest.json syntax: cat ~/Chrome_Extensions/aican-auto-extract/manifest.json | head -5
- Should be valid JSON
- Try removing and reloading extension
```

---

## 🔍 Debugging Commands

**Check backend:**
```bash
ps aux | grep extraction-server | grep -v grep
```

**Check backend logs:**
```bash
tail -20 ~/aican-backend/server.log
```

**Check if port 4820 is open:**
```bash
lsof -i :4820
```

**Test API directly:**
```bash
curl -X POST http://localhost:4820/api/extract \
  -H "Content-Type: application/json" \
  -d '{"url":"https://gemini.google.com/share/test"}'
```

---

## 📱 Chrome DevTools for Extension

If extension doesn't work:

1. Open Chrome DevTools: `Cmd+Option+I`
2. Go to "Application" tab
3. Click "Service Worker" on left
4. Look for errors in console
5. Check if sw.js shows "Connected"

---

## 🎯 What Success Looks Like

### ✅ Screenshot 1: Badge Extracting
```
Chrome toolbar → Extension icon shows: ⏳ (orange)
```

### ✅ Screenshot 2: Badge Complete
```
Chrome toolbar → Extension icon shows: ✓ (green)
Notification: "AiCan: Extraction Complete"
```

### ✅ Screenshot 3: Popup Status
```
Click extension icon → Popup shows:
"✅ Ready to Render
 Storybook extracted and ready"
```

---

## 📋 Document Results Here

```
Test Date: ___________
Test URL: https://gemini.google.com/share/________

RESULTS:
- Backend running: YES / NO
- Extension loaded: YES / NO
- URL detected (badge appeared): YES / NO
- Extraction completed (badge turned green): YES / NO
- Notification appeared: YES / NO
- Popup shows correct status: YES / NO

ISSUES ENCOUNTERED:
[describe any problems]

NEXT STEPS:
[what should we do next]
```

---

## 🔄 Next After Testing

Once testing is complete and working:
- [ ] Test on 5+ different Gemini URLs
- [ ] Test error cases (invalid URLs)
- [ ] Enhance extraction (add images/audio)
- [ ] Auto-render to MP4
- [ ] Auto-upload to YouTube

---

## 📞 Help

**Files to reference:**
- Extension instructions: `/Users/nguythe/Chrome_Extensions/aican-auto-extract/LOAD_EXTENSION_INSTRUCTIONS.txt`
- Full test report: `/Users/nguythe/DevAge/projects/AiCan_Read/EXTENSION_SETUP_TEST_EXECUTION_20251028.md`
- Ready-to-test guide: `/Users/nguythe/DevAge/projects/AiCan_Read/AICAN_AUTO_EXTRACT_READY_FOR_TESTING.md`

---

**Status:** 🟢 READY - Backend running (PID 23104), Extension created, Waiting for your testing

