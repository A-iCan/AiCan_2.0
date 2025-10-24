# Quick Start: Deploy License Verification Endpoint

⏱️ **Estimated Time:** 10-15 minutes  
🎯 **Goal:** Deploy serverless license verification to Vercel  
💰 **Revenue Impact:** $0 → $400 target

## Prerequisites

- GitHub account with access to this repository
- Vercel account (free tier is sufficient)
- Vercel CLI installed (optional, for local testing)

## 3-Step Deployment

### Step 1: Connect Repository to Vercel (2 minutes)

1. Go to [https://vercel.com/new](https://vercel.com/new)
2. Click "Import Project"
3. Select "Import Git Repository"
4. Choose `teano-uTTu-9788/AiCan_2.0`
5. Select branch: `copilot/deploy-license-verification-endpoint`

### Step 2: Configure Project (3 minutes)

1. **Project Name:** `devage-api`
2. **Framework Preset:** Other
3. **Root Directory:** `.` (leave as default)
4. **Build Command:** (leave empty - serverless functions don't need build)
5. **Output Directory:** (leave empty)
6. **Install Command:** `npm install` (automatically detected)

### Step 3: Deploy (5 minutes)

1. Click **"Deploy"**
2. Wait for deployment to complete (~2-3 minutes)
3. Note the deployment URL (e.g., `https://devage-api.vercel.app`)

## Verification

Once deployed, run the verification script:

```bash
# Make script executable (if not already)
chmod +x verify-deployment.sh

# Test your deployment
./verify-deployment.sh https://devage-api.vercel.app
```

Expected output:
```
✅ PASSED - Test 1: GET request (expecting 405)
✅ PASSED - Test 2: POST without body (expecting 400)
✅ PASSED - Test 3: POST with empty object (expecting 400)
✅ PASSED - Test 4: POST with invalid license (expecting 401)
✅ PASSED - Test 5: POST with valid license (expecting 200)
✅ PASSED - Test 6: OPTIONS request (expecting 200)

🎉 All tests passed! Endpoint is working correctly.
```

## Manual Test (Alternative)

If you don't have bash available:

```bash
# Test 1: Endpoint exists (should return 405, not 404)
curl https://devage-api.vercel.app/api/verify-license

# Test 2: Valid license verification
curl -X POST https://devage-api.vercel.app/api/verify-license \
  -H "Content-Type: application/json" \
  -d '{"licenseKey": "AICA-1234-5678-9012"}'
```

## Success Criteria

✅ Endpoint returns **405** for GET requests (not 404)  
✅ Endpoint returns **400** for invalid/missing parameters  
✅ Endpoint returns **401** for invalid license keys  
✅ Endpoint returns **200** for valid license keys  
✅ CORS headers are properly configured  

## Troubleshooting

### Issue: 404 Not Found

**Cause:** Vercel routing not configured properly  
**Solution:** Ensure `vercel.json` exists in root with correct routing

### Issue: 500 Internal Server Error

**Cause:** Function code error  
**Solution:** Check Vercel function logs:
```bash
vercel logs https://devage-api.vercel.app
```

### Issue: CORS errors in browser

**Cause:** Missing CORS headers  
**Solution:** Verify `vercel.json` includes CORS headers configuration

## Next Steps

1. ✅ Deploy endpoint
2. ✅ Verify with test script
3. 🔲 Integrate with Chrome extension (MV3)
4. 🔲 Update client applications to use new endpoint
5. 🔲 Implement real license database (replace mock)
6. 🔲 Set up monitoring and alerts

## Files Deployed

- `serverless/api/verify-license.js` - Main serverless function (173 lines)
- `vercel.json` - Vercel configuration with routing
- `package.json` - Node.js runtime configuration

## Documentation

- 📖 Full deployment guide: [GITHUB_COPILOT_DEPLOY_PROMPT.md](./GITHUB_COPILOT_DEPLOY_PROMPT.md)
- 📖 API documentation: [serverless/README.md](./serverless/README.md)
- 🧪 Test script: [verify-deployment.sh](./verify-deployment.sh)

## Support

If you encounter issues:
1. Check Vercel deployment logs
2. Run verification script for diagnostic output
3. Review the full deployment guide
4. Check Vercel documentation: https://vercel.com/docs

---

**Status:** ✅ Ready for deployment  
**Last Updated:** 2025-10-24  
**Branch:** copilot/deploy-license-verification-endpoint
