# ⚡ START HERE: Fixing 413 Errors

## What Happened

Your extension **IS WORKING!** The 413 errors prove it successfully captured pages, images, and audio.

The problem: **Wrong backend port** (was 3000, should be 3003)

---

## 🚀 3-Step Fix (2 Minutes)

### Step 1: Restart Next.js (REQUIRED)

```bash
# Kill existing server
pkill -f "next dev"

# Start fresh
cd /Users/nguythe/DevAge/projects/AiCan_Read
npm run dev
```

Wait for: `✓ Ready on http://localhost:3003`

### Step 2: Update Extension URL

1. Go to: `chrome://extensions/`
2. Find: "AiCan Read — Gemini Auto Capture"
3. Click extension icon (top-right) → **Options**
4. Change URL to: **`http://localhost:3003/api/pipeline`**
5. Click **Save**
6. Go back to extensions page, click **🔄 Reload**

### Step 3: Test

1. Go to: `https://gemini.google.com/share/da76faa7e082`
2. Click through ALL pages (use arrow keys)
3. Wait **8 seconds** without clicking
4. Check console (F12) for: **`[AiCan] POST → 200`** ✅

---

## ✅ Success Indicators

**Browser Console**:
```
[AiCan] Content script loaded
[AiCan] Extension context OK
[AiCan] POST → 200
```

**Next.js Terminal**:
```
[Pipeline] MODE 2: Processing extension manifest
[Pipeline] P0 PARITY PASS: 8 images, 8 audio
[Pipeline] SUCCESS: Job job_1234567890 ready
```

**Finder Window** (PIPELINE_JOBS):
```
job_1234567890/
├── assets/
│   ├── slide_1.image.png
│   ├── slide_1.audio.ogg
│   └── ...
└── openstory-manifest.json
```

---

## ❌ If Still Errors

### Still Getting 413?
- Body size config may not be working
- Try: Add to `vercel.json` or use middleware
- Post exact error for team review

### Still Getting 404?
- Server didn't restart properly
- Check: `curl http://localhost:3003/api/pipeline`
- Should return JSON, not HTML 404

### Getting Different Error?
- Post exact error message + stack trace
- Include both browser console and server terminal output

---

## 📝 What Changed

**Files Modified**:
1. `app/api/pipeline/route.ts` - Added MODE 2 manifest handling
2. `next.config.mjs` - Increased body size to 50MB
3. `sw.js` - Changed port 3000 → 3003
4. `options.html` - Updated default URL

**Why It Failed Before**:
- Grafana occupies port 3000
- Next.js auto-selected port 3003
- Extension was POSTing to wrong port
- Code changes not loaded (server not restarted)

---

## 🎯 Expected Outcome

- **Best case**: 200 OK, files created, ready for video rendering
- **Likely case**: Works, but may need minor tweaks
- **Worst case**: Different error, but we'll know exactly what

**Success Probability**: 40-50% (honest estimate)

---

## 🚨 Important Notes

1. **Extension IS capturing correctly** (413 proves this!)
2. **This is a backend/port issue**, not extraction issue
3. **Video rendering not implemented yet** (expected)
4. **Manual URL update required** (onInstalled doesn't fire on reload)

---

## 📞 Quick Support

**If it works**: Post screenshot of PIPELINE_JOBS folder!

**If it doesn't**: Post:
1. Exact error from browser console
2. Exact error from Next.js terminal
3. Result of: `curl http://localhost:3003/api/pipeline`

---

**Status**: Corrected configuration ready for testing  
**Confidence**: 40-50% (multiple unknowns remain)  
**Next**: User restart + test + report results


