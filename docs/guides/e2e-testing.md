# 🧪 **E2E TEST INSTRUCTIONS: URL Import + Audio Playback**

**Purpose:** Validate that surgical fixes resolve user's reported issues  
**Time Required:** 15-20 minutes  
**Tester:** User or Developer with Browser Access

---

## 🎯 **WHAT WE'RE TESTING**

### **User's Original Issues (from screenshot):**
```
❌ "Painting..." placeholder (no images)
❌ No audio playing
❌ Manual page navigation only
```

### **Expected After Fixes:**
```
✅ Real images from Gemini (not "Painting...")
✅ Audio plays when Play button clicked
✅ Pages auto-advance when audio ends
```

---

## 📋 **PRE-TEST SETUP**

### **1. Configure Extractor Service**

**Option A: Use Existing Reconstructor (Recommended)**

```bash
# Terminal 1: Start extractor service
cd /Users/nguythe/DevAge/gemini-storybook-reconstructor
npm install  # if not already done
npm run serve

# Should output:
# ✓ Server listening on http://localhost:8080
```

**Option B: Use Browserless (Cloud Service)**

```bash
# Set env var to Browserless endpoint
export EXTRACTOR_ENDPOINT="https://your-browserless-instance.com/extract"
```

### **2. Configure Vercel Environment Variable**

**If testing deployed version:**

1. Go to Vercel dashboard
2. Project: `AiCan_Read`
3. Settings → Environment Variables
4. Add new variable:
   - **Name:** `EXTRACTOR_ENDPOINT`
   - **Value:** `http://localhost:8080/api/extract` (or Browserless URL)
   - **Environments:** Development, Preview, Production
5. Redeploy

**If testing locally:**

```bash
# .env.local
EXTRACTOR_ENDPOINT=http://localhost:8080/api/extract
```

### **3. Start AiCan Read App**

```bash
# Terminal 2: Start app
cd /Users/nguythe/DevAge/projects/AiCan_Read
npm run dev

# Should output:
# ➜  Local:   http://localhost:5173/
```

---

## 🧪 **TEST CASE 1: URL Import Flow**

### **Steps:**

1. **Open App:**
   - Navigate to `http://localhost:5173/`
   - Should see prompt screen

2. **Toggle URL Import:**
   - Scroll down to "Import from URL" section
   - Click `📥 Import from URL` button
   - Should see URL input field appear

3. **Enter Test URL:**
   ```
   Paste a real Gemini Storybook URL, example:
   https://aistudio.google.com/app/storybook/[your-story-id]
   ```

4. **Initiate Import:**
   - Click `Import Story` button
   - Should see "Importing..." loading state
   - Wait 10-30 seconds (depends on story size)

### **Expected Results:**

✅ **No errors in console** (open DevTools → Console tab)  
✅ **Loading message displays** ("Importing...")  
✅ **Story viewer appears** (book layout with pages)  
✅ **Images display** (not "Painting..." placeholder)  
✅ **Play button visible** (▶ in controls)

### **Validation Commands (Browser Console):**

```javascript
// Check manifest loaded
const store = window.__ZUSTAND_STORE__;
const manifest = store.getState().manifest;
console.log('Manifest:', manifest);

// Check slides
console.table(manifest.slides.map((s, i) => ({
  index: i,
  id: s.id,
  hasImage: !!s.image,
  hasAudio: !!s.audio,
  imageType: s.image?.startsWith('blob:') ? 'Blob URL' : 'Other',
  audioType: s.audio?.startsWith('blob:') ? 'Blob URL' : 'Other',
  caption: s.caption?.slice(0, 50) + '...'
})));
```

### **Success Criteria:**

- [x] Manifest has `slides` array
- [x] At least 1 slide has `image` (Blob URL)
- [x] At least 1 slide has `audio` (Blob URL)
- [x] Images render on page (visible in UI)

### **Common Issues:**

| Issue | Cause | Fix |
|-------|-------|-----|
| "EXTRACTOR_ENDPOINT not configured" | Env var missing | Add to `.env.local` |
| "Failed to fetch" | Extractor service not running | Start `npm run serve` in reconstructor |
| "CORS error" | Cross-origin blocked | Use proxy or same-origin |
| Manifest is `null` | Import failed | Check console for error message |

---

## 🧪 **TEST CASE 2: Audio Playback**

### **Prerequisites:**
- Test Case 1 completed successfully
- Story viewer visible with images

### **Steps:**

1. **Locate Play Button:**
   - Bottom center of viewer
   - Should see ▶ icon

2. **Click Play:**
   - Click ▶ button
   - Should change to ❚❚ (pause)

3. **Verify Audio:**
   - Listen for audio playback
   - Check DevTools → Console for errors
   - Should hear narration (if audio exists)

4. **Test Auto-Advance:**
   - Let audio play to completion
   - Watch for page to automatically turn
   - Should advance without manual click

5. **Test Fallback Timer:**
   - Navigate to slide without audio (if any)
   - Click Play
   - Should auto-advance after 3.5 seconds

### **Expected Results:**

✅ **Play button toggles** (▶ ↔ ❚❚)  
✅ **Audio plays** (audible sound)  
✅ **No autoplay errors** in console  
✅ **Page auto-advances** when audio ends  
✅ **Fallback timer works** (slides without audio)

### **Validation Commands (Browser Console):**

```javascript
// Check audio element
const audioEl = document.querySelector('audio');
console.log('Audio element:', audioEl);
console.log('Audio src:', audioEl?.src);
console.log('Audio duration:', audioEl?.duration);
console.log('Audio paused:', audioEl?.paused);

// Check audio loaded
audioEl?.addEventListener('loadeddata', () => {
  console.log('✅ Audio loaded successfully');
});

audioEl?.addEventListener('error', (e) => {
  console.error('❌ Audio error:', e);
});

// Check ended event
audioEl?.addEventListener('ended', () => {
  console.log('🎵 Audio finished, should auto-advance now');
});
```

### **Success Criteria:**

- [x] Audio element exists in DOM
- [x] Audio `src` is valid Blob URL
- [x] Audio plays when Play clicked
- [x] No "NotAllowedError" (autoplay blocked)
- [x] `ended` event fires
- [x] Page advances after audio ends

### **Common Issues:**

| Issue | Cause | Fix |
|-------|-------|-----|
| "NotAllowedError" | Autoplay blocked | Normal! Play button exists for this reason |
| No audio element | `currentSlide.audio` is null | Check if slide has audio in manifest |
| Audio doesn't play | Blob URL expired | Regenerate by re-importing |
| No auto-advance | Event listener not attached | Check `useEffect` dependencies |

---

## 🧪 **TEST CASE 3: Dual-Mode Compatibility**

### **Purpose:** Ensure new URL import doesn't break existing text generation

### **Steps:**

1. **Test Text Generation:**
   - Click "Start Over" button
   - Enter prompt: "A brave little astronaut"
   - Click "Make my story"
   - Should generate text story (may not have images/audio yet)

2. **Test URL Import:**
   - Click "Start Over" again
   - Click "Import from URL"
   - Import a Gemini story
   - Should show imported story with images/audio

3. **Switch Between Modes:**
   - Generate text story
   - Then import URL story
   - Then generate text story again
   - Should not interfere with each other

### **Expected Results:**

✅ **Text generation still works** (original flow)  
✅ **URL import works** (new flow)  
✅ **No interference** between modes  
✅ **"Start Over" resets state** cleanly

### **Success Criteria:**

- [x] Both modes functional
- [x] No cross-contamination of data
- [x] State resets properly
- [x] No memory leaks (check DevTools → Memory)

---

## 📊 **TEST RESULTS TEMPLATE**

**Copy this and fill it out after testing:**

```markdown
## 🧪 E2E TEST RESULTS

**Date:** [YYYY-MM-DD]  
**Tester:** [Your Name]  
**Environment:** [Local / Vercel Preview / Production]  
**Browser:** [Chrome 120 / Firefox 121 / Safari 17]

### Test Case 1: URL Import Flow
- [ ] Import button works
- [ ] Loading state displays
- [ ] Story viewer appears
- [ ] Images display (not "Painting...")
- [ ] Manifest loaded (verified in console)
- [ ] Console has 0 errors

**Screenshot:** [Attach screenshot of imported story]

### Test Case 2: Audio Playback
- [ ] Play button visible
- [ ] Audio plays when clicked
- [ ] No autoplay errors
- [ ] Page auto-advances on audio end
- [ ] Fallback timer works (no-audio slides)

**Console Output:**
```
[Paste relevant console logs here]
```

### Test Case 3: Dual-Mode Compatibility
- [ ] Text generation works
- [ ] URL import works
- [ ] No interference between modes
- [ ] State resets properly

**Notes:**
[Any additional observations, issues, or unexpected behavior]

### Summary
**Overall Result:** [✅ PASS / ❌ FAIL / ⚠️ PARTIAL]

**Issues Found:**
1. [Issue 1]
2. [Issue 2]

**Recommendations:**
1. [Fix 1]
2. [Fix 2]
```

---

## 🎯 **DEFINITION OF DONE**

**All 3 test cases PASS when:**

1. **URL Import:**
   - [x] No errors
   - [x] Images display
   - [x] Audio files loaded
   - [x] Console clean

2. **Audio Playback:**
   - [x] Play button works
   - [x] Audio audible
   - [x] Auto-advance works
   - [x] Fallback timer works

3. **Dual-Mode:**
   - [x] Both modes work
   - [x] No interference
   - [x] Clean state management

**Then update:**
- `docs/archive/SURGICAL_FIX_REPORT.md` → Mark as ✅ VALIDATED
- Create `E2E_TEST_RESULTS.md` with findings
- User confirms original issue resolved

---

## 🆘 **TROUBLESHOOTING**

### **Extractor Service Not Starting**

```bash
# Check if port 8080 is in use
lsof -i :8080
# If yes, kill process or change port

# Check for missing dependencies
cd gemini-storybook-reconstructor
npm install
npm run serve
```

### **CORS Issues**

```bash
# Add CORS headers to extractor service
# In server/index.mjs:
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Content-Type');
  next();
});
```

### **Audio Not Playing**

```javascript
// Browser console: Check audio state
const audioEl = document.querySelector('audio');
console.log({
  exists: !!audioEl,
  src: audioEl?.src,
  readyState: audioEl?.readyState,
  networkState: audioEl?.networkState,
  error: audioEl?.error
});

// If readyState is 0 (HAVE_NOTHING), audio failed to load
// If error is not null, check error.code and error.message
```

### **Images Not Showing**

```javascript
// Check if Blob URLs are valid
const slides = window.__ZUSTAND_STORE__.getState().manifest.slides;
slides.forEach((s, i) => {
  if (s.image?.startsWith('blob:')) {
    fetch(s.image)
      .then(r => r.ok ? console.log(`✅ Slide ${i} image valid`) : console.error(`❌ Slide ${i} image invalid`))
      .catch(e => console.error(`❌ Slide ${i} error:`, e));
  }
});
```

---

**Ready to test? Follow the steps above and document your results!** 🚀

**Per SOPv22 §12:** TEST → OUTCOME → LEARN

