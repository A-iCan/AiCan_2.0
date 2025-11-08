# BSX API Deployment Guide

## Status: DUAL DEPLOYMENT (Local + Production)

### Option A: Local Deployment (CURRENT - WORKING)

**Status:** ✅ LIVE

**Start Server:**
```bash
PORT=3001 npx ts-node server-standalone.ts
```

**Access:**
```bash
curl http://localhost:3001/api/v1/random-hand
```

**Response:**
```json
{
  "ok": true,
  "cards": ["2H", "3D", "4C", "5S", "6H", "7D", "8C", "9S", "TH", "JD", "QC", "KS", "AH"],
  "cardCount": 13,
  "timestamp": "2025-11-08T08:40:27.520Z"
}
```

**Endpoints:**
- `GET /api/v1/random-hand` - Generate random 13-card hand
- `GET /api/health` - Health check

---

### Option B: Production Deployment (Vercel)

**Status:** ⏳ DEPLOYING (Commit 92a3c8d96)

**Frontend URL:** https://binh-xap-sam.vercel.app

**API URL (when deployed):** https://binh-xap-sam.vercel.app/api/v1/random-hand

**Configuration:**
- vercel.json routes `/api/*` to `server-standalone.ts`
- Node.js 20 runtime
- 512MB memory, 30s timeout

**Deployment Strategy:**
1. Frontend: Static files (index.html + assets) - ✅ WORKING
2. API: Serverless Node.js function - ⏳ DEPLOYING
3. Integration: Frontend calls `/api/*` routes

---

### For Analyzer Usage

**Development (Local):**
```javascript
const API_BASE = 'http://localhost:3001';
const response = await fetch(`${API_BASE}/api/v1/random-hand`);
const hand = await response.json();
```

**Production (Vercel):**
```javascript
const API_BASE = 'https://binh-xap-sam.vercel.app';
const response = await fetch(`${API_BASE}/api/v1/random-hand`);
const hand = await response.json();
```

---

### Implementation Files

- `server-standalone.ts` - Express server with working endpoints
- `vercel.json` - Vercel routing configuration
- Frontend: `src/App.tsx` - React app

---

### Next Steps

1. ⏳ Wait for Vercel deployment (2-3 minutes)
2. ✅ Verify production API works
3. ✅ Connect frontend to API
4. ✅ Test end-to-end functionality

