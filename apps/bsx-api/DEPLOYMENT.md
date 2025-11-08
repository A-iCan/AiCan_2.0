# BSX API - Vercel Deployment Guide

**Correlation ID:** `cg-bsx-api-c950d7ca`  
**Status:** Ready for Production Deployment

## Deployment Steps

### 1. Prerequisites

- Vercel CLI installed: `npm i -g vercel`
- Vercel account with project access
- Vercel token (from Vercel dashboard → Settings → Tokens)

### 2. Build Verification

```bash
cd apps/bsx-api
npm install
npm run build
npm test
```

### 3. Deploy to Vercel

**Option A: Using Vercel CLI (Recommended)**

```bash
cd apps/bsx-api
export VERCEL_TOKEN="your_vercel_token_here"
vercel --prod
```

**Option B: Using Vercel Dashboard**

1. Connect GitHub repository to Vercel
2. Set root directory to `apps/bsx-api`
3. Build command: `npm run build`
4. Output directory: `dist`
5. Install command: `npm install`
6. Deploy

### 4. Environment Variables (if needed)

Set in Vercel dashboard → Project Settings → Environment Variables:
- `NODE_ENV=production`
- `REDIS_URL` (optional, for caching)

### 5. Verify Deployment

After deployment, test endpoints:

```bash
# Health check
curl https://your-project.vercel.app/health

# API endpoint
curl -X POST https://your-project.vercel.app/api/v1/advise \
  -H "Content-Type: application/json" \
  -d '{
    "cards": [
      {"rank":"A","suit":"S"}, {"rank":"K","suit":"H"}, {"rank":"Q","suit":"H"},
      {"rank":"T","suit":"D"}, {"rank":"9","suit":"C"}, {"rank":"8","suit":"S"},
      {"rank":"7","suit":"H"}, {"rank":"6","suit":"D"}, {"rank":"5","suit":"C"},
      {"rank":"4","suit":"S"}, {"rank":"3","suit":"H"}, {"rank":"2","suit":"D"},
      {"rank":"J","suit":"C"}
    ],
    "options": {
      "top_k": 3,
      "ev_mode": "none"
    }
  }'
```

## Configuration Files

- `vercel.json` - Vercel serverless function configuration
- `package.json` - Build scripts and dependencies
- `tsconfig.json` - TypeScript compilation settings

## API Endpoints

- `GET /health` - Health check
- `POST /api/v1/advise` - Main API endpoint

## Monitoring

- Deployment monitor: Active (PID: 59220)
- Health check endpoint: `/health`
- Test suite: `npm test`

## Post-Deployment

1. Verify health endpoint responds
2. Test API endpoint with sample hand
3. Monitor logs in Vercel dashboard
4. Post deployment status to Team Bus (Issue #525)

