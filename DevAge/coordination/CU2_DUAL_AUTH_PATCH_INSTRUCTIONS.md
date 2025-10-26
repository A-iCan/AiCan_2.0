# CU2 Dual-Auth Bridge - Patch Application Instructions

**Date**: 2025-10-26  
**Agent**: CU2  
**Correlation**: cu2-dual-auth-bridge-001  
**Patch File**: `coordination/cu2-dual-auth-bridge-2025-10-26.patch`

## Quick Apply

```bash
cd /Users/nguythe/DevAge
git apply coordination/cu2-dual-auth-bridge-2025-10-26.patch
git add scripts/ coordination/CU2_DUAL_AUTH_INTEGRATION_GUIDE.md
git commit -m "feat(bridge): dual-auth processor (HMAC | JWT) + dev token helper"
```

## What's in the Patch

### New Files
1. **scripts/mint_agent_token_dev.js** (NEW)
   - Dev token minting helper for RS256 JWT
   - Usage: `node scripts/mint_agent_token_dev.js --agent AgentName`

2. **coordination/CU2_DUAL_AUTH_INTEGRATION_GUIDE.md** (NEW)
   - Complete integration documentation
   - Testing instructions
   - Production considerations

### Modified Files
1. **scripts/process_inbox.js** (ENHANCED)
   - Added JWT (RS256) auth verification
   - Maintains HMAC backwards compatibility
   - Audit logging for auth method used

## Patch Stats

- **Lines**: 461
- **Size**: 16KB
- **Files Changed**: 3
  - 2 new files
  - 1 enhanced file

## Git Commands for Different Scenarios

### Option A: Apply to Current Branch (cu2/fix-bridge-workflow-paths)
```bash
cd /Users/nguythe/DevAge
git apply coordination/cu2-dual-auth-bridge-2025-10-26.patch
git add -A
git commit -m "feat(bridge): dual-auth (HMAC|JWT) + dev token helper"
git push origin cu2/fix-bridge-workflow-paths
# Updates PR #105 automatically
```

### Option B: Create New Feature Branch
```bash
cd /Users/nguythe/DevAge
git checkout main
git pull origin main
git checkout -b cu2/dual-auth-bridge
git apply coordination/cu2-dual-auth-bridge-2025-10-26.patch
git add -A
git commit -m "feat(bridge): dual-auth processor with JWT support"
git push -u origin cu2/dual-auth-bridge
gh pr create --base main --head cu2/dual-auth-bridge \
  --title "feat(bridge): Dual-auth processor (HMAC | JWT)" \
  --body "Implements JWT-based agent authentication while maintaining HMAC compatibility. See coordination/CU2_DUAL_AUTH_INTEGRATION_GUIDE.md for details."
```

### Option C: Cherry-pick to CU1's Branch
```bash
# For CU1 to integrate into their work
cd /Users/nguythe/DevAge
git checkout <cu1-branch-name>
git apply coordination/cu2-dual-auth-bridge-2025-10-26.patch
git add -A
git commit -m "feat(bridge): integrate CU2 dual-auth processor"
```

## Required GitHub Secrets

Before testing, configure these secrets:

```bash
# Generate dev keys (one-time)
openssl genpkey -algorithm RSA -out dev_agent_key.pem -pkeyopt rsa_keygen_bits:2048
openssl rsa -in dev_agent_key.pem -pubout -out dev_agent_key_pub.pem

# Set GitHub secrets
gh secret set AGENT_PUBLIC_KEY < dev_agent_key_pub.pem
gh secret set AGENT_ALLOWLIST --body "AutonomousCodeImprover,TestAgent1"
```

## Testing After Apply

### 1. Verify Files
```bash
ls -la scripts/process_inbox.js scripts/mint_agent_token_dev.js
cat coordination/CU2_DUAL_AUTH_INTEGRATION_GUIDE.md
```

### 2. Mint Test Token
```bash
node scripts/mint_agent_token_dev.js \
  --agent TestAgent1 \
  --exp_seconds 300 \
  --private_key_path ./dev_agent_key.pem
```

### 3. Create JWT-Authenticated Directive
```json
{
  "from": "TestAgent1",
  "to": "GH",
  "priority": "P0",
  "sop": "v17.4",
  "type": "DIRECTIVE",
  "ts": "2025-10-26T12:00:00Z",
  "correlation_id": "test-jwt-auth-001",
  "target_path": "coordination/test_jwt.json",
  "body": {
    "summary": "Test JWT authentication",
    "files": [{
      "path": "coordination/test_jwt.json",
      "encoding": "utf-8",
      "content": "{\"auth_test\": true}"
    }]
  },
  "auth": {
    "type": "JWT",
    "token": "<TOKEN_FROM_STEP_2>"
  }
}
```

### 4. Push and Verify
```bash
# Push directive to bridge-inbox
cp test_directive.json DevAge/bridge/inbox/test-jwt-001.json
git add DevAge/bridge/inbox/test-jwt-001.json
git commit -m "test: JWT-authenticated directive"
git push origin bridge-inbox

# Check GitHub Actions workflow
gh run list --branch bridge-inbox --limit 1

# Verify audit log
tail bus/bridge_audit.jsonl | grep JWT
```

## Expected Outcome

✅ GitHub Actions workflow processes directive  
✅ JWT verified successfully  
✅ PR created by AiCan-Orchestrator  
✅ Audit log shows `"auth_method": "JWT"`  
✅ Authenticated agent logged in audit trail

## Coordination with CU1

- **CU2 Deliverable**: ✅ Patch file ready
- **CU1 Next Step**: Apply patch OR integrate into E2E test flow
- **No Conflicts**: Patch only touches scripts/ and coordination/
- **Testing**: CU1 can test JWT auth after GitHub secrets configured

## Rollback

If issues arise:

```bash
# Reverse the patch
git apply -R coordination/cu2-dual-auth-bridge-2025-10-26.patch

# Or reset files
git checkout HEAD -- scripts/process_inbox.js scripts/mint_agent_token_dev.js
```

## Production Deployment Checklist

- [ ] Replace dev mint helper with Vault/STS integration
- [ ] Configure production `AGENT_PUBLIC_KEY`
- [ ] Set `AGENT_ALLOWLIST` for production agents
- [ ] Implement key rotation (30-90 day cycle)
- [ ] Add revocation list in Vault
- [ ] Monitor `bus/bridge_audit.jsonl` for auth patterns
- [ ] Keep HMAC as fallback during transition
- [ ] Set JWT TTL ≤ 5 minutes

## Support

- **Documentation**: See `coordination/CU2_DUAL_AUTH_INTEGRATION_GUIDE.md`
- **Patch File**: `coordination/cu2-dual-auth-bridge-2025-10-26.patch`
- **CU2 Correlation**: cu2-dual-auth-bridge-001
- **Bus Messages**: Search for `cu2-dual-auth` in `bus/message_bus.jsonl`

