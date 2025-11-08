# BSX API Deployment Guide

## Overview

This guide documents the deployment of the Binh Xap Sam (Chinese Poker) API to Vercel with co-located backend and frontend.

## Architecture

```
binh-xap-sam/
├── api/
│   └── bsx/
│       ├── route.ts          # 🔥 NEW: Serverless function endpoint
│       ├── README.md          # API documentation
│       └── __tests__/
│           └── route.test.ts  # Unit tests
├── utils/
│   └── bsxApi.ts             # 🔥 NEW: Type-safe frontend client
├── index.html                 # ✅ UPDATED: Removed CDN Tailwind
├── index.css                  # Tailwind entry point
├── vercel.json               # ✅ UPDATED: Added BSX route
└── package.json              # ✅ UPDATED: Added Tailwind deps
```

## Pre-Deployment Checklist

- [x] Tailwind CDN removed from HTML
- [x] Tailwind build dependencies installed
- [x] API endpoint created and tested
- [x] Vercel routing configured
- [x] Tests passing (7 unit + 5 smoke)
- [x] Build successful
- [x] Security scan clean

## Deployment Steps

### 1. Install Dependencies

```bash
cd binh-xap-sam
npm install --legacy-peer-deps
```

### 2. Run Tests

```bash
# Unit tests
npm test -- --config=jest.config.js --testPathPattern=route.test.ts

# Smoke tests
npx tsx scripts/test-bsx-api.ts
```

### 3. Build Production Assets

```bash
npm run build
```

Expected output:
```
dist/index.html           0.81 kB │ gzip:   0.45 kB
dist/assets/index-*.css  25.44 kB │ gzip:   5.22 kB
dist/assets/index-*.js  464.38 kB │ gzip: 115.97 kB
```

### 4. Deploy to Vercel

```bash
vercel --prod
```

Or via Git push (automatic deployment):
```bash
git push origin main
```

## Vercel Configuration

The project uses Vite framework with serverless functions:

```json
{
  "version": 2,
  "framework": "vite",
  "buildCommand": "npm install --legacy-peer-deps && npm run build",
  "outputDirectory": "dist",
  "functions": {
    "api/bsx/route.ts": {
      "memory": 512,
      "maxDuration": 10
    }
  },
  "routes": [
    {
      "src": "/api/bsx",
      "dest": "/api/bsx/route.ts"
    }
  ]
}
```

## Environment Variables

No environment variables required for the BSX endpoint. The logic is self-contained.

## Post-Deployment Verification

### 1. Health Check

```bash
curl https://your-domain.vercel.app/api/bsx \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"cards":["AS","KS","QS","JS","TS","9S","8S","7S","6S","5S","4S","3S","2S"],"variant":"13"}'
```

Expected response:
```json
{
  "ok": true,
  "arrangement": {
    "top": ["AS", "KS", "QS"],
    "middle": ["JS", "TS", "9S", "8S", "7S"],
    "bottom": ["6S", "5S", "4S", "3S", "2S"]
  }
}
```

### 2. Frontend Verification

1. Visit: `https://your-domain.vercel.app`
2. Verify Tailwind styles are applied (no 404s in console)
3. Test the card arrangement interface
4. Check that API calls succeed

### 3. Performance Check

Monitor in Vercel Dashboard:
- Function execution time (should be < 1s)
- Memory usage (should be < 512MB)
- Error rate (should be 0%)

## Rollback Procedure

If deployment fails:

```bash
# Revert to previous deployment
vercel rollback

# Or via Git
git revert HEAD
git push origin main
```

## Monitoring

Set up monitoring for:
- API response times
- Error rates
- Function invocations
- Client-side errors (via Vercel Analytics)

## Troubleshooting

### Issue: Tailwind styles not loading

**Solution:** Verify build includes CSS:
```bash
ls -lh dist/assets/*.css
```

### Issue: API endpoint returns 404

**Solution:** Check vercel.json routing:
```bash
grep -A5 "api/bsx" vercel.json
```

### Issue: Function timeout

**Solution:** Check function logs in Vercel dashboard:
```bash
vercel logs --function=api/bsx/route.ts
```

## Production URLs

- **Frontend:** `https://your-domain.vercel.app`
- **API Endpoint:** `https://your-domain.vercel.app/api/bsx`
- **Health Check:** `https://your-domain.vercel.app/health`

## Support

For issues, see:
- API Documentation: `api/bsx/README.md`
- Test Suite: `api/bsx/__tests__/route.test.ts`
- Smoke Tests: `scripts/test-bsx-api.ts`
