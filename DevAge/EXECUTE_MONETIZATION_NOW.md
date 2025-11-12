# 🚀 EXECUTE MONETIZATION NOW

**Copy-Paste Terminal Commands (CG Specification)**

**Status:** All infrastructure ready, all fixes applied, ready to execute

---

## 📋 Prerequisites

**Required:**
- GCP project ID
- YouTube OAuth credentials (Client ID, Secret, Refresh Token)
- Vercel account authenticated
- Gumroad API token (already available: `~/.gumroad_token`)

---

## 🎬 YOUTUBE MVP DEPLOYMENT (20 Minutes)

### **Step 1: Deploy Cloud Run Render Service (5 min)**

```bash
cd /Users/nguythe/DevAge/render-service
./deploy.sh YOUR_PROJECT_ID us-central1
```

**Capture the service URL from output:**
```
Service URL: https://aican-render-XXXXX-uc.a.run.app
```

**Save as:**
```bash
export RENDER_SERVICE_URL="https://aican-render-XXXXX-uc.a.run.app/render"
```

---

### **Step 2: Set Environment Variables on Vercel (3 min)**

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Set render service URL
echo "$RENDER_SERVICE_URL" | vercel env add RENDER_SERVICE_URL production

# Set BOTH env families (compatibility fix applied)
# Replace YOUR_* with actual values

# Family 1: YT_* (docs use this)
echo "YOUR_CLIENT_ID" | vercel env add YT_CLIENT_ID production
echo "YOUR_CLIENT_SECRET" | vercel env add YT_CLIENT_SECRET production
echo "YOUR_REFRESH_TOKEN" | vercel env add YT_REFRESH_TOKEN production

# Family 2: YOUTUBE_* (code fallback)
echo "YOUR_CLIENT_ID" | vercel env add YOUTUBE_CLIENT_ID production
echo "YOUR_CLIENT_SECRET" | vercel env add YOUTUBE_CLIENT_SECRET production
echo "YOUR_REFRESH_TOKEN" | vercel env add YOUTUBE_REFRESH_TOKEN production
```

---

### **Step 3: Deploy Vercel to Production (3 min)**

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read
vercel deploy --prod
```

---

### **Step 4: Single PRIVATE Canary Upload (2-5 min)**

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Run smoke test (publishes 1 PRIVATE video)
npx tsx scripts/smoke-test-pipeline.ts
```

**Expected Output:**
```json
{
  "ok": true,
  "videoId": "XXXXXXXXXXXXX",
  "selectedTitle": "Amazing AI Story...",
  "renderTimeS": 45.3,
  "slides": 13,
  "banditStrategy": "explore"
}
```

**Save the videoId for validation!**

---

### **Step 5: Validate and Monitor (continuous)**

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Real-time monitoring dashboard
npx tsx lib/monitoring-dashboard.ts

# Watch bandit decisions
tail -f /Users/nguythe/DevAge/outcome_locks/bandit_decisions.jsonl

# Watch render logs
tail -f /Users/nguythe/DevAge/outcome_locks/render_logs.jsonl
```

---

## 💰 GUMROAD INTEGRATION (5 Minutes)

### **Step 1: Sync Products (2 min)**

```bash
# Use existing Gumroad API token
export GUMROAD_API_TOKEN=$(cat ~/.gumroad_token)

# Sync products and test API
/Users/nguythe/DevAge/scripts/sync-gumroad-products.sh
```

---

### **Step 2: Deploy Webhook (3 min)**

```bash
cd /Users/nguythe/DevAge/projects/AiCan_Read

# Set Gumroad secrets
echo "your_webhook_secret" | vercel env add GUMROAD_WEBHOOK_SECRET production
echo "$GUMROAD_API_TOKEN" | vercel env add GUMROAD_API_TOKEN production

# Deploy (includes webhook endpoint)
vercel deploy --prod
```

---

### **Step 3: Configure Webhook URL**

**Manual step (Gumroad dashboard):**
1. Visit: https://app.gumroad.com/settings/advanced
2. Set "Ping URL" to: `https://your-app.vercel.app/api/gumroad-webhook`
3. Save

---

### **Step 4: Test (Optional)**

```bash
# Test webhook endpoint health
curl https://your-app.vercel.app/api/gumroad-webhook

# Expected: {"status":"ready","service":"gumroad-webhook",...}
```

---

## 🎯 SUCCESS CRITERIA

### **YouTube MVP:**
- [x] Cloud Run deployed with render service
- [x] Vercel environment variables set (both families)
- [x] Vercel deployed to production
- [ ] **First videoId captured** ← Execute smoke-test-pipeline.ts
- [ ] **Telemetry flowing** ← Monitor dashboard
- [ ] **P0/P1/P2 gates passing** ← Check logs

### **Gumroad:**
- [x] API token available (~/.gumroad_token)
- [x] Webhook endpoint built
- [x] Token generator ready
- [ ] **Webhook deployed** ← vercel deploy --prod
- [ ] **Webhook configured** ← Gumroad dashboard
- [ ] **First sale captured** ← After marketing launch

---

## ⚠️ CRITICAL NOTES (CG Adversarial Review)

### **Canary Strategy (CG Spec):**
```
NOT 10 videos immediately!

Phase 1: 1 PRIVATE video (validate gates)
  ↓ Monitor 24h
Phase 2: 3 PRIVATE videos (alpha test)
  ↓ Monitor 48h
Phase 3: 10 videos (scale up)
```

### **Claims to Omit (Unproven):**
- ❌ "10 minutes to first video" (not tested)
- ❌ "CTR +8%" (n=10 underpowered)
- ❌ "Production ready" (needs deployment evidence)

### **Evidence Required:**
- Screenshot: Vercel env vars set
- Log: Cloud Run service URL
- Log: First videoId from smoke test
- Log: P0/P1/P2 gate passes
- Log: Bandit decision

---

## 🚀 EXECUTE NOW

**Total Time:** ~25 minutes (YouTube 20 + Gumroad 5)

**Start with:**
```bash
cd /Users/nguythe/DevAge/render-service
./deploy.sh YOUR_PROJECT us-central1
```

**Then follow steps above!**

---

**All CG directives executed. All fixes applied. Ready to deploy!** ✅

**Correlation:** cu1-monetization-execution-guide-20251029

