# Vercel Configuration Verification Checklist

**Project:** Binh Xap Sam (BSX)  
**Date:** 2025-11-07  
**SOP:** v24.1

---

## Domain Configuration

### Production Domain
- **Primary:** `binh-xap-sam.vercel.app`
- **Status:** ✅ Verified (HTTP 200)
- **Expected:** Should deploy from `binh-xap-sam-ai` branch

### Preview Domains
- **Pattern:** `binh-xap-sam-git-{branch}-{username}.vercel.app`
- **Example:** `binh-xap-sam-git-binh-xap-sam-ai-uttu-9788.vercel.app`

---

## Source Configuration

### Git Repository
- **Repository:** `A-iCan/AiCan_2.0`
- **Root Directory:** `blackjack-multiplayer-ais/binh-xap-sam`
- **Production Branch:** `binh-xap-sam-ai` ⚠️ **VERIFY IN VERCEL DASHBOARD**

### Current Branch Status
- **Local Branch:** `binh-xap-sam-ai`
- **Latest Commit:** `4cd87f8b0` (includes TypeScript fixes)
- **Fix Commit:** `70860f517` (TypeScript errors fixed)

---

## Vercel Dashboard Settings to Verify

### 1. Git Integration
**Path:** Settings → Git

**Required Settings:**
- ✅ **Production Branch:** `binh-xap-sam-ai` (NOT `main`)
- ✅ **Root Directory:** `blackjack-multiplayer-ais/binh-xap-sam`
- ✅ **Auto-deploy:** Enabled for production branch

**Action:** Verify Production Branch is set to `binh-xap-sam-ai`

---

### 2. Domains
**Path:** Settings → Domains

**Required Domains:**
- ✅ **Production:** `binh-xap-sam.vercel.app` (auto-generated)
- ⚠️ **Custom Domain:** (if configured)

**Action:** Verify domain points to correct project

---

### 3. Build & Deployment
**Path:** Settings → Build and Deployment

**Required Settings:**
- ✅ **Build Command:** `npm run build`
- ✅ **Output Directory:** `dist`
- ✅ **Install Command:** `npm install --legacy-peer-deps`
- ✅ **Framework Preset:** Vite
- ⚠️ **Build Machine:** Enhanced/Turbo (Pro account feature)

**Action:** Verify build settings match `vercel.json`

---

## Verification Steps

### Step 1: Check Vercel Dashboard
1. Go to: https://vercel.com/dashboard
2. Select project: `binh-xap-sam`
3. Navigate to: **Settings** → **Git**
4. Verify **Production Branch** = `binh-xap-sam-ai`

### Step 2: Check Latest Deployment
1. Go to: **Deployments** tab
2. Check latest deployment commit hash
3. Should match: `4cd87f8b0` (or later)
4. If showing `187b797`, deployment is from wrong commit

### Step 3: Verify Domain
1. Go to: **Settings** → **Domains**
2. Verify `binh-xap-sam.vercel.app` is listed
3. Check domain points to correct project

---

## Expected Configuration

```json
{
  "git": {
    "productionBranch": "binh-xap-sam-ai",
    "rootDirectory": "blackjack-multiplayer-ais/binh-xap-sam"
  },
  "domains": {
    "production": "binh-xap-sam.vercel.app"
  },
  "build": {
    "command": "npm run build",
    "outputDirectory": "dist",
    "installCommand": "npm install --legacy-peer-deps"
  }
}
```

---

## Common Issues

### Issue 1: Wrong Production Branch
**Symptom:** Deployments show old commits (e.g., `187b797`)  
**Fix:** Change Production Branch to `binh-xap-sam-ai` in Vercel Dashboard

### Issue 2: Wrong Root Directory
**Symptom:** Build fails or can't find files  
**Fix:** Set Root Directory to `blackjack-multiplayer-ais/binh-xap-sam`

### Issue 3: Domain Not Configured
**Symptom:** Domain doesn't resolve or shows wrong project  
**Fix:** Verify domain assignment in Settings → Domains

---

## Next Actions

1. ⏳ **Verify Production Branch** in Vercel Dashboard
2. ⏳ **Trigger New Deployment** from latest commit (`4cd87f8b0`)
3. ⏳ **Verify Domain** points to correct project
4. ⏳ **Monitor Deployment** for clean build (no TypeScript errors)

---

**Configuration Verified:** 2025-11-07T09:38:04Z  
**Correlation ID:** `cursor-1-vercel-config-verification-20251107T093804Z`  
**SOP Version:** v24.1

