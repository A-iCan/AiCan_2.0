# P0 CI/CD Pipeline Fix Documentation

## Issue Summary

The `main` branch CI/CD pipeline was failing due to two blockers:
1. **AiDSM Org Policy Workflow**: Required workflow not running/satisfied
2. **Vercel Permissions**: GitHub Actions bot lacks deployment permissions

## Fixes Applied

### 1. AiDSM Workflow Permissions (Automated Fix)

**File**: `.github/workflows/aidsm_enforcement.yml`

**Change**: Added explicit `permissions` block with required scopes:
- `contents: read` - Read repository contents
- `pull-requests: read` - Read PR information
- `checks: write` - Create check runs
- `id-token: write` - OIDC authentication (if needed)

**Status**: ✅ Fixed in `hotfix/P0-CI-pipeline-fix` branch

### 2. Vercel Permissions (Manual Fix Required)

**Action Required**: Manual configuration in Vercel dashboard

**Steps**:
1. Navigate to Vercel Dashboard → Team Settings → "AiCan" team
2. Go to "Members" or "Integrations" section
3. Add GitHub user `@actions` (or GitHub Actions bot) to the team
4. Grant deployment permissions (at minimum: "Deploy" permission)
5. Verify the integration is active

**Status**: ⏳ **MANUAL ACTION REQUIRED**

**Impact**: Once fixed, all Vercel deployment checks will pass for GitHub Actions

## Verification

After merging this hotfix:
1. Create a test PR to verify AiDSM workflow runs successfully
2. Verify Vercel check passes (after manual Vercel fix)
3. Confirm `main` branch shows green status

## Related PRs

- PR #1011: V5.2 Swarm-Fixed (code fixes)
- This hotfix: CI/CD pipeline fixes

## Notes

- The AiDSM workflow file already had permissions, but adding `id-token: write` ensures OIDC compatibility
- Vercel fix must be done manually as it requires dashboard access
- Once both fixes are applied, the factory pipeline will be unblocked

