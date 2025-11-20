# GitHub Access Troubleshooting Guide

**Created:** 2025-11-18
**Purpose:** Prevent and diagnose GitHub access failures (like the ChatGPT agent incident)

## Table of Contents

1. [Root Cause Analysis](#root-cause-analysis)
2. [Prevention Measures](#prevention-measures)
3. [Diagnostic Tools](#diagnostic-tools)
4. [Common Scenarios](#common-scenarios)
5. [Quick Reference](#quick-reference)

---

## Root Cause Analysis

### Incident Summary (2025-11-18)

A ChatGPT browser agent attempted to complete GitHub operations but failed with:
- 404 errors on repository access
- Unable to enumerate branches
- No API or gh CLI access available

**Root Cause:** Environment mismatch

```
┌─────────────────────────────────────────────────────────────┐
│ ChatGPT Browser Agent (FAILED)                              │
├─────────────────────────────────────────────────────────────┤
│ ❌ Tried: https://github.com/A-iCan/AiCan_2.0              │
│ ❌ Tried: https://api.github.com/repos/A-iCan/AiCan_2.0    │
│ ❌ Result: 404 (private repository, no authentication)      │
│ ❌ No local proxy access                                    │
│ ❌ No gh CLI configured                                     │
│ ❌ No GITHUB_TOKEN available                                │
└─────────────────────────────────────────────────────────────┘

vs

┌─────────────────────────────────────────────────────────────┐
│ Claude Code Agent (SUCCESS)                                 │
├─────────────────────────────────────────────────────────────┤
│ ✅ Uses: http://local_proxy@127.0.0.1:45108/git/...        │
│ ✅ Direct workspace access                                  │
│ ✅ Pre-configured authentication                            │
│ ✅ Full file system access                                  │
└─────────────────────────────────────────────────────────────┘
```

### Key Learnings

1. **External agents cannot access Claude Code's local proxy**
   - Local proxy only accessible from within the workspace
   - External HTTP requests get 404 (repository is private)

2. **Different environments have different capabilities**
   - Claude Code: Full workspace access + local proxy
   - GitHub Actions: GITHUB_TOKEN + gh CLI
   - External agents: Need explicit authentication

3. **Status files lie, system commands don't**
   - Always verify with `git status`, `ps aux`, etc.
   - Never trust JSON status files without system validation

---

## Prevention Measures

### 1. GitHub Access Guard Script

**Location:** `scripts/github_access_guard.py`

**Purpose:** Validate GitHub connectivity before operations

**Usage:**
```bash
# Validate access and print report
python3 scripts/github_access_guard.py --validate

# JSON output for CI/CD
python3 scripts/github_access_guard.py --validate --json

# Test specific operations
python3 scripts/github_access_guard.py --test-operation list-prs

# Attempt auto-fix
python3 scripts/github_access_guard.py --auto-fix
```

**Features:**
- Detects all authentication methods (local proxy, gh CLI, GITHUB_TOKEN, git credential)
- Tests read/write capabilities
- Exponential backoff retry logic (4 attempts, 2s/4s/8s/16s delays)
- Network resilience (retries on timeout, connection errors, 502/503/504)
- Clear recommendations for fixing issues

### 2. Enhanced Scientific Pruner

**Location:** `scripts/scientific_pruner.py`

**Enhancements (2025-11-18):**
- NNP (Net New Positive) scoring with KIO decision framework
- Statistical validation using hypothesis testing
- OpenTelemetry-style correlation IDs for traceability
- Exponential backoff retry logic for network resilience
- Integration with GitHub access guard

**NNP Scoring:**
```
NNP = (Positive Evidence - Negative Evidence) / Total Evidence
Range: -1.0 to +1.0

Decision Framework (KIO):
  NNP ≥ 0.70: KEEP (auto-merge if flag set)
  NNP 0.40-0.69: INTEGRATE (manual review recommended)
  NNP < 0.40: OMIT (auto-close if flag set)
```

**Usage:**
```bash
# List open PRs
python3 scripts/scientific_pruner.py --list-only

# Dry run (no comments/merges/closes)
python3 scripts/scientific_pruner.py --dry-run

# Run with auto-merge (NNP ≥ 0.70)
python3 scripts/scientific_pruner.py --auto-merge

# Run with auto-close (NNP < 0.40)
python3 scripts/scientific_pruner.py --auto-close

# Full automation
python3 scripts/scientific_pruner.py --auto-merge --auto-close --limit 10
```

### 3. CI Workflow Integration

**Location:** `.github/workflows/aican-scientific-gate.yml`

**New Guardrail 0:** GitHub Access Validation
```yaml
- name: 🔐 Guardrail 0 - GitHub Access Validation
  run: |
    python3 scripts/github_access_guard.py --validate --json > access_report.json
    connectivity=$(jq -r '.connectivity' access_report.json)
    if [ "$connectivity" = "full" ] || [ "$connectivity" = "limited" ]; then
      echo "✅ GitHub access validated: $connectivity"
    else
      echo "❌ GitHub access validation failed"
      exit 1
    fi
```

---

## Diagnostic Tools

### 1. Manual Diagnosis

```bash
# Check git remote configuration
git remote -v
# Expected: http://local_proxy@127.0.0.1:45108/git/A-iCan/AiCan_2.0

# Check git authentication
git config --list | grep -E "(user|remote|credential)"

# Test git fetch (with retry)
git fetch origin --dry-run

# Test git ls-remote
git ls-remote --heads origin

# Check for gh CLI
which gh
gh auth status

# Check for GITHUB_TOKEN
echo $GITHUB_TOKEN | cut -c1-10
```

### 2. Automated Diagnosis

```bash
# Run GitHub access guard
python3 scripts/github_access_guard.py --validate

# Example output:
# ================================================================================
# GitHub Access Validation Report
# ================================================================================
# Timestamp:    2025-11-18T08:00:51Z
# Environment:  local
# Connectivity: LIMITED
# Git Remote:   http://local_proxy@127.0.0.1:45108/git/A-iCan/AiCan_2.0
#
# Authentication Methods:
#   ✅ local_proxy (PRIMARY)
#
# Capabilities:
#   ✅ Read operations
#   ❌ Write operations
#   ❌ Create PRs
#   ❌ gh CLI available
#
# Recommendations:
#   💡 Install and authenticate gh CLI for full functionality
#   💡 Running in Claude Code environment - external agents cannot access this proxy
```

---

## Common Scenarios

### Scenario 1: Claude Code Environment (Current)

**Environment:** Claude Code workspace
**Authentication:** Local proxy
**Capabilities:** Git operations (read/write)
**Limitations:** No gh CLI, no PR creation

**Recommendations:**
- Use git commands for all operations
- For PR creation, ask user to run `gh pr create`
- External agents cannot access this environment

**Example commands:**
```bash
# ✅ Works
git fetch origin
git push origin branch-name
git status

# ❌ Doesn't work (gh CLI not authenticated)
gh pr create
gh issue list
```

### Scenario 2: GitHub Actions CI/CD

**Environment:** GitHub Actions runner
**Authentication:** GITHUB_TOKEN (automatic)
**Capabilities:** Full (git + gh CLI + API)
**Limitations:** Runs in isolated container

**Recommendations:**
- Use GitHub Actions for automated operations
- Access via `${{ secrets.GITHUB_TOKEN }}`
- gh CLI pre-authenticated

**Example workflow:**
```yaml
- name: Create PR
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
  run: |
    gh pr create --title "..." --body "..."
```

### Scenario 3: External Agent (ChatGPT, etc.)

**Environment:** External system (browser, API client)
**Authentication:** None by default
**Capabilities:** None without setup
**Limitations:** Cannot access local proxy

**Recommendations:**
- **DO NOT** attempt direct GitHub API access
- **DO NOT** try to access repository via browser
- **DO** delegate to Claude Code agent
- **DO** request user to provide information

**What external agents should do:**
```markdown
I cannot access the GitHub repository directly because:
1. Repository is private
2. No authentication configured
3. Cannot access Claude Code's local proxy

Please provide:
- Branch information
- PR numbers
- Workflow status

Or delegate this task to Claude Code agent which has direct access.
```

### Scenario 4: Local Development (Outside Claude Code)

**Environment:** Developer's machine
**Authentication:** gh CLI or GITHUB_TOKEN
**Capabilities:** Full (with proper setup)
**Limitations:** Requires manual authentication

**Setup:**
```bash
# Option 1: gh CLI
gh auth login
gh auth status

# Option 2: GITHUB_TOKEN
export GITHUB_TOKEN=ghp_...
git config credential.helper 'cache --timeout=3600'

# Verify
python3 scripts/github_access_guard.py --validate
```

---

## Quick Reference

### Retry Logic (Exponential Backoff)

```python
def run_with_retry(cmd: str, operation: str, max_retries: int = 4):
    for attempt in range(max_retries):
        code, out, err = run_cmd(cmd)
        if code == 0:
            return code, out, err

        # Check if retryable
        if is_network_error(err):
            delay = 2.0 * (2 ** attempt)  # 2s, 4s, 8s, 16s
            time.sleep(delay)
            continue

        break
    return code, out, err
```

### Authentication Detection

```python
# Priority order:
1. Local proxy (Claude Code) - highest priority in that environment
2. gh CLI (GitHub CLI authenticated)
3. GITHUB_TOKEN (environment variable)
4. git credential helper (system credential manager)
```

### Network Error Keywords

Retry on errors containing:
- `network`
- `timeout`
- `connection`
- `reset`
- `502`, `503`, `504` (HTTP status codes)

### Exit Codes

```
0 = Full connectivity
1 = Limited connectivity (degraded but functional)
2 = Failed connectivity (no access)
124 = Timeout
```

---

## Architecture Inspiration

This solution incorporates best practices from:

- **AWS Multi-Agent Orchestration** (Strands Agents SDK)
  - Agent capability detection
  - Fallback mechanisms
  - Service discovery patterns

- **Microsoft Agent Framework** (AutoGen + Semantic Kernel)
  - Fail-closed design
  - Comprehensive error handling
  - State management

- **Google A2A Protocol** (Agent-to-Agent)
  - Standardized messaging
  - Correlation IDs (OpenTelemetry-style)
  - Cross-platform communication

- **xAI Grok 4** (Multi-Agent Reasoning)
  - Collaborative validation
  - Consensus-based decisions
  - Reinforcement learning principles

---

## Prevention Checklist

Before ANY GitHub operation:

1. ✅ Run GitHub access guard validation
2. ✅ Verify authentication method detected
3. ✅ Check connectivity status (full/limited/failed)
4. ✅ Use retry logic for all network operations
5. ✅ Test with actual system commands (not status files)
6. ✅ Provide clear error messages with recommendations
7. ✅ Add correlation IDs for traceability

**Golden Rule:**
> "Structure without behavior is worthless. Always test actual functionality with real data."

---

## Emergency Procedures

### If GitHub Access Fails:

1. **Immediate:**
   ```bash
   python3 scripts/github_access_guard.py --validate
   ```

2. **Diagnose:**
   - Check authentication methods
   - Verify network connectivity
   - Review error messages

3. **Fix:**
   ```bash
   # Option 1: Use gh CLI
   gh auth login

   # Option 2: Set GITHUB_TOKEN
   export GITHUB_TOKEN=ghp_...

   # Option 3: Delegate to another agent
   # (e.g., Claude Code if you're external)
   ```

4. **Verify:**
   ```bash
   python3 scripts/github_access_guard.py --test-operation list-prs
   ```

---

## Contact & Support

**Created by:** Claude Code (CC) agent
**Date:** 2025-11-18
**Reference:** GitHub issue about multi-agent coordination
**Related Files:**
- `scripts/github_access_guard.py`
- `scripts/scientific_pruner.py`
- `.github/workflows/aican-scientific-gate.yml`
- `CLAUDE.md` (Section 3: Anti-Hallucination Protocol)

**For issues:**
1. Run GitHub access guard validation
2. Check this troubleshooting guide
3. Review recent commits related to GitHub access
4. Post to team bus (GitHub Issue #216) if coordination needed
