# 🚀 Quick Test - 5 Minutes to First Video

**What to test:** Extension + Backend pipeline  
**Time needed:** 5 minutes  
**Result:** Working video from Gemini storybook

---

## ✅ Prerequisites (Already Done)

- ✅ Backend running on port 3002
- ✅ Extension files ready
- ✅ All services integrated

---

## 🎯 Step 1: Load Extension (1 minute)

1. Open `chrome://extensions`
2. Enable "Developer mode" (top right)
3. Click "Load unpacked"
4. Select folder:
   ```
   /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-auto
   ```
5. Verify it loads without errors

---

## ⚙️ Step 2: Configure (30 seconds)

1. Click extension "Details" → "Extension options"
2. Set **BACKEND_URL:**
   ```
   http://localhost:3002/api/pipeline
   ```
3. Enable "Auto-post after idle" ✓
4. Set idle seconds: 8
5. Click "Save"

---

## 🧪 Step 3: Test Capture (3 minutes)

1. Go to `gemini.google.com`
2. Create a storybook:
   ```
   Prompt: "Create a 5-page children's story about a brave rabbit"
   ```
3. Wait for storybook to generate
4. Navigate through all 5 pages
5. Wait 8 seconds (extension auto-POSTs)
6. Open DevTools Console (F12)
7. Look for `[AiCan]` messages

---

## ✅ Success Indicators

**In Console:**
- `[AiCan] storybook:detected`
- `[AiCan] storybook:slide` (×5)
- `[AiCan] POST → 200` (or 400/500 with error)

**In Backend Terminal:**
- Request received
- Assets extracted
- Parity check (images === audio)
- Rendering started (or parity fail)

---

## 🐛 If Something Fails

**Check Extension Console:**
1. `chrome://extensions` → Click "Service worker"
2. Check for error messages
3. Look for debugger attachment status

**Check Backend Logs:**
1. Look at terminal where `npm run dev` is running
2. Check for POST request logs
3. Check for parity gate errors

**Common Issues:**
- **Parity fail:** Extension didn't capture audio → Check CDP attachment
- **404 error:** Backend endpoint not found → Verify server running
- **No POST:** Auto-post disabled → Check options settings

---

## 📊 Expected Result

**If Everything Works:**
1. Extension captures 5 images + 5 audio
2. POSTs manifest to backend
3. Backend validates parity ✅
4. Backend extracts files
5. Backend renders video (or queues for render)
6. Returns job ID

**If Parity Fails (Expected Initially):**
1. Extension might not capture audio (CDP issue)
2. Backend returns 400 with parity error
3. We debug and fix!

---

## 🎯 What We Learn

**Success:** Architecture validated, ready for production  
**Failure:** Identifies specific issues to fix

**Either way, we make progress!** 🚀

---

**Time to test: 5 minutes**  
**Ready when you are!** ✅

