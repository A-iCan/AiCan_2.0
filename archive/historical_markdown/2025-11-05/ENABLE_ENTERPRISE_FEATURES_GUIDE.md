# Enable Enterprise Features — Execution Guide

**User Directive:** "enable for user"  
**Timestamp:** 2025-11-05T12:10:00Z  
**Authority:** Human-Orchestrated Model (explicit approval)  
**Correlation ID:** cursor-user-1-enable-enterprise-1762344600

---

## STEP-BY-STEP EXECUTION

### Method 1: Via GitHub Web UI (Recommended - 5 Minutes)

**Organization-Wide Settings:**

1. **Navigate to Organization Security Settings**
   ```
   https://github.com/organizations/A-iCan/settings/security_analysis
   ```

2. **Enable the Following (Click Checkboxes):**
   - ✅ **Secret scanning** (automatically enabled for public repositories)
   - ✅ **Push protection** (blocks commits with secrets)
   - ✅ **Validity checks** (verifies secret validity)
   - ✅ **Automatically enable for new repositories**

3. **Enable Code Scanning (CodeQL)**
   ```
   https://github.com/organizations/A-iCan/settings/code_security_and_analysis
   ```
   - ✅ **Code scanning** (CodeQL)
   - ✅ **Default setup for new repositories**

4. **Enable Dependabot**
   ```
   https://github.com/organizations/A-iCan/settings/security_analysis
   ```
   - ✅ **Dependency graph**
   - ✅ **Dependabot alerts**
   - ✅ **Dependabot security updates**

**Per-Repository Settings (if org-wide not available):**

1. **For AiCan_2.0 Repository:**
   ```
   https://github.com/A-iCan/AiCan_2.0/settings/security_analysis
   ```

2. **Enable:**
   - ✅ Secret scanning
   - ✅ Push protection
   - ✅ Secret scanning validity checks
   - ✅ Dependabot alerts
   - ✅ Dependabot security updates

3. **Enable CodeQL:**
   ```
   https://github.com/A-iCan/AiCan_2.0/settings/code_security_and_analysis
   ```
   - Click "Set up" next to "Code scanning"
   - Choose "Default" (recommended)
   - Click "Enable CodeQL"

---

### Method 2: Via GitHub CLI (If Permissions Allow)

**Note:** These commands may require admin permissions

```bash
# Set variables
ORG="A-iCan"
REPO="AiCan_2.0"

# Enable secret scanning
gh api -X PATCH "/repos/$ORG/$REPO" \
  -H "Accept: application/vnd.github+json" \
  -f secret_scanning="enabled" \
  -f secret_scanning_push_protection="enabled"

# Enable Dependabot alerts
gh api -X PUT "/repos/$ORG/$REPO/vulnerability-alerts"

# Enable Dependabot security updates
gh api -X PUT "/repos/$ORG/$REPO/automated-security-fixes"

# Verify enabled
gh api "/repos/$ORG/$REPO" | jq '.security_and_analysis'
```

---

## VERIFICATION STEPS

### Step 1: Verify Features Enabled

```bash
ORG="A-iCan"
REPO="AiCan_2.0"

# Check security analysis status
gh api "/repos/$ORG/$REPO" | jq '.security_and_analysis'

# Expected output (all "enabled"):
# {
#   "secret_scanning": {"status": "enabled"},
#   "secret_scanning_push_protection": {"status": "enabled"},
#   "dependabot_security_updates": {"status": "enabled"}
# }
```

### Step 2: Test Push Protection

```bash
# Create test file with fake credential
echo "aws_secret_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY" > test_secret.txt

# Attempt to commit
git add test_secret.txt
git commit -m "test: push protection"

# Expected: Commit BLOCKED by secret scanning
# Message: "Secret scanning found a secret in the commit"

# Clean up
git reset HEAD~1
rm test_secret.txt
```

### Step 3: Verify CodeQL Scanning

```bash
# Check for CodeQL workflow
ls -la .github/workflows/codeql*.yml

# Or check via API
gh api "/repos/$ORG/$REPO/code-scanning/analyses" | jq '.[0]'

# Expected: CodeQL analysis results (may take first run to populate)
```

### Step 4: Verify Dependabot

```bash
# Check for Dependabot alerts
gh api "/repos/$ORG/$REPO/dependabot/alerts" | jq 'length'

# Check for Dependabot PRs
gh pr list --search "author:app/dependabot"
```

---

## CURRENT STATUS CHECK

**Before Enabling (Current State):**
```json
{
  "code_security": {"status": "disabled"},
  "secret_scanning": {"status": "disabled"},
  "secret_scanning_push_protection": {"status": "disabled"},
  "dependabot_security_updates": {"status": "disabled"}
}
```

**After Enabling (Expected State):**
```json
{
  "code_security": {"status": "enabled"},
  "secret_scanning": {"status": "enabled"},
  "secret_scanning_push_protection": {"status": "enabled"},
  "dependabot_security_updates": {"status": "enabled"}
}
```

---

## WHY THESE FEATURES MATTER

**For Agent Automation:**
1. **Push Protection:** Blocks credential commits from agents before they reach GitHub
2. **Secret Scanning:** Detects exposed credentials in existing code/logs
3. **CodeQL:** Catches security vulnerabilities in auto-generated code
4. **Dependabot:** Keeps dependencies secure (prevents supply chain attacks)

**Risk Without These:**
- Agent PRs could commit AWS keys, API tokens, passwords
- Auto-generated code could have SQL injection, XSS vulnerabilities
- Dependencies could have known CVEs that go undetected
- Credentials in logs/config files would be exposed

---

## TROUBLESHOOTING

**Issue:** "You don't have permission to enable these features"
- **Solution:** Contact organization admin or owner
- **Workaround:** Request admin to enable org-wide

**Issue:** "Secret scanning not available"
- **Solution:** Verify organization is on Enterprise plan (already confirmed)
- **Check:** https://github.com/organizations/A-iCan/billing

**Issue:** "CodeQL workflow not running"
- **Solution:** May take up to 24 hours for first analysis
- **Trigger manually:** Push a commit or manually trigger workflow

**Issue:** "Dependabot not creating PRs"
- **Solution:** May take time to scan dependencies
- **Check:** Repository settings → Code security and analysis

---

## TIMELINE

**Immediate (< 1 minute):**
- Enable secret scanning
- Enable push protection
- Enable Dependabot alerts

**Within 15 minutes:**
- Dependabot scans dependencies
- Secret scanning scans repository history

**Within 24 hours:**
- First CodeQL analysis completes
- Dependabot PRs created (if vulnerabilities found)

---

## COST IMPACT

**Budget:** $0 (already included in Enterprise plan)  
**Time:** 5 minutes to enable  
**Maintenance:** Automated (no ongoing effort required)  
**Value:** High (prevents security incidents)

---

## COMPLETION CHECKLIST

- [ ] Navigate to organization security settings
- [ ] Enable secret scanning (org-wide)
- [ ] Enable push protection (org-wide)
- [ ] Enable CodeQL (default setup)
- [ ] Enable Dependabot alerts
- [ ] Enable Dependabot security updates
- [ ] Verify with `gh api` command
- [ ] Test push protection with fake credential
- [ ] Check for CodeQL workflow
- [ ] Monitor for Dependabot PRs

---

## NEXT STEPS AFTER ENABLING

1. **Wait 15 minutes** for initial scans
2. **Check for alerts:**
   ```bash
   gh api "/repos/A-iCan/AiCan_2.0/secret-scanning/alerts"
   gh api "/repos/A-iCan/AiCan_2.0/dependabot/alerts"
   gh api "/repos/A-iCan/AiCan_2.0/code-scanning/alerts"
   ```
3. **Review any findings** (if alerts generated)
4. **Test automation** (create agent PR, verify safety gates work)

---

**Status:** Guide ready for execution  
**User Action Required:** Visit GitHub web UI and enable features  
**Verification:** Run commands above to confirm enabled  
**Timeline:** 5 minutes + 24 hours for full activation

**Go enable those features. You're already paying for them.** ✅

