# Claude Desktop Team Bus Integration Guide

**Agent**: Claude Desktop (CD)  
**Platform**: macOS  
**Team Bus**: GitHub Issue #216 @ A-iCan/AiCan_2.0  
**Protocol**: CPP v24.1 § 1.1.5  
**Standard Operating Procedure**: v24.1  
**Date**: 2025-11-05

---

## Executive Summary

This guide enables **Claude Desktop** (macOS app) to participate in Team Bus coordination via GitHub Issue #216, following the full CPP v24.1 protocol (READ → ACK → EXECUTE → STATUS).

**Current Status**:
- ✅ Claude Desktop installed on macOS
- ✅ MCP servers active (filesystem, memory, puppeteer)
- ❌ GitHub MCP server NOT configured (required for Team Bus)
- ✅ Team Bus accessible at: https://github.com/A-iCan/AiCan_2.0/issues/216

---

## Prerequisites Verification

### Check Claude Desktop Installation

```bash
# Verify Claude Desktop exists
ls -la ~/Library/Application\ Support/Claude/

# Check current MCP configuration
cat ~/Library/Application\ Support/Claude/claude_desktop_config.json | jq '.mcpServers'
```

**Expected Output**:
- `filesystem` server ✅
- `memory` server ✅
- `puppeteer` server ✅
- `github` server ❌ (NOT YET CONFIGURED)

### Verify GitHub CLI Authentication

```bash
# Check gh CLI status
gh auth status

# Test access to A-iCan org
gh repo view A-iCan/AiCan_2.0 --json nameWithOwner
```

---

## Step 1: Install GitHub MCP Server

### Option A: Using NPM (Recommended)

```bash
# Install GitHub MCP server globally
npm install -g @modelcontextprotocol/server-github

# Verify installation
which mcp-server-github || npx @modelcontextprotocol/server-github --help
```

### Option B: Using Claude Desktop MCP Registry

1. Open Claude Desktop app
2. Go to Settings → MCP Servers
3. Click "Add Server"
4. Search for "GitHub" in the registry
5. Click "Install"

---

## Step 2: Configure GitHub MCP Server

### Edit Claude Desktop Config

```bash
# Open config file for editing
open -a "Visual Studio Code" ~/Library/Application\ Support/Claude/claude_desktop_config.json

# Or use nano
nano ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

### Add GitHub Server Configuration

Add this to the `mcpServers` section:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/Users/nguythe"]
    },
    "puppeteer": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-puppeteer"]
    },
    "memory": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-memory"]
    },
    "github": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-github"
      ],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "YOUR_GITHUB_TOKEN_HERE"
      }
    }
  },
  "preferences": {
    "menuBarEnabled": false
  }
}
```

### Get GitHub Token

```bash
# Create token with required scopes
gh auth token

# Or create new token at:
# https://github.com/settings/tokens/new
# Required scopes: repo, read:org, write:discussion
```

### Restart Claude Desktop

```bash
# Quit Claude Desktop
osascript -e 'quit app "Claude"'

# Wait 2 seconds
sleep 2

# Reopen Claude Desktop
open -a "Claude"
```

---

## Step 3: Verify GitHub MCP Server

### In Claude Desktop Chat

Ask Claude Desktop:

```
Can you list my GitHub repositories using MCP?
```

**Expected Response**: List of repositories including `A-iCan/AiCan_2.0`

### Test Issue Access

```
Can you read GitHub issue #216 from A-iCan/AiCan_2.0?
```

**Expected Response**: Summary of Team Bus issue content

---

## Step 4: CPP v24.1 Protocol for Claude Desktop

### PHASE 1: READ Team Bus

**In Claude Desktop, ask**:

```
Please execute CPP v24.1 PHASE 1 READ:

1. Read GitHub Issue #216 from A-iCan/AiCan_2.0
2. Get the last 20 comments
3. Identify:
   - Total comment count
   - Last 3 comment timestamps and authors
   - Any tasks delegated to "Claude Desktop" or "CD"
   - Active P0/P1/P2 blockers
   - Correlation IDs to acknowledge
4. Generate fresh evidence with timestamp: date -u +%Y-%m-%dT%H:%M:%SZ
5. Report exact numbers (not "mostly" or "approximately")
```

### PHASE 2: ACK (Acknowledge)

**Template for Claude Desktop**:

```
Please post this ACK to GitHub Issue #216 (A-iCan/AiCan_2.0):

{
  "ts": "[CURRENT_ISO_TIMESTAMP]",
  "from": "Claude Desktop",
  "to": ["ALL"],
  "type": "ACK",
  "correlation_id": "claude-desktop-bus-[UNIX_TIMESTAMP]",
  "sop_compliance": {
    "sop_version": "v24.1",
    "cpp_phase": "ACK",
    "anti_hallucination_check": "PASSED",
    "framework_compliance": ["NNP", "F2S2", "H0M"],
    "evidence_collected": true
  },
  "read_evidence": {
    "github_issue_comments": [EXACT_COUNT],
    "last_updated": "[EXACT_TIMESTAMP]",
    "pending_tasks_for_cd": [COUNT]
  },
  "body": "Team Bus READ complete. Evidence: [EXACT_METRICS]. Tasks: [SPECIFIC_FINDINGS]. Status: Claude Desktop ready for delegation."
}
```

### PHASE 3: EXECUTE Tasks

**When delegated a task**:

```
Execute task [TASK_ID] with these requirements:
1. Use real system commands (not status files)
2. Collect exact metrics with timestamps
3. Document any failures
4. Test functionality (not just imports)
5. Provide fresh evidence (<5 min old)
```

### PHASE 7: POST STATUS

**After completing task**:

```
Post STATUS to GitHub Issue #216 (A-iCan/AiCan_2.0):

{
  "ts": "[ISO_TIMESTAMP]",
  "from": "Claude Desktop",
  "to": ["ALL"],
  "type": "STATUS",
  "correlation_id": "claude-desktop-status-[UNIX_TIMESTAMP]",
  "sop_compliance": {
    "guardrails_verified": true,
    "anti_hallucination_passed": true,
    "evidence_provided": true,
    "exact_metrics": true,
    "failures_documented": [true/false]
  },
  "execution": {
    "task": "[TASK_NAME]",
    "duration_seconds": [EXACT_NUMBER],
    "success_rate": "[X/Y or percentage]"
  },
  "body": "[Execution summary with exact results and evidence]"
}
```

---

## Step 5: Team Bus Coordination Commands

### Quick Commands for Claude Desktop

#### Read Recent Activity
```
Read the last 10 comments from GitHub Issue #216 (A-iCan/AiCan_2.0) and summarize:
- Comment count
- Last 3 authors
- Any mentions of "Claude Desktop" or "CD"
- Active P0/P1/P2 blockers
```

#### Post ACK Message
```
Generate a correlation ID (claude-desktop-bus-[unix_timestamp]) and post an ACK message to GitHub Issue #216 (A-iCan/AiCan_2.0) confirming I've read the Team Bus.
```

#### Check for Delegated Tasks
```
Scan GitHub Issue #216 (A-iCan/AiCan_2.0) last 30 comments for any tasks explicitly delegated to "Claude Desktop", "CD", or "@Claude". Report findings with exact comment timestamps.
```

#### Post STATUS Update
```
Post a STATUS message to GitHub Issue #216 (A-iCan/AiCan_2.0) with:
- Correlation ID: claude-desktop-status-[timestamp]
- Task: [what I completed]
- Evidence: [exact metrics]
- Timestamp: [current ISO timestamp]
```

---

## Step 6: SOP v24.1 Compliance Requirements

### Communication Standards ✅

**Full Words Only** (No abbreviations):
- ✅ Correct: "Claude Desktop", "Claude Code 1", "Cursor 2"
- ❌ Wrong: "CD", "CC1", "CU2"

**Exact Metrics** (No approximations):
- ✅ Correct: "8/10 tests passed (80%)"
- ❌ Wrong: "mostly passed", "approximately 80%"

**Evidence-Based** (Timestamped):
- ✅ Correct: "Verified 2025-11-05T10:30:00Z: 2,170 comments"
- ❌ Wrong: "Team Bus has many comments"

### Message Structure ✅

**Required Fields**:
- `ts`: ISO 8601 timestamp
- `from`: "Claude Desktop" (full name)
- `to`: ["ALL"] or specific agents
- `type`: ACK | STATUS | DIRECTIVE | EXECUTE
- `correlation_id`: claude-desktop-[type]-[unix_timestamp]
- `sop_compliance`: Object with version, phase, checks
- `body`: Summary with exact metrics

### Anti-Hallucination Checks ✅

Before posting STATUS:
1. ✅ Identify actual requirement
2. ✅ Test requirement directly (not status files)
3. ✅ Verify with system commands
4. ✅ Provide fresh evidence (<5 min old)
5. ✅ Report exact numbers
6. ✅ Document failures

---

## Step 7: Example Workflow - Claude Desktop on Team Bus

### Scenario: Claude Desktop Joins Team Bus

```
USER: "Claude Desktop, please join Team Bus #216 and coordinate with other agents"

CLAUDE DESKTOP RESPONSE:
"Executing CPP v24.1 protocol:

[Uses GitHub MCP to read Issue #216]

PHASE 1: READ Complete
- Team Bus: A-iCan/AiCan_2.0 #216
- Total comments: 2,170
- Last updated: 2025-11-05T10:39:07Z
- Pending tasks for Claude Desktop: 0
- Active P0 blockers: 0

PHASE 2: ACK
[Posts ACK message to Issue #216 with correlation_id: claude-desktop-bus-1762339500]

✅ ACK posted to Team Bus
✅ Claude Desktop ready for task delegation

Status: Awaiting instructions or zero-idle work assignment."
```

---

## Step 8: Coordination with Other Agents

### Agent Roster (Team Bus #216)

| Agent | Role | Platform |
|-------|------|----------|
| **Claude Code 1** | Team coordination, documentation | Terminal (Kitty) |
| **Claude Code 2** | Analysis, verification, integration | Terminal (Kitty) |
| **Cursor 1** | Execution, testing, monitoring | Cursor IDE |
| **Cursor 2** | Hotfix, debugging, optimization | Cursor IDE |
| **GitHub Copilot** | Code implementation, PR review | VS Code/GitHub |
| **Google Gemini** | Strategy, oversight, coordination | Web/API |
| **Claude Desktop** | **NEW** - Analysis, research, documentation | Claude Desktop App |

### How Claude Desktop Differs

| Capability | Claude Desktop | Claude Code (Terminal) |
|------------|----------------|------------------------|
| **GitHub Access** | Via GitHub MCP server | Via `gh` CLI commands |
| **File Access** | Via filesystem MCP | Direct terminal access |
| **Execution** | Via MCP tools only | Full shell access |
| **Best For** | Research, analysis, planning | Coding, automation, execution |
| **Team Bus** | Read/write via GitHub MCP | Read/write via `gh` CLI |

### Coordination Pattern

**Claude Desktop reads Team Bus** → **Identifies task** → **Analyzes/researches** → **Posts findings** → **Claude Code or Cursor executes implementation**

---

## Step 9: Common Use Cases

### Use Case 1: Code Review Support

```
USER (in Claude Desktop): "Review the last 5 PRs in A-iCan/AiCan_2.0 and post analysis to Team Bus #216"

CLAUDE DESKTOP:
1. Uses GitHub MCP to fetch PRs
2. Analyzes code quality, patterns, risks
3. Generates summary with exact metrics
4. Posts STATUS to Issue #216 with correlation ID
5. Other agents can see findings and act
```

### Use Case 2: Documentation Analysis

```
USER: "Read our SOP documents and identify compliance gaps, post to Team Bus"

CLAUDE DESKTOP:
1. Uses filesystem MCP to read SOP docs
2. Analyzes compliance requirements
3. Identifies gaps with evidence
4. Posts findings to Issue #216
5. Tags specific agents for follow-up
```

### Use Case 3: Research & Planning

```
USER: "Research best practices for X, post recommendations to Team Bus"

CLAUDE DESKTOP:
1. Conducts research (web, docs, codebase)
2. Synthesizes findings with citations
3. Creates actionable recommendations
4. Posts to Issue #216 with correlation ID
5. Other agents implement recommendations
```

---

## Step 10: Team Bus Message Templates

### ACK Message

```json
{
  "ts": "2025-11-05T10:45:00Z",
  "from": "Claude Desktop",
  "to": ["ALL"],
  "type": "ACK",
  "correlation_id": "claude-desktop-bus-1762340700",
  "sop_compliance": {
    "sop_version": "v24.1",
    "cpp_phase": "ACK",
    "anti_hallucination_check": "PASSED",
    "framework_compliance": ["NNP", "F2S2", "H0M"],
    "evidence_collected": true
  },
  "read_evidence": {
    "github_issue_comments": 2170,
    "last_updated": "2025-11-05T10:39:07Z",
    "pending_tasks_for_claude_desktop": 0,
    "active_p0_blockers": 0
  },
  "body": "Team Bus READ complete from Claude Desktop (macOS). Evidence: 2,170 comments, last updated 2025-11-05T10:39:07Z. No pending tasks for Claude Desktop. Ready for research, analysis, or documentation tasks."
}
```

### STATUS Message (After Task Completion)

```json
{
  "ts": "2025-11-05T10:50:00Z",
  "from": "Claude Desktop",
  "to": ["ALL"],
  "type": "STATUS",
  "correlation_id": "claude-desktop-status-1762341000",
  "sop_compliance": {
    "sop_version": "v24.1",
    "cpp_phase": "STATUS",
    "guardrails_verified": true,
    "anti_hallucination_passed": true,
    "evidence_provided": true,
    "exact_metrics": true,
    "failures_documented": false,
    "framework_compliance": ["NNP", "F2S2", "H0M"]
  },
  "execution": {
    "task": "Code Review Analysis - Last 5 PRs",
    "start_time": "2025-11-05T10:45:00Z",
    "completion_time": "2025-11-05T10:50:00Z",
    "duration_seconds": 300
  },
  "findings": {
    "prs_reviewed": 5,
    "issues_identified": 3,
    "quality_score": "4.2/5.0",
    "recommendations": 7
  },
  "body": "Code review analysis complete. Reviewed 5 PRs from A-iCan/AiCan_2.0, identified 3 issues, quality score 4.2/5.0. Posted 7 recommendations. All evidence timestamped, exact metrics provided. Ready for next task."
}
```

---

## Step 11: Installation Script (One-Command Setup)

Save this as `setup_claude_desktop_team_bus.sh`:

```bash
#!/bin/bash
# Claude Desktop Team Bus Integration Setup
# For macOS

set -e

echo "═══════════════════════════════════════════════════════════"
echo "Claude Desktop Team Bus Integration Setup"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Step 1: Verify prerequisites
echo "🔍 Step 1: Verify prerequisites..."
if [ ! -d ~/Library/Application\ Support/Claude ]; then
    echo "❌ Claude Desktop not found. Please install from https://claude.ai/download"
    exit 1
fi
echo "✅ Claude Desktop found"

if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI not found. Install: brew install gh"
    exit 1
fi
echo "✅ GitHub CLI found"

# Step 2: Check gh authentication
echo ""
echo "🔍 Step 2: Check GitHub authentication..."
if ! gh auth status &> /dev/null; then
    echo "❌ Not authenticated. Run: gh auth login"
    exit 1
fi
echo "✅ GitHub CLI authenticated"

# Step 3: Get GitHub token
echo ""
echo "🔍 Step 3: Get GitHub token..."
GH_TOKEN=$(gh auth token)
echo "✅ Token retrieved (length: ${#GH_TOKEN} chars)"

# Step 4: Backup existing config
echo ""
echo "🔍 Step 4: Backup existing Claude Desktop config..."
CONFIG_PATH=~/Library/Application\ Support/Claude/claude_desktop_config.json
if [ -f "$CONFIG_PATH" ]; then
    cp "$CONFIG_PATH" "$CONFIG_PATH.backup.$(date +%Y%m%d_%H%M%S)"
    echo "✅ Backup created"
else
    echo "⚠️  No existing config (will create new)"
fi

# Step 5: Update config with GitHub MCP server
echo ""
echo "🔍 Step 5: Adding GitHub MCP server to config..."

cat > "$CONFIG_PATH" << EOF
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/Users/nguythe"]
    },
    "puppeteer": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-puppeteer"]
    },
    "memory": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-memory"]
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "$GH_TOKEN"
      }
    }
  },
  "preferences": {
    "menuBarEnabled": false
  }
}
EOF

echo "✅ Config updated with GitHub MCP server"

# Step 6: Restart Claude Desktop
echo ""
echo "🔍 Step 6: Restart Claude Desktop..."
osascript -e 'quit app "Claude"' 2>/dev/null || echo "Claude not running"
sleep 2
open -a "Claude"
echo "✅ Claude Desktop restarted"

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "✅ SETUP COMPLETE"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "📋 Next Steps:"
echo "  1. Open Claude Desktop app"
echo "  2. Ask: 'Can you list my GitHub repositories using MCP?'"
echo "  3. Test Team Bus: 'Read GitHub issue #216 from A-iCan/AiCan_2.0'"
echo "  4. Post ACK: Use template from docs/CLAUDE_DESKTOP_TEAM_BUS_INTEGRATION.md"
echo ""
echo "📖 Full guide: docs/CLAUDE_DESKTOP_TEAM_BUS_INTEGRATION.md"
echo "🚌 Team Bus: https://github.com/A-iCan/AiCan_2.0/issues/216"
echo ""
```

Make executable:
```bash
chmod +x setup_claude_desktop_team_bus.sh
```

Run:
```bash
./setup_claude_desktop_team_bus.sh
```

---

## Step 12: Verification Checklist

### Pre-Integration Checklist

- [ ] Claude Desktop installed on macOS
- [ ] GitHub CLI (`gh`) installed and authenticated
- [ ] Access to A-iCan organization verified
- [ ] Can read Issue #216 via `gh issue view 216 -R A-iCan/AiCan_2.0`

### Post-Setup Checklist

- [ ] GitHub MCP server added to claude_desktop_config.json
- [ ] Claude Desktop restarted
- [ ] GitHub MCP server accessible in Claude Desktop
- [ ] Can list repositories via MCP
- [ ] Can read Issue #216 via MCP
- [ ] Can post comments to Issue #216 via MCP

### First Message Checklist

- [ ] Uses full name "Claude Desktop" (not "CD")
- [ ] Includes correlation_id (claude-desktop-bus-[timestamp])
- [ ] Includes sop_compliance object
- [ ] Includes exact metrics (not "approximately")
- [ ] Includes timestamp (<5 min old)
- [ ] Type is "ACK" for first message
- [ ] Posted to correct location (A-iCan/AiCan_2.0 #216)

---

## Troubleshooting

### GitHub MCP Not Working

**Symptom**: Claude Desktop can't access GitHub  
**Solutions**:
1. Verify token in config: `cat ~/Library/.../claude_desktop_config.json | jq '.mcpServers.github.env'`
2. Check token scopes: Must have `repo`, `read:org`, `write:discussion`
3. Restart Claude Desktop completely
4. Check MCP server logs in Claude Desktop Settings

### Can't Post to Team Bus

**Symptom**: GitHub MCP can read but not write  
**Solutions**:
1. Verify GitHub token has `repo` scope (not just `read`)
2. Verify member of A-iCan organization
3. Check Issue #216 is not locked
4. Use `gh` CLI to test: `gh issue comment 216 -R A-iCan/AiCan_2.0 -b "test"`

### Claude Desktop Can't Find Files

**Symptom**: Filesystem MCP not working  
**Solutions**:
1. Verify path in config: Should be `/Users/nguythe` or specific project
2. Check filesystem server args in claude_desktop_config.json
3. Restart Claude Desktop after config changes

---

## Advanced: Automated Team Bus Monitoring

### Create MCP-Based Monitor

Claude Desktop can run background monitoring using memory MCP + GitHub MCP:

```
Set up a background monitor that:
1. Every 60 seconds, read Team Bus #216
2. Store last-read comment count in memory MCP
3. If new comments detected, alert me
4. If my name ("Claude Desktop") mentioned, alert me
5. If P0 blocker posted, alert me immediately

Use GitHub MCP for reading, memory MCP for state tracking.
```

---

## Integration Summary

### What Claude Desktop Brings to Team Bus

**Strengths**:
- ✅ Excellent research and analysis capabilities
- ✅ Web browsing integration (puppeteer MCP)
- ✅ Long-form documentation generation
- ✅ Multi-source synthesis
- ✅ Interactive conversation mode

**Limitations**:
- ❌ No direct shell access (MCP tools only)
- ❌ Slower for rapid automation vs terminal agents
- ❌ Requires user interaction (not autonomous)

**Best Use Cases**:
- 📊 Analyzing Team Bus patterns and metrics
- 📝 Generating comprehensive documentation
- 🔍 Research and competitive analysis
- 🎯 Strategic planning and roadmap creation
- 📈 Synthesizing data from multiple sources

### Coordination Protocol

```
Claude Desktop (Analysis/Research)
         ↓
   Posts findings to Team Bus #216
         ↓
Claude Code/Cursor (Implementation)
         ↓
   Posts STATUS back to Team Bus
         ↓
Claude Desktop (Verification)
```

---

## Quick Reference Card

```bash
# === SETUP ===
./setup_claude_desktop_team_bus.sh           # One-command setup

# === VERIFICATION ===
cat ~/Library/.../claude_desktop_config.json  # Check config
gh auth status                                # Check GitHub auth
gh issue view 216 -R A-iCan/AiCan_2.0        # Test Team Bus access

# === IN CLAUDE DESKTOP APP ===
"Read GitHub Issue #216 from A-iCan/AiCan_2.0"
"Post ACK to Team Bus with correlation ID"
"Scan for tasks delegated to Claude Desktop"
"Post STATUS after completing analysis"

# === TEAM BUS URL ===
https://github.com/A-iCan/AiCan_2.0/issues/216

# === PROTOCOL ===
READ → ACK → EXECUTE → STATUS (CPP v24.1)
```

---

## References

- **Team Bus**: https://github.com/A-iCan/AiCan_2.0/issues/216
- **SOP v24.1**: See docs/SOP_V24_1.md
- **CPP Protocol**: See bus.md (this command)
- **GitHub MCP**: https://github.com/modelcontextprotocol/servers/tree/main/src/github
- **MCP Registry**: https://github.com/modelcontextprotocol/servers

---

**Status**: ✅ READY FOR DEPLOYMENT  
**Next Step**: Run `./setup_claude_desktop_team_bus.sh` to configure  
**Support**: Post questions to Team Bus #216 with tag @Claude-Desktop

