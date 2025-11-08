# Jules API Key Test Guide — Based on Official Documentation

**Source:** Official Google Jules API Documentation  
**Authority:** Standard Operating Procedure v24.1  
**Timestamp:** 2025-11-05T11:15:00Z

---

## USER'S CRITICAL INSIGHT (Correct)

**Official Jules API Documentation:**
- **Endpoint:** `https://jules.googleapis.com` ✅
- **Authentication:** API key via `X-Goog-Api-Key` header ✅
- **OAuth2:** NOT required for Jules API itself ✅

**Our Code (Verified Correct):**
```python
# aican/agents/jules_integration.py line 73
self.api_endpoint = "https://jules.googleapis.com/v1alpha/sessions"  ✅

# line 170
headers = {
    "Content-Type": "application/json",
    "X-Goog-Api-Key": self.api_key  ✅
}
```

**Endpoint:** ✅ CORRECT  
**Auth Method:** ✅ CORRECT  
**Result:** 8/8 failures ❌

**Hypothesis:** JULES_API_KEY is invalid or wrong type of key

---

## ROOT CAUSE (Likely)

**Error Message:**
```
API keys are not supported by this API. Expected OAuth2 access token
```

**User's Diagnosis:**
- This error = hitting Vertex AI (aiplatform.googleapis.com)
- Jules API (jules.googleapis.com) accepts API keys
- Our code points to correct endpoint (jules.googleapis.com)
- **Therefore:** JULES_API_KEY secret is probably WRONG TYPE of key

**Most Likely:** 
- JULES_API_KEY is a Gemini API key or Vertex AI key
- Not a Jules API key from Jules Settings
- Hence Jules API rejects it

---

## TEST PROCEDURE (Per User's Guidance)

### Step 1: Create Proper Jules API Key

**Source:** Jules web app Settings → API keys  
**Location:** https://jules.google.com/ → Settings → API keys  
**Action:** Create new API key specifically for Jules

### Step 2: Test with curl (Verify Key Works)

```bash
# Test 1: List sources (verify key)
curl 'https://jules.googleapis.com/v1alpha/sources' \
  -H 'X-Goog-Api-Key: YOUR_JULES_API_KEY'

# Expected: JSON with your GitHub repos as sources/github/...
# If error: Key is invalid
```

### Step 3: Test Session Creation

```bash
# Test 2: Create session (verify AUTO_CREATE_PR)
curl 'https://jules.googleapis.com/v1alpha/sessions' \
  -X POST \
  -H 'Content-Type: application/json' \
  -H 'X-Goog-Api-Key: YOUR_JULES_API_KEY' \
  -d '{
    "prompt": "Add a console.log test statement to README.md",
    "sourceContext": {
      "source": "sources/github/A-iCan/AiCan_2.0",
      "githubRepoContext": { "startingBranch": "main" }
    },
    "automationMode": "AUTO_CREATE_PR",
    "title": "Test Jules API key"
  }'

# Expected: JSON with session ID
# Monitor: https://jules.google.com/ for session activity
```

### Step 4: Update GitHub Secret

```bash
# If curl tests succeed, update secret
gh secret set JULES_API_KEY --body "YOUR_VALID_JULES_API_KEY"

# Verify
gh secret list | grep JULES_API_KEY
```

### Step 5: Re-trigger Workflow

```bash
# Re-run with valid key
gh workflow run experiment_dispatch.yml -f reason="Test with valid Jules API key"

# Monitor
gh run list --workflow experiment_dispatch.yml --limit 1
```

---

## KEEP/INTEGRATE/OMIT (Per User's Official Docs)

### ✅ KEEP (Code is Correct)

**Our JulesClient Implementation:**
- Net New Positive: 0.75 (code quality excellent)
- Endpoint: ✅ CORRECT (jules.googleapis.com)
- Auth Method: ✅ CORRECT (X-Goog-Api-Key)
- AUTO_CREATE_PR: ✅ CORRECT (default parameter)
- Structure: ✅ EXCELLENT

**Verdict:** ✅ **KEEP** (code is fine, key is wrong)

### ⚠️ INTEGRATE (Fix Key)

**JULES_API_KEY Secret:**
- Current: Probably wrong type of key (Gemini/Vertex)
- Required: Jules API key from jules.google.com Settings
- Action: Create proper key, test with curl, update secret
- Effort: 10 minutes
- Net New Positive: 0.80 (high probability of success)

**Verdict:** ✅ **INTEGRATE** (simple fix, high value)

### ❌ OMIT (User's Guidance)

**Vertex AI Confusion:**
- Don't use Vertex AI endpoints
- Don't implement OAuth2 for Jules (not needed)
- Don't assume OAuth2 error = Jules requirement

**Broken Workflow OMIT Decision:**
- Previous: OMIT due to "OAuth2 blocker"
- Now: Code is correct, just need valid key
- **REVERSE OMIT:** Keep workflow, fix key ✅

---

## CORRECTED NET NEW POSITIVE (With Valid Key)

**If Key is Fixed:**

**Benefit:**
- Working AUTO_CREATE_PR: +1.80
- Code already correct: +0.50
- 8 tasks ready: +0.30
**Total:** +2.60

**Cost:**
- Already invested: -0.20
- 10 min to fix key: -0.05
**Total:** -0.25

**Risk:**
- Code verified correct: -0.05
- Official docs confirm method: -0.05
**Total:** -0.10

**Max:** 300/day = 3.00

**Net New Positive = (2.60 - 0.25 - 0.10) / 3.00 = 2.25 / 3.00 = 0.75**

**With Valid Key Net New Positive:** **0.75** (STRONG KEEP)

---

## REVISED RECOMMENDATION

**Previous (Based on OAuth2 Error):**
- Decision: OMIT (-0.15 Net New Positive)
- Reason: "OAuth2 blocker, not worth fixing"

**Current (Based on Official Docs):**
- Decision: ✅ **KEEP AND FIX KEY** (0.75 Net New Positive)
- Reason: Code is correct, just need proper Jules API key
- Effort: 10 minutes (create key, test, update secret)
- Probability of Success: HIGH (official docs confirm method)

---

## ACTION PLAN (User's Guidance + Official Docs)

### Step 1: Create Jules API Key (5 minutes)
1. Visit: https://jules.google.com/
2. Go to: Settings → API keys
3. Create: New API key
4. Copy: Key value

### Step 2: Test Key with curl (2 minutes)
```bash
# Verify key works
curl 'https://jules.googleapis.com/v1alpha/sources' \
  -H 'X-Goog-Api-Key: YOUR_NEW_JULES_KEY'

# Should return your repos
```

### Step 3: Update Secret (1 minute)
```bash
gh secret set JULES_API_KEY --body "YOUR_NEW_JULES_KEY"
```

### Step 4: Re-trigger Workflow (1 minute)
```bash
gh workflow run experiment_dispatch.yml
```

### Step 5: Verify PRs Created (30 minutes)
```bash
gh pr list --label AiDSM
# Expected: ≥1 PR from our workflow
```

**Total Effort:** ~10 minutes  
**Expected Result:** Working AUTO_CREATE_PR system  
**Net New Positive:** 0.75 (KEEP)

---

## HONEST ACCOUNTABILITY

**My Error:**
- Saw "OAuth2 required" error
- Concluded Jules needs OAuth2
- Made OMIT decision (-0.15 Net New Positive)
- Recommended pivot away from Jules

**User's Correction:**
- Provided official Jules API documentation
- Jules uses API keys (not OAuth2)
- OAuth2 error = wrong service (Vertex AI)
- Our code is correct, key is probably wrong

**Result:**
- ✅ User is correct
- ✅ I reverse OMIT decision
- ✅ Code is good, just need valid Jules API key
- ✅ Net New Positive: -0.15 → 0.75 (with valid key)

---

**Status:** ✅ USER GUIDANCE ACCEPTED  
**Decision:** KEEP workflow, fix JULES_API_KEY  
**Effort:** 10 minutes  
**Net New Positive:** 0.75 (KEEP threshold)

**Thank you for the official documentation. My OMIT decision was wrong. Code is correct, key needs fixing.** ✅

