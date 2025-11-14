# API Endpoint Troubleshooting - Root Cause Analysis

**Date:** 2025-11-07  
**Correlation ID:** `cursor-1-api-troubleshooting-20251107T130000Z`  
**SOP:** v24.1  
**Priority:** P0

---

## Problem Identified

**Symptom:** 100% API failure rate (HTTP 404) in load test  
**Root Cause:** API endpoint path mismatch + Vercel routing configuration missing

---

## Root Cause Analysis

### Issue 1: API Route Path Mismatch

**Server Definition:**
- File: `api/server.ts`
- Route: `app.post('/v1/arrangement/suggest', ...)`
- **Actual Path:** `/v1/arrangement/suggest` (no `/api` prefix)

**Load Test Script:**
- File: `scripts/automated-load-test.js`
- Call: `fetch('/api/v1/arrangement/suggest', ...)`
- **Expected Path:** `/api/v1/arrangement/suggest`

**Mismatch:** Server route is `/v1/arrangement/suggest` but script calls `/api/v1/arrangement/suggest`

---

### Issue 2: Vercel Routing Configuration Missing

**Current `vercel.json`:**
```json
{
  "version": 2,
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "framework": "vite"
}
```

**Missing:**
- No `routes` configuration
- No `functions` configuration for `api/server.ts`
- Vercel doesn't know how to route `/api/*` requests

---

## Fixes Applied

### Fix 1: Update Vercel Configuration

**Added:**
- `routes` configuration to map `/api/*` to `/api/server.ts`
- `functions` configuration for serverless function settings

**Updated `vercel.json`:**
```json
{
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "/api/server.ts"
    },
    {
      "src": "/(.*)",
      "dest": "/index.html"
    }
  ],
  "functions": {
    "api/server.ts": {
      "memory": 1024,
      "maxDuration": 30
    }
  }
}
```

---

### Fix 2: Update Server Export for Vercel

**Issue:** Server was using `require.main === module` check (CommonJS pattern)  
**Fix:** Simplified to `export default app` for Vercel serverless function

**Updated `api/server.ts`:**
```typescript
// Vercel serverless function handler
export default app;
```

---

### Fix 3: Verify API Route Path

**Server Route:** `/v1/arrangement/suggest`  
**Vercel Routing:** `/api/(.*)` → `/api/server.ts`  
**Final Path:** `/api/v1/arrangement/suggest` ✅

**Load Test Script:** Already correct (`/api/v1/arrangement/suggest`)

---

## Testing Plan

### Test 1: Verify API Endpoint (After Deployment)

**Command:**
```bash
curl -X POST https://binh-xap-sam.vercel.app/api/v1/arrangement/suggest \
  -H "Content-Type: application/json" \
  -d '{"cards":["AS","2S","3S","4S","5S","6S","7S","8S","9S","TS","JS","QS","KS"],"mode":"heuristic"}'
```

**Expected Result:** HTTP 200 with arrangement data

---

### Test 2: Re-run Load Test (After Deployment)

**Command:**
```bash
node scripts/automated-load-test.js
```

**Expected Result:** Success rate > 95% (instead of 0%)

---

## Deployment Steps

1. **Commit Changes:**
   - `vercel.json` (routing configuration)
   - `api/server.ts` (export fix)

2. **Push to Repository:**
   - Vercel will auto-deploy

3. **Verify Deployment:**
   - Check Vercel deployment logs
   - Test API endpoint manually
   - Re-run load test

---

## Expected Outcome

**Before Fix:**
- API calls: 0/100 successful (100% failure)
- Error: HTTP 404
- Root cause: Routing configuration missing

**After Fix:**
- API calls: 95+/100 successful (>95% success rate)
- Error: None (or <5% for edge cases)
- Root cause: Resolved (routing configured)

---

**Document Created:** 2025-11-07T13:00:00Z  
**Correlation ID:** `cursor-1-api-troubleshooting-20251107T130000Z`  
**SOP Version:** v24.1

