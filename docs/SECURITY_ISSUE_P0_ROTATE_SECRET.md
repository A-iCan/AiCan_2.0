# P0 Security Issue: Gumroad Secret Exposed - Immediate Rotation Required

**Created:** 2025-11-05  
**Severity:** P0 (Critical)  
**Status:** 🔴 **ACTION REQUIRED IMMEDIATELY**

---

## 🚨 Critical Security Finding

**Issue:** Gumroad webhook secret is exposed in code files committed to Git

**Secret:** `dNnCVFPBDJ1HdKHDNZzZJ9QIUjRreCDvtVm35U8lMIY`

**Impact:** 
- Secret is in Git history (permanent exposure)
- Anyone with repository access can forge webhook signatures
- Production webhook endpoint can be compromised

**Risk Level:** P0 (Critical - Immediate action required)

---

## Exposed Locations (5 files)

1. `docs/archive/dev-process/CU2_STORE_GUMROAD_OAUTH_CREDENTIALS.sh`
2. `SCRIPTS_SUMMARY.txt`
3. `scripts/deployment/add-env-vars-to-render.sh`
4. `scripts/deployment/add-env-vars-render-interactive.sh`
5. `scripts/deployment/add-env-vars-render-api.sh`

**Status:** All files are in Git history (permanent exposure)

---

## Immediate Action Plan

### Step 1: Rotate Gumroad Secret (2 minutes)

1. Go to https://gumroad.com/settings/advanced
2. Find "Webhook Secret" section
3. Click "Generate New Secret" or "Rotate Secret"
4. Copy the NEW secret value

**⚠️ WARNING:** Old secret will be invalidated immediately

---

### Step 2: Update Local Environment (1 minute)

```bash
cd projects/AiCan_Read
# Edit .env.local
nano .env.local
# Replace: GUMROAD_WEBHOOK_SECRET=dNnCVFPBDJ1HdKHDNZzZJ9QIUjRreCDvtVm35U8lMIY
# With: GUMROAD_WEBHOOK_SECRET=<NEW_SECRET>
```

---

### Step 3: Update Production Environments (3 minutes)

**For Vercel:**
```bash
cd projects/AiCan_Read
vercel env rm GUMROAD_WEBHOOK_SECRET production
vercel env add GUMROAD_WEBHOOK_SECRET production
# Paste: <NEW_SECRET>
```

**For Render:**
```bash
# Use Render dashboard or API
# Go to: https://dashboard.render.com
# Find service: aican-read-prod
# Update environment variable: GUMROAD_WEBHOOK_SECRET
# Value: <NEW_SECRET>
```

---

### Step 4: Remove Exposed Secret from Code (5 minutes)

**Action:** Remove secret from all deployment scripts

**Files to update:**
1. `scripts/deployment/add-env-vars-to-render.sh`
2. `scripts/deployment/add-env-vars-render-interactive.sh`
3. `scripts/deployment/add-env-vars-render-api.sh`

**Change:**
```bash
# BEFORE (EXPOSED):
["GUMROAD_WEBHOOK_SECRET"]="dNnCVFPBDJ1HdKHDNZzZJ9QIUjRreCDvtVm35U8lMIY"

# AFTER (SECURE):
["GUMROAD_WEBHOOK_SECRET"]="${GUMROAD_WEBHOOK_SECRET:-}"  # Read from environment
```

**For documentation files:**
- `docs/archive/dev-process/CU2_STORE_GUMROAD_OAUTH_CREDENTIALS.sh` - Add to `.gitignore` or redact
- `SCRIPTS_SUMMARY.txt` - Redact secret value

---

### Step 5: Verify Webhook Still Works (2 minutes)

**Test with Gumroad:**
1. Go to Gumroad dashboard → Products
2. Create a test product
3. Complete a test purchase
4. Verify webhook is received and processed correctly

**Manual test:**
```bash
# Test webhook endpoint
curl -X POST https://your-domain/api/gumroad/webhook \
  -H "Content-Type: application/json" \
  -H "X-Gumroad-Signature: <test_signature>" \
  -d '{"test": true}'
```

---

## Time Estimate

**Total Time:** 13 minutes
- Rotate secret: 2 minutes
- Update local: 1 minute
- Update production: 3 minutes
- Remove from code: 5 minutes
- Verify: 2 minutes

---

## Prevention (Future)

### ✅ DO:
- Use environment variables only
- Never hardcode secrets in code
- Use `.env.example` with placeholder values
- Use secret management tools (Vercel, Render, GitHub Secrets)

### ❌ DON'T:
- Commit secrets to Git
- Hardcode secrets in scripts
- Share secrets in documentation
- Include secrets in deployment scripts

---

## Security Best Practices

1. **Environment Variables Only:**
   ```bash
   # ✅ GOOD
   GUMROAD_WEBHOOK_SECRET="${GUMROAD_WEBHOOK_SECRET}"
   
   # ❌ BAD
   GUMROAD_WEBHOOK_SECRET="dNnCVFPBDJ..."
   ```

2. **Gitignore:**
   ```bash
   # ✅ Ensure .env.local is gitignored
   .env*.local
   .env
   ```

3. **Deployment Scripts:**
   ```bash
   # ✅ GOOD - Read from environment
   ["GUMROAD_WEBHOOK_SECRET"]="${GUMROAD_WEBHOOK_SECRET}"
   
   # ❌ BAD - Hardcoded
   ["GUMROAD_WEBHOOK_SECRET"]="dNnCVFPBDJ..."
   ```

---

## Status

**Current:** 🔴 **SECRET EXPOSED - ROTATION REQUIRED**

**After Rotation:** 🟢 **SECURE**

**Estimated Completion:** 13 minutes

---

**Next Action:** Rotate Gumroad secret immediately

**Correlation ID:** security-issue-p0-rotate-secret

