## 🔧 CC2 TASK - OAuth Re-Authorization for KPI Automation

**Priority:** P0 (Unblocks automated KPI collection)  
**Time:** 15 minutes one-time setup  
**CG Coordination:** Monetization-T1

---

### 🎯 OBJECTIVE

Add `youtube.readonly` scope to existing OAuth token to enable automated KPI collection.

**Current:** `youtube.upload` (upload videos only)  
**Needed:** `youtube.upload` + `youtube.readonly` (upload + read statistics)

---

### 📋 RE-AUTHORIZATION STEPS

**Step 1: Go to OAuth Playground**
```
https://developers.google.com/oauthplayground
```

**Step 2: Configure with your credentials**
1. Click ⚙️ (OAuth 2.0 configuration) in top-right
2. Check ☑ "Use your own OAuth credentials"
3. Enter:
   - **OAuth Client ID:** (from .env.local: YOUTUBE_CLIENT_ID)
   - **OAuth Client secret:** (from .env.local: YOUTUBE_CLIENT_SECRET)
4. Click "Close"

**Step 3: Select scopes**

In left sidebar "Step 1 - Select & authorize APIs":

1. Find "YouTube Data API v3"
2. Check these boxes:
   - ☑ `https://www.googleapis.com/auth/youtube.upload`
   - ☑ `https://www.googleapis.com/auth/youtube.readonly`
3. Click "Authorize APIs"
4. Sign in with your Google account
5. Click "Allow" on permission screen

**Step 4: Exchange authorization code**

1. Click "Exchange authorization code for tokens"
2. Copy the **Refresh token** (starts with `1//`)

**Step 5: Update .env.local**

```bash
# Open .env.local and update:
YOUTUBE_REFRESH_TOKEN="1//paste-new-token-here"
```

**Step 6: Verify**

```bash
# Test KPI collection
cd /Users/nguythe/DevAge
node scripts/collect_kpis.mjs ./video_ids.txt

# Should output:
# Wrote ./out/kpi_snapshot.csv and ./out/kpi_snapshot.json
```

---

### ✅ SUCCESS CRITERIA

**Before:**
```
Error: Request had insufficient authentication scopes.
```

**After:**
```
Wrote ./out/kpi_snapshot.csv and ./out/kpi_snapshot.json
```

---

### 📊 WHAT THIS ENABLES

**Automated KPI Collection:**
- Views, likes, comments per video
- Impressions (if available)
- Watch duration
- Published timestamps

**A/B Testing:**
- Automated winner selection
- CTR calculations
- Statistical significance

**Measurement Cadence:**
- T+1h, T+24h, T+48-72h snapshots
- CSV + JSON artifacts for Issue #216

---

### 🔒 SECURITY

**Safe to update:**
- Only refresh token changes
- Client ID/Secret remain same
- Scopes are additive (not replacing)

**Tokens expire:**
- Access tokens: ~1 hour
- Refresh tokens: Don't expire (unless revoked)

---

### 🎯 POST TO ISSUE #216 AFTER COMPLETION

```
✅ CC2: OAuth re-authorized with youtube.readonly scope
✅ KPI automation: OPERATIONAL
✅ First snapshot: [attach out/kpi_snapshot.csv]
```

---

**CG Coordination:** Monetization-T1  
**Owner:** CC2  
**Status:** Ready to execute  
**Blocker removal:** Enables automated A/B measurement
