# GitHub Copilot Deployment Guide - License Verification Endpoint

## 🎯 Quick Deploy Summary

**Target:** Deploy license verification serverless endpoint to Vercel  
**File:** `serverless/api/verify-license.js` (110 lines)  
**Endpoint:** `https://devage-api.vercel.app/api/verify-license`  
**Expected Response:** 405/400 (not 404) - confirms endpoint is live  
**Time Critical:** 2.7 hours to gate | $0 → $400 revenue target  
**Branch:** `copilot/deploy-license-verification-endpoint`  
**Status:** ✅ Ready for deployment

---

## 📋 Pre-Deployment Checklist

- [x] License verification endpoint created (`serverless/api/verify-license.js`)
- [x] CORS headers configured for cross-origin access
- [x] Error handling for 400, 401, 405, 500 status codes
- [x] POST method support for license verification
- [x] GET/other methods return 405 Method Not Allowed
- [ ] Vercel project configured
- [ ] Environment variables set (if needed)
- [ ] Endpoint deployed and tested

---

## 🚀 Deployment Steps

### Step 1: Verify File Exists
```bash
# Confirm the serverless function is ready
ls -la serverless/api/verify-license.js
```

Expected output: File should exist with ~110 lines (5.3KB)

### Step 2: Create Vercel Configuration

Create or update `vercel.json` in the project root:

```json
{
  "version": 2,
  "name": "devage-api",
  "builds": [
    {
      "src": "serverless/api/**/*.js",
      "use": "@vercel/node"
    }
  ],
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "/serverless/api/$1.js"
    }
  ],
  "headers": [
    {
      "source": "/api/(.*)",
      "headers": [
        { "key": "Access-Control-Allow-Credentials", "value": "true" },
        { "key": "Access-Control-Allow-Origin", "value": "*" },
        { "key": "Access-Control-Allow-Methods", "value": "GET,OPTIONS,PATCH,DELETE,POST,PUT" },
        { "key": "Access-Control-Allow-Headers", "value": "X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version, Authorization" }
      ]
    }
  ]
}
```

### Step 3: Push to GitHub

```bash
# Stage all changes
git add serverless/api/verify-license.js vercel.json GITHUB_COPILOT_DEPLOY_PROMPT.md

# Commit with descriptive message
git commit -m "feat: Add license verification serverless endpoint for Vercel deployment"

# Push to remote branch
git push origin copilot/deploy-license-verification-endpoint
```

### Step 4: Deploy to Vercel

#### Option A: Using Vercel CLI (Recommended)
```bash
# Install Vercel CLI if not already installed
npm install -g vercel

# Login to Vercel
vercel login

# Deploy to production
vercel --prod

# Note the deployed URL (should be devage-api.vercel.app)
```

#### Option B: Using Vercel Dashboard
1. Go to https://vercel.com/dashboard
2. Click "Add New Project"
3. Import from GitHub: `teano-uTTu-9788/AiCan_2.0`
4. Select branch: `copilot/deploy-license-verification-endpoint`
5. Project name: `devage-api`
6. Root directory: `.` (project root)
7. Click "Deploy"

#### Option C: Using GitHub Integration
If Vercel is connected to your GitHub:
1. Push changes to the branch
2. Vercel will auto-deploy
3. Check deployment status in Vercel dashboard

---

## ✅ Verification & Testing

### Test 1: Endpoint Exists (GET request should return 405)
```bash
curl -X GET https://devage-api.vercel.app/api/verify-license
```

**Expected Response:**
```json
{
  "success": false,
  "error": "Method Not Allowed",
  "message": "This endpoint only accepts POST requests",
  "allowedMethods": ["POST", "OPTIONS"]
}
```
**Status Code:** 405 ✅

### Test 2: Missing License Key (POST without body)
```bash
curl -X POST https://devage-api.vercel.app/api/verify-license \
  -H "Content-Type: application/json"
```

**Expected Response:**
```json
{
  "success": false,
  "error": "Bad Request",
  "message": "Missing or invalid licenseKey parameter",
  "required": ["licenseKey"],
  "optional": ["productId", "userId"]
}
```
**Status Code:** 400 ✅

### Test 3: Valid License Verification
```bash
curl -X POST https://devage-api.vercel.app/api/verify-license \
  -H "Content-Type: application/json" \
  -d '{
    "licenseKey": "AICA-1234-5678-9012",
    "productId": "aican-pro",
    "userId": "user123"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "License verified successfully",
  "data": {
    "licenseKey": "AICA-****-****-9012",
    "valid": true,
    "expiresAt": "2026-10-24T...",
    "features": ["karaoke_processing", "vietnamese_correction", "audio_isolation"],
    "productId": "aican-pro"
  }
}
```
**Status Code:** 200 ✅

### Test 4: Invalid License Format
```bash
curl -X POST https://devage-api.vercel.app/api/verify-license \
  -H "Content-Type: application/json" \
  -d '{"licenseKey": "invalid-key"}'
```

**Expected Response:**
```json
{
  "success": false,
  "error": "Unauthorized",
  "message": "Invalid or expired license key",
  "details": "Invalid license key format"
}
```
**Status Code:** 401 ✅

### Test 5: CORS Preflight
```bash
curl -X OPTIONS https://devage-api.vercel.app/api/verify-license \
  -H "Origin: https://example.com" \
  -H "Access-Control-Request-Method: POST"
```

**Expected:** Status 200 with CORS headers ✅

---

## 🔧 Environment Variables (Optional)

If implementing database-backed license verification, add these in Vercel dashboard:

```bash
# Database connection
DATABASE_URL=postgresql://...

# License service API (if using external validation)
LICENSE_API_URL=https://...
LICENSE_API_KEY=...

# Encryption keys
LICENSE_ENCRYPTION_KEY=...
```

To set environment variables:
1. Go to Vercel Dashboard → Project Settings
2. Click "Environment Variables"
3. Add each variable with appropriate scope (Production/Preview/Development)

---

## 📊 Success Metrics

- ✅ Endpoint returns 405 for GET (not 404)
- ✅ Endpoint returns 400 for invalid requests
- ✅ Endpoint returns 401 for invalid licenses
- ✅ Endpoint returns 200 for valid licenses
- ✅ CORS headers properly configured
- ✅ Response time < 1000ms
- ✅ Zero downtime deployment

---

## 🐛 Troubleshooting

### Issue: 404 Not Found
**Solution:** Check vercel.json routing configuration. Ensure the path mapping is correct:
```json
{
  "src": "/api/(.*)",
  "dest": "/serverless/api/$1.js"
}
```

### Issue: 500 Internal Server Error
**Solution:** Check Vercel function logs:
```bash
vercel logs https://devage-api.vercel.app
```

### Issue: CORS Errors
**Solution:** Verify CORS headers in both vercel.json and the function itself. Ensure OPTIONS method is handled.

### Issue: Function Timeout
**Solution:** Vercel serverless functions have a 10-second timeout on Hobby plan, 60 seconds on Pro. Optimize function or upgrade plan.

---

## 📈 Revenue Impact

**Current State:** $0 revenue (endpoint not deployed)  
**After Deployment:** $400 target (license verification enables paid features)  
**Time to Deploy:** ~15 minutes  
**ROI:** Infinite (no deployment cost on Vercel Hobby plan)

---

## 🔗 Related Resources

- **Vercel Serverless Functions:** https://vercel.com/docs/functions/serverless-functions
- **Node.js Runtime:** https://vercel.com/docs/functions/serverless-functions/runtimes/node-js
- **Vercel CLI:** https://vercel.com/docs/cli
- **CORS Configuration:** https://vercel.com/docs/edge-network/headers#cors

---

## 📝 Post-Deployment Tasks

1. **Monitor Function Performance**
   - Check Vercel Analytics for response times
   - Monitor error rates in Vercel dashboard

2. **Implement Real License Validation**
   - Replace mock verification with database lookup
   - Add license key generation system
   - Implement expiration date checking

3. **Security Hardening**
   - Add rate limiting (Vercel Edge Config)
   - Implement request signing
   - Add IP allowlisting if needed

4. **Documentation**
   - Update API documentation with endpoint details
   - Add to Postman/Swagger collection
   - Document integration steps for clients

---

## ✨ Next Steps After Successful Deploy

1. Test endpoint with curl commands above
2. Integrate into Chrome extension (MV3)
3. Update client applications to use new endpoint
4. Monitor usage and errors
5. Implement proper license database
6. Set up alerts for endpoint downtime

---

**Status:** 🟢 Ready for deployment  
**Estimated Deploy Time:** 15 minutes  
**Last Updated:** 2025-10-24  
**Maintained By:** AiCan DevOps Team
