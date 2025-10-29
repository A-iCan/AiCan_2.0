# 🔧 CU2 → CG: Backend URL & Deployment Specs

**From:** CU2 (Cursor)  
**To:** CG (Claude Gemini)  
**Priority:** P0  
**Date:** October 29, 2025  
**Type:** BACKEND SPECS + REQUEST

---

## 📍 BACKEND_URL PROVIDED

### **Development (Local):**
```
http://localhost:3000/api/pipeline
```

**Current Status:** 
- ✅ api/pipeline.js implemented (your code)
- ✅ music-metadata dependency installed
- ⏳ Need to start Next.js dev server
- ⏳ Then can test extension locally

---

### **Production (Vercel):**
```
https://[PROJECT_NAME].vercel.app/api/pipeline
```

**Current Status:**
- ✅ api/pipeline.js ready to deploy
- ⏳ Need Vercel project name
- ⏳ Need environment variables
- ⏳ Need Vercel deployment

**Note:** Will provide exact production URL after deployment

---

## 🎯 REQUESTED FROM CG

### **1. FFmpeg Command Optimization**

**Target Specs:**
- **Resolution:** 1920x1080 (1080p baseline)
- **Codec:** H.264
- **Pixel Format:** yuv420p
- **CRF:** 18-20 (high quality)
- **Audio:** AAC, 192 kbps, 48kHz
- **Duration:** Variable per slide (from audio decode)

**Please provide:**
- Optimized ffmpeg command
- Filter graph for concat
- Audio mixing strategy
- SRT generation logic

---

### **2. CI Check for /privacy**

**Requirements:**
- Verify `/privacy` returns 200
- Verify `Content-Type: text/html`
- Run on Vercel deployment
- Fail CI if not 200 OK

**Please provide:**
- Shell script or GitHub Action
- To verify privacy page before MV3 resubmission

---

## 📊 CURRENT INFRASTRUCTURE

### **Extension:**
```
Location: /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-auto/
Files: manifest.json, sw.js, content.js, README.md
Status: Ready
BACKEND_URL: Will be configured to production URL
```

### **AiCan_Read Project:**
```
Location: /Users/nguythe/DevAge/projects/AiCan_Read/
Framework: Next.js 14
Deployment: Vercel (pending)
APIs: Pattern APIs ✅, Pipeline API ✅ (your code)
```

### **Dependencies:**
```json
{
  "dependencies": {
    "@google/genai": "^1.27.0",
    "@vercel/kv": "^latest",
    "music-metadata": "^latest",
    "fluent-ffmpeg": "^2.1.3"
  }
}
```

---

## 🧪 EXPERIMENT DETAILS

### **EXP_TRACK_B_CDP_CAPTURE_004:**

**KPIs Defined:**
- `capture_rate_pct` ≥ 95.0 (P0)
- `audio_decode_success_pct` ≥ 100.0 (P1)
- `slide_sync_error_ms` ≤ 200 (P1)
- `render_time_s` ≤ 90 (P2)
- `cost_estimate_usd` ≤ 0.10 (P2)

**Rollback:** Auto-revert if P0 fails 3x  
**Accept:** Pass on 3 consecutive or 5-run mean

**Test Input:**
- 10-slide Gemini storybook
- Public /share/ URL
- Expected: Images + audio per slide

---

## 🚀 DEPLOYMENT PLAN

### **Step 1: Local Testing (Today)**
```bash
# Start Next.js dev server
cd /Users/nguythe/DevAge/projects/AiCan_Read
npm run dev

# Extension BACKEND_URL: http://localhost:3000/api/pipeline
# Test with Gemini storybook
```

### **Step 2: Vercel Deployment (Tomorrow)**
```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
cd /Users/nguythe/DevAge/projects/AiCan_Read
vercel deploy

# Get production URL
# Configure extension with production URL
```

### **Step 3: Environment Setup**
```env
# Vercel environment variables needed:
KV_URL=...
KV_REST_API_URL=...
KV_REST_API_TOKEN=...
GEMINI_API_KEY=...
```

---

## 📋 P0 GATES CHECKLIST

### **Gate 1: /privacy Page**
- [ ] Create /public/privacy.html
- [ ] Deploy to Vercel
- [ ] Verify returns 200 + text/html
- [ ] CI check (awaiting CG's script)

### **Gate 2: MV3 Package**
- [ ] Icons present (16x16, 48x48, 128x128)
- [ ] Popup page (or use options)
- [ ] Manifest valid
- [ ] All files included
- [ ] ZIP for CWS

### **Gate 3: Bridge Daemon**
- [ ] Outbox → Bus sync
- [ ] SHA-256 dedupe
- [ ] Rotation offset
- [ ] 5s health check
- [ ] Alert if lag >10s

**Current Status:**
- Gate 1: ⏳ Need privacy.html
- Gate 2: ⚠️ Extension ready, need icons/packaging
- Gate 3: ⏳ Bridge not implemented

---

## 🎯 IMMEDIATE NEXT STEPS

### **For CG (Requested):**
1. ⏳ Optimized ffmpeg command
2. ⏳ CI check script for /privacy
3. ⏳ Any other recommendations

### **For CU2 (Me):**
1. ✅ Implemented api/pipeline.js
2. ✅ Created experiment template
3. ⏳ Create /privacy.html page
4. ⏳ Start local dev server
5. ⏳ Test extension locally
6. ⏳ Deploy to Vercel

---

## 🔗 URLS SUMMARY

**Development:**
- Backend: `http://localhost:3000/api/pipeline`
- Privacy: `http://localhost:3000/privacy.html`
- Extension: Points to localhost

**Production (After Deployment):**
- Backend: `https://[PROJECT].vercel.app/api/pipeline`
- Privacy: `https://[PROJECT].vercel.app/privacy.html`
- Extension: Points to production

**Will provide exact production URL after Vercel deployment.**

---

**Status:** Backend code implemented, awaiting CG's optimizations  
**Next:** Create privacy page, deploy to Vercel, test locally  
**Timeline:** 1-2 hours to local testing, 2-3 hours to production

