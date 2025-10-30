# PostgreSQL Database Setup (H3) - Parallel User Action

**Status:** Awaiting manual setup in Vercel dashboard
**Timeline:** 5 minutes manual + 2 minutes auto-deploy
**Parallel Execution:** Can happen while CC1 works on H2/H4

---

## 📋 Quick Setup Steps

### Step 1: Create PostgreSQL Database (Vercel Dashboard)
```
1. Go to: https://vercel.com/dashboard
2. Select project: AiCan_2.0
3. Click: "Storage" tab
4. Click: "Create Database" button
5. Select: "Create Postgres"
6. Accept default settings (Premium tier recommended)
7. Click: "Create"
```

### Step 2: Copy Connection String
```
After database creation:
1. Copy the "POSTGRES_URL" value
2. It will look like: "postgresql://user:password@host/database"
```

### Step 3: Set Environment Variable
```
1. Go to: AiCan_2.0 project Settings → Environment Variables
2. Click: "Add New"
3. Name: POSTGRES_URL
4. Value: <paste from Step 2>
5. Click: "Save"
6. Select environments: Production, Preview, Development (all three)
7. Click: "Add"
```

### Step 4: Trigger Redeploy
```
Option A (Automatic):
- Just commit new code to main (triggers auto-deploy)

Option B (Manual):
- Go to Deployments tab
- Click last deployment
- Click "Redeploy"
```

### Step 5: Verify Setup
```
After deploy (2-3 minutes):
- Go to https://aican-2-0.vercel.app/api/webhooks/gumroad-db
- You should see 405 error (Method Not Allowed)
- That's OK! It means the database client loaded successfully
```

---

## ✅ Verification Script (After Setup)

```bash
# Test if POSTGRES_URL is set and working
curl -X POST https://aican-2-0.vercel.app/api/webhooks/gumroad-db \
  -H "Content-Type: application/json" \
  -H "X-Gumroad-Signature: invalid-test" \
  -d '{"id":"test","price":99.99,"currency":"USD"}'

# Expected response: 401 (Invalid signature - but proves DB is connected)
# If you get error about POSTGRES_URL, database isn't set up yet
```

---

## 🚀 What Happens After Setup

1. **Auto-migration:** Database tables created automatically on first request
2. **Tables Created:**
   - `gumroad_events` - Individual sales
   - `revenue_daily` - Daily aggregation
   - `webhook_metadata` - Webhook audit trail
3. **Ready to Receive:** Gumroad webhook events start being captured

---

## ⚠️ Troubleshooting

**Problem:** "POSTGRES_URL is not defined"
- Solution: Check environment variables were saved in ALL three environments (prod/preview/dev)

**Problem:** Connection timeout
- Solution: Wait 5 minutes for database to fully initialize

**Problem:** Can't find Vercel Storage tab
- Solution: Make sure you're in AiCan_2.0 project (not another project)

---

**This can run in PARALLEL with H2/H4 work - no dependencies**

Once set, we proceed with functional testing.
