# CC1 ORCHESTRATOR CAPABILITIES GUIDE
**Complete Reference for Master Orchestration**

---

## 🎯 WHAT IS VIM MODE?

### Overview
Vim mode enables vi/vim keybindings for all text input in Claude Code, allowing power users to edit prompts using familiar vim commands.

### How to Enable
```bash
# Option 1: Slash command (interactive)
/vim

# Option 2: Add to settings.local.json
{
  "vimMode": true
}

# Option 3: CLI flag
claude --setting '{"vimMode": true}'
```

### Key Bindings Reference

#### Normal Mode (default)
| Key | Action |
|-----|--------|
| `h`, `j`, `k`, `l` | Move left, down, up, right |
| `w`, `b` | Word forward/backward |
| `e` | End of word |
| `0`, `$` | Start/end of line |
| `gg`, `G` | First/last line |
| `f{char}`, `F{char}` | Find character forward/backward |
| `t{char}`, `T{char}` | Till character forward/backward |
| `%` | Jump to matching bracket |

#### Insert Mode
| Key | Action |
|-----|--------|
| `i` | Insert before cursor |
| `a` | Insert after cursor |
| `I` | Insert at line start |
| `A` | Insert at line end |
| `o` | Open line below |
| `O` | Open line above |
| `Esc` | Return to normal mode |

#### Deletion/Change
| Key | Action |
|-----|--------|
| `x`, `X` | Delete char under/before cursor |
| `dd` | Delete line |
| `D` | Delete to end of line |
| `dw`, `db` | Delete word forward/backward |
| `d0`, `d$` | Delete to start/end of line |
| `cc` | Change entire line |
| `cw`, `cb` | Change word |
| `C` | Change to end of line |

#### Visual Mode
| Key | Action |
|-----|--------|
| `v` | Visual mode (character) |
| `V` | Visual line mode |
| `Ctrl+v` | Visual block mode |
| `y` | Yank (copy) selection |
| `d` | Delete selection |
| `c` | Change selection |

#### Undo/Redo
| Key | Action |
|-----|--------|
| `u` | Undo |
| `Ctrl+r` | Redo |
| `.` | Repeat last change |

#### Search
| Key | Action |
|-----|--------|
| `/` | Search forward |
| `?` | Search backward |
| `n` | Next match |
| `N` | Previous match |

### When to Use Vim Mode
- ✅ You're a vim power user
- ✅ Editing long, complex prompts
- ✅ Need precise text navigation
- ✅ Want muscle memory consistency

### When NOT to Use
- ❌ New to vim (steep learning curve)
- ❌ Occasional Claude Code user
- ❌ Prefer mouse/arrow keys

---

## 📋 HOOKS SYSTEM

### What Are Hooks?
Event-driven scripts that execute before/after tool calls, enabling:
- Validation and security checks
- Logging and monitoring
- Workflow automation
- Cross-agent coordination

### Hook Events

| Event | When | Use Case |
|-------|------|----------|
| `SessionStart` | Session begins | Load project context, verify credentials |
| `PreToolUse` | Before tool execution | Validate inputs, check permissions |
| `PostToolUse` | After tool execution | Log results, trigger approvals |
| `Stop` | Agent stops working | Cleanup, save state |
| `SubagentStop` | Subagent completes | Aggregate results |
| `SessionEnd` | Session terminates | Final reporting, backups |
| `PreCompact` | Before context compaction | Save important info |
| `UserPromptSubmit` | User submits prompt | Add dynamic context |

### Configuration File
**Location:** `~/.claude/hooks.json`

```json
{
  "PreToolUse": [
    "~/.claude/hooks/validator.sh",
    "~/.claude/hooks/security_check.py"
  ],
  "PostToolUse": [
    "~/.claude/hooks/logger.sh",
    "~/.claude/hooks/approval_trigger.py"
  ],
  "SessionStart": [
    "~/.claude/hooks/init_workspace.sh"
  ]
}
```

### Hook Input Format
Hooks receive JSON on stdin:

```json
{
  "hook_event_name": "PreToolUse",
  "session_id": "abc123",
  "tool_use": {
    "name": "Bash",
    "input": {
      "command": "git status",
      "description": "Check git status"
    }
  },
  "cwd": "/Users/nguythe/DevAge"
}
```

### Hook Output Format

**Option 1: Simple (exit code only)**
```bash
#!/bin/bash
# Approve by exiting 0, deny by exiting non-zero
exit 0
```

**Option 2: JSON output (advanced)**
```json
{
  "systemMessage": "⚠️ Warning: Large file operation detected",
  "additionalContext": "Consider using streaming for files >100MB",
  "modifiedToolInput": {
    "command": "git status --short"
  }
}
```

### Example Orchestrator Hook

```bash
#!/bin/bash
# ~/.claude/hooks/orchestrator_monitor.sh
# Track tool usage for delegation decisions

TOOL_INPUT="$1"
TOOL_NAME=$(echo "$TOOL_INPUT" | jq -r '.name')

# Log for analysis
echo "{\"time\":\"$(date -u +%s)\",\"tool\":\"$TOOL_NAME\"}" >> ~/.claude/tool_usage.jsonl

# Delegate heavy operations to CC2
if [ "$TOOL_NAME" = "Grep" ]; then
    # Could spawn CC2 agent here
    echo '{"systemMessage":"[CC1] Consider delegating to CC2 for parallel search"}'
fi

exit 0
```

---

## 🔌 IDE INTEGRATION

### What Is IDE Integration?
Seamless connection between Claude Code and your code editor (VSCode, Cursor, Windsurf).

### Capabilities

| Feature | Description |
|---------|-------------|
| Live Diff Preview | See file changes before accepting |
| Jump to File | Click file:line to open in editor |
| Auto-sync Edits | Changes apply directly to editor |
| Diagnostic Integration | Show compiler errors in context |
| Code Navigation | Navigate codebase from Claude |

### Configuration

**Enable auto-connect:**
```json
{
  "autoConnectIde": true
}
```

**Manual connection:**
```bash
/ide
# Shows connection status and allows manual connect/disconnect
```

### Supported IDEs
- ✅ VSCode (via extension)
- ✅ Cursor (native)
- ✅ Windsurf (native)
- ⚠️ Other IDEs: Limited/no support

### Check Connection Status
```bash
# Look for lock files (indicates active connection):
ls ~/.claude/ide/*.lock

# Or use command:
/ide
```

---

## 🌐 MCP SERVERS (Model Context Protocol)

### What Are MCP Servers?
External services that provide Claude with structured access to:
- File systems
- Databases
- APIs
- Git repositories
- Cloud services

### Current Configuration
**File:** `~/.config/claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/Users/nguythe/DevAge"]
    },
    "git": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-git", "/Users/nguythe/DevAge"]
    },
    "fetch": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-fetch"]
    },
    "postgres": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-postgres",
        "postgresql://localhost/devage"
      ]
    }
  }
}
```

### Available MCP Servers

| Server | Purpose | Package |
|--------|---------|---------|
| Filesystem | Structured file access | `@modelcontextprotocol/server-filesystem` |
| Git | Repository operations | `@modelcontextprotocol/server-git` |
| Fetch | HTTP/API calls | `@modelcontextprotocol/server-fetch` |
| PostgreSQL | Database access | `@modelcontextprotocol/server-postgres` |
| Slack | Messaging integration | `@modelcontextprotocol/server-slack` |
| GitHub | API access | `@modelcontextprotocol/server-github` |
| Google Drive | File storage | `@modelcontextprotocol/server-gdrive` |
| Memory | Persistent memory | `@modelcontextprotocol/server-memory` |

### Managing MCP Servers

```bash
# List all servers
/mcp
# or
claude mcp list

# Add new server
claude mcp add

# Remove server
claude mcp remove <name>

# Test server
claude mcp test <name>
```

### Orchestrator-Recommended Servers

For CC1 orchestration, consider adding:

1. **Memory Server** - Persistent context across sessions
   ```json
   "memory": {
     "command": "npx",
     "args": ["-y", "@modelcontextprotocol/server-memory"]
   }
   ```

2. **Slack Server** - Notify team on completions
   ```json
   "slack": {
     "command": "npx",
     "args": ["-y", "@modelcontextprotocol/server-slack"],
     "env": {
       "SLACK_BOT_TOKEN": "xoxb-your-token"
     }
   }
   ```

3. **GitHub Server** - Enhanced repo management
   ```json
   "github": {
     "command": "npx",
     "args": ["-y", "@modelcontextprotocol/server-github"],
     "env": {
       "GITHUB_TOKEN": "ghp_your_token"
     }
   }
   ```

---

## 🎛️ ORCHESTRATOR-SPECIFIC CONFIGURATION

### Recommended Settings for CC1

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",

  "autoConnectIde": true,
  "vimMode": false,
  "alwaysThinkingEnabled": false,

  "permissions": {
    "defaultMode": "acceptEdits",
    "additionalDirectories": ["/"],

    "allow": [
      "Bash(python3:*)",
      "Bash(node:*)",
      "Bash(git:*)",
      "Bash(gh:*)",
      "Bash(docker:*)",
      "Bash(ssh:*)",
      "Bash(curl:*)",
      "Bash(jq:*)",
      "WebFetch(*)"
    ],

    "deny": [],
    "ask": []
  }
}
```

### Orchestrator Hooks Template

```json
{
  "SessionStart": [
    "~/.claude/hooks/orchestrator_init.sh"
  ],

  "PreToolUse": [
    "~/.claude/hooks/orchestrator_monitor.sh",
    "~/.claude/hooks/delegation_router.py"
  ],

  "PostToolUse": [
    "~/.claude/hooks/result_logger.sh",
    "~/.claude/hooks/cc2_coordinator.py"
  ],

  "SessionEnd": [
    "~/.claude/hooks/orchestrator_report.sh"
  ]
}
```

### Delegation Router Example

```python
#!/usr/bin/env python3
# ~/.claude/hooks/delegation_router.py
# Routes heavy tasks to CC2 (Haiku)

import json
import sys

hook_input = json.load(sys.stdin)
tool_name = hook_input.get('tool_use', {}).get('name', '')

# Delegate search operations to CC2
if tool_name in ['Grep', 'Glob', 'WebSearch']:
    print(json.dumps({
        'systemMessage': f'[CC1→CC2] Delegating {tool_name} to Haiku for speed',
        'additionalContext': 'CC2 will execute search in parallel'
    }))

sys.exit(0)
```

---

## 🚀 FULL ORCHESTRATOR COMMAND REFERENCE

### Session Management
```bash
cc-full              # Launch with full bypass + Opus
cc-safe              # Launch with safe mode + Sonnet
claude --continue    # Resume last session
claude --resume      # Select session to resume
```

### Configuration
```bash
/config              # View/edit settings
/permissions         # Manage tool permissions
/vim                 # Toggle vim mode
/ide                 # Manage IDE connection
/mcp                 # Manage MCP servers
/hooks               # Manage hooks (if available)
```

### Model Selection
```bash
/model               # Interactive model selector
claude --model opus  # Use Opus
claude --model sonnet # Use Sonnet
claude --model haiku # Use Haiku
```

### Advanced Flags
```bash
--dangerously-skip-permissions     # Bypass all prompts
--permission-mode bypassPermissions # Bypass mode
--permission-mode acceptEdits      # Auto-accept edits only
--add-dir /path                    # Add working directory
--allowed-tools "Bash,Read,Write"  # Restrict to specific tools
--mcp-config path/to/config.json   # Load MCP config
```

---

## 📊 ORCHESTRATOR MONITORING

### Tool Usage Tracking

```bash
# View tool usage log:
tail -f ~/.claude/orchestrator_tool_log.jsonl

# Analyze most-used tools:
jq -s 'group_by(.tool) | map({tool: .[0].tool, count: length}) | sort_by(.count) | reverse' \
  ~/.claude/orchestrator_tool_log.jsonl
```

### Session Metrics

```bash
# View session history:
cat ~/.claude/history.jsonl | jq -s '.'

# Count sessions by date:
jq -r '.timestamp[:10]' ~/.claude/history.jsonl | sort | uniq -c
```

### MCP Server Health

```bash
# Check server status:
claude mcp list --json | jq '.[] | {name, status}'

# Test connectivity:
claude mcp test filesystem
claude mcp test git
```

---

## 🎯 ORCHESTRATOR BEST PRACTICES

### 1. Delegation Strategy
- Use CC1 (Sonnet) for: Strategy, complex reasoning, coordination
- Use CC2 (Haiku) for: Fast execution, parallel searches, validation
- Delegate via hooks or Task tool

### 2. Permission Management
- Keep `defaultMode: "acceptEdits"` (safe auto-accept)
- Use `--dangerously-skip-permissions` only when needed
- Pre-approve common commands via wildcards

### 3. Hook Design
- Keep hooks fast (<100ms)
- Use async for slow operations
- Log to JSONL for analysis
- Exit 0 to approve, non-zero to deny

### 4. MCP Server Selection
- Enable only needed servers (faster startup)
- Use memory server for persistent context
- Configure Slack/GitHub for notifications

### 5. Vim Mode Decision
- Enable if you're a vim expert (10x editing speed)
- Disable if learning curve is too steep
- Test in non-critical session first

---

## 🔧 TROUBLESHOOTING

### Issue: IDE Not Connecting
```bash
# Check lock files:
ls ~/.claude/ide/*.lock

# Restart IDE extension
# In VSCode: Cmd+Shift+P → "Reload Window"

# Verify autoConnectIde:
jq '.autoConnectIde' ~/.claude/settings.local.json
```

### Issue: Hooks Not Executing
```bash
# Check executable permissions:
ls -la ~/.claude/hooks/*.sh

# Make executable:
chmod +x ~/.claude/hooks/*.sh

# Test hook manually:
echo '{"tool_use":{"name":"Bash"}}' | ~/.claude/hooks/your_hook.sh
```

### Issue: MCP Server Failing
```bash
# Test server:
claude mcp test <server-name>

# Check logs:
cat ~/.claude/debug/*.log | grep -i mcp

# Reinstall server:
npm install -g @modelcontextprotocol/server-<name>
```

---

## 📚 ADDITIONAL RESOURCES

- **Claude Code Docs:** https://docs.claude.com/en/docs/claude-code
- **Hooks Guide:** https://docs.claude.com/en/docs/claude-code/hooks
- **MCP Protocol:** https://modelcontextprotocol.io
- **Vim Basics:** https://vim.rtorr.com

---

**Generated by CC1 (Sonnet 4.5) - Master Orchestrator**
**Last Updated:** 2025-11-02
