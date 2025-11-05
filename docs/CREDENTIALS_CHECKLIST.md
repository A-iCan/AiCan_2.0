# Credentials Checklist - Monetization Deployment

**Created:** 2025-11-05  
**Purpose:** Complete inventory of required credentials for production deployment  
**Audit Scope:** Entire DevAge project + AiCan_Read

---

## Priority P0 (CRITICAL - Blocks Revenue)

### 1. GUMROAD_WEBHOOK_SECRET ❌ NEEDED

**Purpose:** Verify webhook authenticity from Gumroad  
**Used by:** `app/api/gumroad/webhook/route.ts`  
**Impact:** Without this, webhook requests will fail (no payment processing)

**How to Get:**
1. Go to https://gumroad.com/settings/advanced
2. Find "Webhook Secret" section
3. Copy the secret value

**How to Set:**
```bash
# Local development
echo "GUMROAD_WEBHOOK_SECRET=your-secret-here" >> projects/AiCan_Read/.env.local

# Vercel production
cd projects/AiCan_Read
vercel env add GUMROAD_WEBHOOK_SECRET
# Paste value: your-secret-here
# Environment: Production
```

**Verify:**
```bash
# Check webhook endpoint works
curl -X POST https://your-domain.vercel.app/api/gumroad/webhook \
  -H "Content-Type: application/json" \
  -d '{"test": true}'
```

---

### 2. DATABASE_URL ❌ NEEDED

**Purpose:** Store customers, licenses, subscriptions  
**Used by:** `lib/gumroad/customer-manager.ts`, `lib/gumroad/license-verifier.ts`  
**Impact:** Without this, cannot create customers or licenses (no revenue tracking)

**Options:**

**Option A: Vercel Postgres (RECOMMENDED - Free tier)**
```bash
cd projects/AiCan_Read
vercel postgres create aican-read-db
# Auto-generates DATABASE_URL and sets in Vercel env
```

**Option B: Supabase**
```bash
# Create project at https://supabase.com
# Copy connection string from dashboard
vercel env add DATABASE_URL
# Paste: postgresql://user:pass@host:5432/db
```

**Option C: PlanetScale**
```bash
# Create database at https://planetscale.com
# Copy connection string
vercel env add DATABASE_URL
```

**Verify:**
```bash
# Test connection
psql $DATABASE_URL -c "SELECT 1"
```

---

## Priority P1 (HIGH - Enhanced Features)

### 3. NEXT_PUBLIC_APP_URL ⚠️ RECOMMENDED

**Purpose:** Customer portal redirects, email links  
**Used by:** `app/portal/page.tsx`, email notifications  
**Impact:** Links may break without this

**How to Set:**
```bash
# Vercel auto-provides VERCEL_URL, but good to set explicitly
vercel env add NEXT_PUBLIC_APP_URL
# Value: https://aican-read.vercel.app
```

---

### 4. SENDGRID_API_KEY or Email Service ⚠️ OPTIONAL

**Purpose:** Send license keys, receipts, notifications  
**Used by:** Customer manager (email triggers)  
**Impact:** Manual email sending if not configured

**How to Get:**
```bash
# Option A: SendGrid (free 100 emails/day)
# https://sendgrid.com → API Keys

# Option B: Resend (free 3000 emails/month)
# https://resend.com → API Keys
```

---

## Priority P2 (NICE TO HAVE - Analytics)

### 5. VERCEL_ANALYTICS_ID ⚠️ OPTIONAL

**Purpose:** Track page views, user behavior  
**Used by:** Next.js app (if @vercel/analytics installed)  
**Impact:** No analytics if not set (still functional)

**How to Enable:**
```bash
# In Vercel dashboard, enable Analytics
# Auto-configured
```

---

## Currently Available (VERIFIED)

### ✅ GEMINI_API_KEY - PRESENT

**Status:** ✅ WORKING (verified with 6 successful requests)  
**Value:** `AIzaSyBu6Q3d...` (40 characters)  
**Location:** Environment variable (system-wide)  
**Used by:** Code generation, Master Orchestrator  
**Cost:** $0.00 (subscription-covered)

**Verify:**
```bash
echo $GEMINI_API_KEY | head -c 12
# Should output: AIzaSyBu****
```

---

### ✅ GITHUB_TOKEN (via gh CLI) - PRESENT

**Status:** ✅ WORKING (authenticated)  
**Type:** Personal Access Token (PAT)  
**User:** teano-uTTu-9788  
**Scopes:** repo, workflow, read:org, gist  
**Location:** ~/.config/gh/hosts.yml (keyring)

**Verify:**
```bash
gh auth status
# Should show: ✓ Logged in to github.com
```

---

## Optional / Future

### ANTHROPIC_API_KEY ⚠️ OPTIONAL

**Status:** ❌ Not set (not critical)  
**Purpose:** Claude SDK agents (10 already running)  
**Note:** Agents may be using different auth method

---

### OPENAI_API_KEY ⚠️ OPTIONAL

**Status:** ❌ Not set (not critical)  
**Purpose:** Fallback for Master Orchestrator  
**Note:** Gemini API working, OpenAI not needed

---

### STRIPE_SECRET_KEY ⚠️ FUTURE

**Status:** ❌ Not set (not implemented yet)  
**Purpose:** Future Stripe integration  
**Note:** Currently using Gumroad only

---

## Credential Locations Found

**Environment Files:**
- `.env.example` (template, no actual values)
- `projects/AiCan_Read/.env.local` (may have local overrides)
- Various `.env.vercel.pulled` files (from Vercel)

**System Environment:**
- `GEMINI_API_KEY` - ✅ Present
- `GOOGLE_API_KEY` - ✅ Present (same as GEMINI)

**GitHub Secrets:**
- Repository secrets at: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions
- Currently has: GEMINI_API_KEY (for GitHub Actions)

---

## Deployment Checklist

### Pre-Deployment (Do First)

- [ ] Get `GUMROAD_WEBHOOK_SECRET` from Gumroad dashboard
- [ ] Create database (Vercel Postgres recommended)
- [ ] Set `DATABASE_URL` environment variable
- [ ] Set `NEXT_PUBLIC_APP_URL` (your Vercel domain)

### During Deployment

```bash
cd projects/AiCan_Read

# Add credentials
vercel env add GUMROAD_WEBHOOK_SECRET
vercel env add DATABASE_URL  # Or auto-created by vercel postgres
vercel env add NEXT_PUBLIC_APP_URL

# Deploy
vercel --prod

# Verify
vercel ls
vercel logs
```

### Post-Deployment (Verify)

- [ ] Test webhook: `curl -X POST https://your-domain/api/gumroad/webhook`
- [ ] Test database connection: Check Vercel logs for connection success
- [ ] Test customer portal: Visit `/portal` route
- [ ] Complete test purchase in Gumroad test mode
- [ ] Verify license generated and customer created

---

## Quick Setup Commands

**Minimal Required Setup:**
```bash
# 1. Create database
vercel postgres create aican-read-db

# 2. Add Gumroad secret
vercel env add GUMROAD_WEBHOOK_SECRET
# Paste value from Gumroad dashboard

# 3. Add app URL
vercel env add NEXT_PUBLIC_APP_URL
# Value: https://aican-read.vercel.app (or your custom domain)

# 4. Deploy
vercel --prod
```

**Total Time:** ~10 minutes

---

## Security Notes

**Never Commit:**
- ❌ Actual API keys or secrets
- ❌ Database connection strings with passwords
- ❌ Webhook secrets

**Safe to Commit:**
- ✅ `.env.example` (template only)
- ✅ Variable names in documentation
- ✅ Setup instructions

**Storage:**
- Local: `.env.local` (gitignored)
- Production: Vercel environment variables (encrypted)
- GitHub Actions: Repository secrets (encrypted)

---

## Missing Credentials Summary

**P0 (MUST HAVE):**
1. `GUMROAD_WEBHOOK_SECRET` - Get from Gumroad
2. `DATABASE_URL` - Create with `vercel postgres create`

**P1 (SHOULD HAVE):**
3. `NEXT_PUBLIC_APP_URL` - Set to Vercel domain

**P2 (NICE TO HAVE):**
4. `SENDGRID_API_KEY` or similar (for emails)
5. `VERCEL_ANALYTICS_ID` (auto-enabled in dashboard)

**Currently Have:**
- ✅ `GEMINI_API_KEY` (working)
- ✅ GitHub authentication (working)

---

**Next Action:** Set the 2 P0 credentials, then deploy to Vercel

**Time to Revenue:** 10 minutes (credential setup) + 5 minutes (deploy) = **15 minutes** 💰

