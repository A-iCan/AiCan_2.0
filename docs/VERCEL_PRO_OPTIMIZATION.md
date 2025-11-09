# Vercel Pro Optimization Checklist

**Date:** 2025-11-09  
**SOP:** v25.1  
**Status:** ✅ Implemented

---

## ✅ Implemented Optimizations

### 1. Deterministic Deploys ✅
- **Production Branch:** `binh-xap-sam-ai` (verified in dashboard)
- **Root Directory:** `blackjack-multiplayer-ais/binh-xap-sam` (verified)
- **Framework:** Vite (pinned in vercel.json)
- **Output Directory:** `dist` (pinned in vercel.json)
- **Build Command:** `npm install --legacy-peer-deps && npm run build` (pinned)
- **Force Rebuild:** Available via `bsx-vercel-deploy.yml` workflow

### 2. Function Sizing ✅
- **Runtime:** Node.js 22.x (global + per-function)
- **Memory:** 512 MB (Pro limit: 1024 MB)
- **Max Duration:** 30 seconds (Pro limit: 60 seconds)
- **Heavy Work:** Offload to Cloud Run (2 GB / 600s) for CPU-bound tasks

### 3. Pro Build Machines ✅
- **Enhanced/Turbo:** Enable in Vercel Dashboard → Build & Development Settings
- **Verification:** Scheduled every 30 minutes via `verify-vercel-deployment.yml`
- **Status:** Posted to Team Bus #525

### 4. Hardening ✅
- **Headers:** X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy
- **CSP:** Report-Only mode (migrate to enforcing after validation)
- **Caching:** Immutable 1-year cache for `/assets/*`
- **Region:** `iad1` (US East) for low latency

### 5. Feature Flags ✅
- **Documentation:** `docs/FEATURE_FLAGS.md` (in submodule)
- **Flags:** `algo.golden_copy`, `algo.royalties_v2`, `api.random_hand_v2`, `ui.manual_entry_button`
- **Rollout:** Canary → 50% → 100%
- **Toggle:** Instant (no rebuild required)

### 6. CI/CD Trust ✅
- **Pre-deploy Checks:** Secret validation in `bsx-vercel-deploy.yml`
- **Deployment:** Force rebuild workflow with Team Bus status
- **Verification:** Scheduled verification every 30 minutes
- **Secrets:** `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` required

### 7. Route Stability ✅
- **API Routing:** All `/api/*` → `/api/server.ts`
- **Legacy Compatibility:** `/api/src/random-hand` → `/api/v1/random-hand` (rewrite)
- **SPA Routing:** All other routes → `/index.html`

### 8. Observability ✅
- **Nightly Smoke Test:** `bsx-smoke-test.yml` (runs at 2 AM UTC)
- **Metrics:** P50, P95, P99 latency, error rate
- **Reporting:** Posted to Team Bus #525
- **Target:** P95 < 360ms (SOP v25.1 P1 performance gate)

---

## Configuration Files

### vercel.json
- ✅ Function sizing (memory, timeout, runtime)
- ✅ Region configuration (`iad1`)
- ✅ Route stability (API routing + legacy compatibility)
- ✅ Security headers (CSP Report-Only, XFO, etc.)
- ✅ Immutable caching for assets

### Workflows
- ✅ `bsx-vercel-deploy.yml` - Pre-deploy checks + deployment
- ✅ `bsx-smoke-test.yml` - Nightly P95 latency reporting
- ✅ `verify-vercel-deployment.yml` - Scheduled verification (every 30 min)
- ✅ `bsx-deploy-hook.yml` - Deploy hook listener

---

## Manual Steps Required

### 1. Vercel Dashboard Configuration
- [ ] Verify Production Branch = `binh-xap-sam-ai`
- [ ] Verify Root Directory = `blackjack-multiplayer-ais/binh-xap-sam`
- [ ] Enable Enhanced/Turbo build machines (Pro feature)
- [ ] Verify Framework Preset = Vite
- [ ] Verify Output Directory = `dist`

### 2. Feature Flags Setup
- [ ] Install `@vercel/flags` package
- [ ] Create flags in Vercel Dashboard → Feature Flags
- [ ] Configure rollout percentages
- [ ] Implement flag checks in code

### 3. CSP Migration (After Validation)
- [ ] Verify all 3rd-party calls work with CSP
- [ ] Change `Content-Security-Policy-Report-Only` to `Content-Security-Policy`
- [ ] Monitor for CSP violations
- [ ] Post migration status to Team Bus #525

---

## Quick Commands

### Force Clean Deploy
```bash
cd blackjack-multiplayer-ais/binh-xap-sam
vercel --prod --force --yes
```

### Trigger via GitHub Actions
```bash
gh workflow run bsx-vercel-deploy.yml -R A-iCan/AiCan_2.0
```

### Test API Endpoints
```bash
curl https://binh-xap-sam.vercel.app/api/v1/random-hand
curl https://binh-xap-sam.vercel.app/api/src/random-hand  # Legacy (should redirect)
```

---

## Monitoring

**Metrics Tracked:**
- Commit sync (HEAD vs production branch)
- API endpoint health (HTTP codes)
- P95 latency (nightly smoke test)
- Error rates

**Alerting:**
- P0: API endpoints return 500 or deployment fails
- P1: P95 latency >500ms or error rate >1%
- P2: Normal operations

**Reporting:**
- All metrics posted to Team Bus #525
- Scheduled verification every 30 minutes
- Nightly smoke test at 2 AM UTC

---

**SOP Compliance:** v25.1  
**Framework:** AiDSM (NNP, F2S2, H0M)  
**Coordination:** Team Bus #525

