# Track 3: AiCan Read - API Fix Instructions

**Status:** BROKEN - Missing GEMINI_API_KEY on Vercel  
**Priority:** P0 - Blocking all functionality  
**Time to Fix:** 7 minutes  

---

## 🚨 **CRITICAL: App is BROKEN**

**Error:** `504 Gateway Timeout` when generating stories  
**Root Cause:** Missing `GEMINI_API_KEY` environment variable on Vercel  
**Impact:** 100% of users cannot generate stories  

---

## ✅ **FIX STEPS (7 Minutes)**

### **Step 1: Get Your Gemini API Key (2 min)**

1. Go to: **https://aistudio.google.com/app/apikey**
2. Sign in with your Google account
3. Click **"Create API Key"** button
4. Click **"Create API key in new project"** (or select existing)
5. Copy the API key (starts with `AIza...`)

**Keep this key safe - you'll need it in Step 2.**

---

### **Step 2: Add to Vercel Environment Variables (3 min)**

1. Go to: **https://vercel.com/nguythe/ai-can-read/settings/environment-variables**
   
2. Click **"Add New"** button

3. Fill in:
   ```
   Name:        GEMINI_API_KEY
   Value:       [paste your API key from Step 1]
   Environment: ✓ Production
   ```

4. Click **"Save"**

---

### **Step 3: Wait for Auto-Redeploy (2 min)**

Vercel will automatically redeploy your app when you save the environment variable.

Watch the deployment at: **https://vercel.com/nguythe/ai-can-read**

You'll see:
- "Deployment Started" notification
- Progress bar
- "Deployment Complete" (should take ~2 minutes)

---

### **Step 4: Test the Fix (1 min)**

**Option A: Test via Browser**
1. Go to: **https://ai-can-read.vercel.app**
2. Enter a prompt: "A brave little bear who lost his roar"
3. Click "Generate Story"
4. Should work! ✅

**Option B: Test via Terminal**
```bash
curl -X POST https://ai-can-read.vercel.app/api/generateStory \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A bear in the forest","storyLength":3,"voice":"Kore"}'
```

**Expected Response:**
```json
{
  "data": {
    "title": "...",
    "pages": [...]
  }
}
```

---

## 🎉 **SUCCESS CRITERIA**

- ✅ No more `504 Gateway Timeout` errors
- ✅ Stories generate successfully
- ✅ Images appear on each page
- ✅ Audio narration plays
- ✅ Can download PDF

---

## 🔧 **TROUBLESHOOTING**

### **Issue: Still getting 504 timeout**

**Solution:**
1. Check Vercel deployment completed successfully
2. Hard refresh browser: `Cmd+Shift+R` (Mac) or `Ctrl+Shift+R` (Windows)
3. Check environment variable was saved: Go back to Vercel settings and verify `GEMINI_API_KEY` appears in the list

### **Issue: "GEMINI_API_KEY is not set" error**

**Solution:**
1. Verify you selected "Production" environment (not just Preview or Development)
2. Wait 2-3 minutes for deployment to complete
3. Try again

### **Issue: API key doesn't work**

**Solution:**
1. Verify API key is valid: Go to https://aistudio.google.com/app/apikey
2. Check if key has correct permissions (should have "Generative Language API" enabled)
3. Create a new API key if needed

---

## 📋 **VERIFICATION CHECKLIST**

Before marking this as complete:

- [ ] Obtained Gemini API key from Google AI Studio
- [ ] Added `GEMINI_API_KEY` to Vercel environment variables
- [ ] Selected "Production" environment
- [ ] Saved the environment variable
- [ ] Waited for auto-redeploy to complete (2 min)
- [ ] Tested story generation successfully
- [ ] Verified images load correctly
- [ ] Verified audio plays correctly
- [ ] Tested PDF download works

---

## 🚀 **NEXT STEPS (After Fix)**

Once the API is working:

1. **Test thoroughly** (generate 3-5 stories)
2. **Verify image quality** for YouTube production
3. **Test audio quality** for video overlay
4. **Document any issues** found during testing
5. **Move to Content Production** (YouTube strategy)

---

## 📞 **NEED HELP?**

If you encounter any issues:
1. Check Vercel deployment logs: https://vercel.com/nguythe/ai-can-read
2. Check browser console (Cmd+Opt+J / F12) for errors
3. Share error messages with CU for debugging

---

**Last Updated:** October 27, 2025  
**Status:** Ready to Execute  
**Blocking:** All Track 3 functionality  
**Priority:** P0 - Fix NOW

