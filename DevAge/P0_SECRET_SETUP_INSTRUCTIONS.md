# P0 Execution: Secret Configuration Instructions

**Status:** MANUAL ACTION REQUIRED  
**Time Estimate:** 5 minutes  
**Agent:** CU3 cannot add secrets (requires GitHub admin)

---

## Step 1: Add RELAY_HMAC_SECRET

### Generated Value (copy from terminal output above)
```
[VALUE SHOWN IN TERMINAL]
```

### Instructions:
1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions
2. Click "New repository secret"
3. Name: `RELAY_HMAC_SECRET`
4. Value: [Paste the value from terminal]
5. Click "Add secret"

### Verification:
After adding, the HMAC verification workflow will stop bypassing and start verifying signatures.

---

## Step 2: Add VERCEL_TOKEN

### Obtain Token:
1. Go to: https://vercel.com/account/tokens
2. Click "Create Token"
3. Name: `DevAge GitHub Actions`
4. Scope: Select your team/account
5. Expiration: No expiration (or 1 year)
6. Click "Create"
7. **COPY THE TOKEN IMMEDIATELY** (shown only once)

### Add to Repository:
1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions
2. Click "New repository secret"
3. Name: `VERCEL_TOKEN`
4. Value: [Paste the token from Vercel]
5. Click "Add secret"

### Verification:
After adding, the Vercel deployment workflows will be able to deploy previews.

---

## Step 3: Verify Secrets Configured

Run this command to verify (will fail if secrets not accessible):

```bash
gh api repos/teano-uTTu-9788/AiCan_2.0/actions/secrets | jq '.secrets[] | select(.name == "RELAY_HMAC_SECRET" or .name == "VERCEL_TOKEN") | .name'
```

Expected output:
```
RELAY_HMAC_SECRET
VERCEL_TOKEN
```

---

## Step 4: Execute End-to-End Test

**After confirming secrets are added**, run:

```bash
cd /Users/nguythe/DevAge
./scripts/p0_end_to_end_test.sh
```

This will:
1. Generate a signed HMAC payload
2. Dispatch to coordination-loop
3. Verify workflow receives and validates
4. Report success/failure

---

## Confirmation Message

Once secrets are added, reply with:
```
Secrets configured - proceed with E2E test
```

CU3 will then execute the end-to-end test and report results.

---

**Security Note:** Secrets are shown ONLY during generation. Store securely if needed for recovery.

