# Architecting the Director's Toolkit: Claude Code Orchestration Blueprint

**Version:** 1.0  
**Date:** 2025-11-02  
**Owner:** AiCan DSM Development Team  
**Status:** ACTIVE  
**Integration:** SOP v22.2 Development Tooling & SOP v23 Roadmap

---

## Executive Summary

This document provides an expert-level blueprint for achieving "max capability" as a "director" of the Claude agentic framework through strategic orchestration of the Claude Code agent, claude CLI, and terminal environment (Kitty). This is the definitive configuration guide for building a powerful, automated development system.

**Key Distinction:** This is NOT about the Claude Desktop app or the Agent SDK. This is about mastering the `claude` CLI tool for terminal-based agentic development.

---

## 1. Terminology: Understanding the Ecosystem

### 1.1 Core Components

| Component | Description | Role |
|-----------|-------------|------|
| **Claude Code** | The agentic coding tool in the terminal | The "brain" - understands codebases, edits files, runs commands |
| **claude CLI** | Terminal command (`claude`) and REPL | The "control panel" - how you interact with the agent |
| **Claude Agent SDK** | Python/TypeScript libraries | For building custom agents from scratch (separate from this guide) |
| **MCP (Model Context Protocol)** | Open standard for agent integrations | The "universal translator" - connects agent to external tools/data |

### 1.2 Recent Critical Updates

**Claude Code v2.0.30+ Features:**
- Enterprise-grade policy controls (`allowUnsandboxedCommands`, `disallowedTools`)
- Checkpoints for safe autonomous operation with instant rollback
- Enhanced security and governance

**Claude Sonnet 4.5 (Default Model):**
- Significantly improved reasoning and agentic capabilities
- "Best at using computers" designation
- Enhanced coding task performance

---

## 2. Foundational Configuration: Building the Control Room

### 2.1 Configuration Hierarchy

Claude Code uses a three-tier settings.json system:

```
User (Global):     ~/.claude/settings.json
                   ↓ (overrides)
Project (Shared):  .claude/settings.json (committed to Git)
                   ↓ (overrides)
Project (Local):   .claude/settings.local.json (gitignored)
```

**Director's Strategy:**
- **Global:** Personal defaults, security baseline
- **Project (Shared):** Team standards, required integrations
- **Project (Local):** Personal overrides, experimental features

### 2.2 Blueprint: Director's Global Configuration

**File:** `~/.claude/settings.json`

```json
{
  "model": "claude-sonnet-4-5-20250929",
  
  "permissions": {
    "deny": [
      "Bash(rm -rf *)",
      "Bash(rm -rf /)",
      "Bash(sudo rm *)",
      "Bash(dd if=*)"
    ],
    "ask": [
      "Bash(git push *)",
      "Bash(npm publish *)",
      "Bash(docker *)",
      "Write(**/package.json)",
      "Write(**/.env)"
    ],
    "allow": [
      "Read(**/*)",
      "Bash(git status)",
      "Bash(git diff)",
      "Bash(npm test)",
      "Bash(npm run *)"
    ]
  },
  
  "defaultCheckpoint": true,
  "autoSave": true,
  
  "budget": {
    "daily_tokens": 1000000,
    "model_allocation": {
      "haiku": 0.70,
      "sonnet": 0.25,
      "opus": 0.05
    }
  }
}
```

### 2.3 The Agent's Bible: Hierarchical CLAUDE.md

CLAUDE.md files provide persistent, static context - the "Director's Notes."

**Hierarchy:**
```
~/.claude/CLAUDE.md          # Personal global style guide
./CLAUDE.md                  # Project-specific architecture
./component/CLAUDE.md        # Sub-module guidelines
```

**Example Project CLAUDE.md:**

```markdown
# Project: AiCan 2.0 Development Guidelines

## Architecture Overview
This is a multi-agent orchestration system with:
- Tier 1: Core Agents (CU, CC, GH, CG, GG)
- Tier 2: Subagents (Tu, PCA, Cs)
- Communication: JSONL bus protocol

## Critical Rules
1. ALL bus messages MUST include `correlation_id`
2. Use SOP v22 quality gates (P0/P1/P2)
3. Zero regression tolerance - always run tests
4. Follow F²S² principles (Fast, Safe, Simple, Scalable)

## Development Commands
- Start: `npm run dev`
- Test: `npm test`
- Lint: `npm run lint`
- Build: `npm run build`

## Code Style
- Use async/await for asynchronous operations
- Prefer const over let
- Document all exported functions with JSDoc
- Test coverage must be ≥80%

## API Guidelines
- Never expose secrets in code
- Always validate user input
- Use proper error handling with try/catch
- Log all errors to monitoring system
```

### 2.4 Portability: Dotfiles Management

**Strategy:** Store canonical config in dotfiles repo, symlink to expected location.

```bash
# Setup dotfiles
cd ~/.dotfiles
mkdir -p claude

# Move configs to dotfiles
mv ~/.claude/settings.json ~/.dotfiles/claude/settings.json
mv ~/.claude/CLAUDE.md ~/.dotfiles/claude/CLAUDE.md

# Create symlinks
ln -s ~/.dotfiles/claude/settings.json ~/.claude/settings.json
ln -s ~/.dotfiles/claude/CLAUDE.md ~/.claude/CLAUDE.md

# Initialize Git
git init
git add claude/
git commit -m "feat: Add Claude Code director configuration"
```

**CRITICAL SECURITY:**
```bash
# Add to .gitignore
echo "~/.claude.json" >> .gitignore  # Contains MCP secrets!
```

### 2.5 Configuration File Reference

| File Path | Scope | Purpose | Safe to Commit? |
|-----------|-------|---------|-----------------|
| `~/.claude/settings.json` | User (Global) | Agent settings, permissions, default model | ✅ Yes |
| `.claude/settings.json` | Project (Shared) | Team-wide settings | ✅ Yes |
| `.claude/settings.local.json` | Project (Local) | Personal overrides (auto-gitignored) | ❌ No |
| `~/.claude/CLAUDE.md` | User (Global) | Personal style guide | ✅ Yes |
| `./CLAUDE.md` | Project (Shared) | Project architecture | ✅ Yes |
| `~/.claude.json` | User (Global) | **MCP server configs with secrets!** | ❌ NO! |
| `.mcp.json` | Project (Shared) | Project MCP servers | ❌ NO! |

---

## 3. Mastering the claude CLI

### 3.1 Interactive Mode (REPL)

```bash
# Start new session
claude

# Start with initial prompt
claude "Explain this codebase"

# Resume most recent session
claude -c
# or
claude --continue

# Resume specific session
claude -r <session-id>
# or
claude --resume <session-id>
```

### 3.2 Headless Mode: Automation Interface

**Key Flag:** `-p` or `--print` (headless/non-interactive mode)

```bash
# Single query, print response, exit
claude -p "Analyze this codebase for security issues"

# Pipe data in
cat app.log | claude -p "Find any anomalies in this log"

# JSON output for machine processing
cat package.json | claude -p "List all outdated dependencies" --output-format json
```

### 3.3 Unix Philosophy: Pipes and Composition

**The Director's Automation Loop:**

```bash
# Process data through claude and pipe to other tools
cat data.in | claude -p "process this" --output-format json | jq '.' > data.out

# Chain with other Unix tools
grep ERROR app.log | claude -p "Categorize these errors" | sort | uniq -c

# Complex workflow
find . -name "*.js" | \
  xargs cat | \
  claude -p "Find all TODO comments and prioritize them" \
  --output-format json | \
  jq '.priorities[] | select(.level == "high")'
```

### 3.4 System Prompt Engineering

**Three precision control flags:**

```bash
# RECOMMENDED: Append to default prompt
claude -p "review code" --append-system-prompt "You are a linter. Only output typos."

# TOTAL CONTROL: Replace entire system prompt (removes default instructions!)
claude --system-prompt "You are a JSON formatter. Output only valid JSON."

# Load prompt from file
claude --system-prompt-file custom-personality.txt
```

### 3.5 Security & Permission Overrides

```bash
# DANGEROUS: Skip all permission prompts (for CI/CD only!)
claude -p "fix lint errors" --dangerously-skip-permissions

# Add runtime restrictions
claude --disallowedTools "Bash(rm *)"

# Override model for this session
claude --model claude-opus-4
```

### 3.6 Complete CLI Reference

| Command / Flag | Mode | Description | Example |
|----------------|------|-------------|---------|
| `claude` | Interactive | Start new REPL session | `claude` |
| `claude "query"` | Interactive | Start with initial prompt | `claude "Explain code"` |
| `claude -p "query"` | Headless | Query, print, exit | `cat file.txt \| claude -p "summarize"` |
| `claude -c` | Interactive | Resume most recent session | `claude -c` |
| `claude -r <id>` | Interactive | Resume specific session | `claude -r "abc123"` |
| `claude update` | Headless | Update CLI to latest version | `claude update` |
| `claude mcp` | Headless | Manage MCP servers | `claude mcp list` |
| `--output-format` | Headless | Set output format (text/json/stream-json) | `--output-format json` |
| `--append-system-prompt` | Both | Add to default prompt (recommended) | `--append-system-prompt "Be terse"` |
| `--system-prompt` | Both | Replace entire prompt | `--system-prompt "JSON only"` |
| `--dangerously-skip-permissions` | Both | Skip all permission prompts | **Use with extreme caution** |
| `--disallowedTools` | Both | Block specific tools | `--disallowedTools "Bash(rm *)"` |
| `--model` | Both | Override default model | `--model claude-opus-4` |

---

## 4. Kitty Terminal Integration

### 4.1 Critical Configuration: Multi-line Input Fix

**Problem:** Shift+Enter doesn't work in Kitty for multi-line input (works in VS Code).

**Solution:** Add to `~/.config/kitty/kitty.conf`:

```ini
# Enable Shift+Enter for newlines in Claude Code
# Only active when window title contains "claude"
map --when-focus-on title:claude shift+enter send_text normal,application \n
```

### 4.2 Director's Command Center Workflow

**Multi-Agent Orchestration with Kitty Tabs/Panes:**

```
Tab 1: Backend Development
├─ Pane 1: claude -r backend_refactor "Refactor auth service"
└─ Pane 2: claude -r backend_tests "Write tests for login"

Tab 2: Frontend Development  
├─ Pane 3: claude -r frontend_ui "Update dashboard UI"
└─ Pane 4: claude -r frontend_tests "Add e2e tests"

Tab 3: Monitoring & Automation
├─ Pane 5: tail -f app.log | claude -p "Monitor for anomalies"
└─ Pane 6: claude -p "Run deployment" --dangerously-skip-permissions
```

**Kitty Hotkeys:**
- `CMD+j/k`: Switch tabs
- `CMD+[/]`: Switch panes
- `CMD+t`: New tab
- `CMD+enter`: New pane

### 4.3 Current Limitations

| Feature | Status | Workaround |
|---------|--------|------------|
| **Graphics (Kitty Protocol)** | ❌ Not implemented | Request feature in GitHub issues |
| **Image Display** | ❌ Cannot display inline | Agent can Read(image.png) but not display it |
| **Markdown Rendering** | ✅ Supported | For raw source: `claude "write to file.md"` |

---

## 5. Personal Automation: Shell Functions

### 5.1 Environment Inheritance Gotcha

**Issue:** Claude Code may ignore your custom shell (fish, custom zsh) and default to system shell.

**Solution:** Put critical aliases/functions in system default shell config (e.g., `~/.zshrc` or `~/.bashrc`).

### 5.2 Blueprint 1: `fix` Function (Auto-Fix Last Command)

**Add to `~/.zshrc`:**

```bash
# Auto-fix the previously failed command
fix() {
  # Get the last command from history
  local last_command=$(fc -ln -1)
  
  # Execute and capture output
  local output
  output=$(eval $last_command 2>&1)
  
  # Create prompt for Claude
  local prompt="The following command failed:

COMMAND:
\`\`\`sh
$last_command
\`\`\`

OUTPUT:
\`\`\`
$output
\`\`\`

Please analyze and provide the corrected command with a brief explanation."

  # Send to Claude
  echo "$prompt" | claude -p --append-system-prompt "You are a shell debugging expert."
}
```

**Usage:**
```bash
$ pnpm test
# Command fails...

$ fix
# Claude analyzes and suggests fix
```

### 5.3 Blueprint 2: `x()` Function (Natural Language Commands)

**Add to `~/.zshrc`:**

```bash
# Generate commands from natural language
x() {
  local prompt="$*"
  
  claude -p "$prompt" \
    --allowedTools "Read" \
    --append-system-prompt "You are a command-line expert. Output ONLY the raw command(s), with no Markdown, no backticks, and no explanation."
}
```

**Usage:**
```bash
$ x "find all files over 50MB created in the last week and zip them"
# Outputs: find . -type f -size +50M -mtime -7 | tar -czf large_files.tar.gz -T -
```

---

## 6. Team Automation: Custom Slash Commands

### 6.1 Architecture

**Hierarchy:**
- **User Commands:** `~/.claude/commands/` (personal)
- **Project Commands:** `.claude/commands/` (team, committed to Git)

### 6.2 Command Engineering

**Structure:** Markdown files with YAML frontmatter

**File:** `.claude/commands/commit.md`

```markdown
---
allowed-tools: 
  - Bash(git add:*)
  - Bash(git commit:*)
argument-hint: [message]
description: Create a git commit with AI-generated message
---

1. Run `git add .` to stage all changes
2. Analyze the staged changes using `git diff --cached`
3. Draft a concise, conventional commit message
4. If $ARGUMENTS is provided, use that as the commit message
5. Execute `git commit -m "<message>"`
```

### 6.3 Frontmatter Reference

| Key | Purpose | Example |
|-----|---------|---------|
| `allowed-tools` | Permitted tools for this command | `Bash(git add:*)` |
| `argument-hint` | Auto-completion hint | `[message]` |
| `description` | Shown in `/help` menu | `Create git commit` |
| `model` | Force specific model | `claude-3-5-haiku-20241022` |
| `disable-model-invocation` | Prevent autonomous calling | `false` |

### 6.4 Blueprint: `/test` Command (Enforce Standards)

**File:** `.claude/commands/test.md`

```markdown
---
description: Create Jest tests for the specified file(s)
argument-hint: [file-path]
allowed-tools:
  - Read(**/*.js)
  - Write(__tests__/*.test.js)
---

Create comprehensive tests for: $ARGUMENTS

## Test Requirements (MUST follow):
1. Use Jest and React Testing Library
2. Place all test files in `__tests__/` directory
3. Mock all Firebase/Firestore dependencies
4. Test all major functionality including edge cases
5. Aim for 90%+ code coverage
6. Follow existing test patterns in the codebase

## Test Structure:
- Describe blocks for each component/function
- Test positive cases
- Test negative/error cases
- Test edge cases
- Include setup/teardown as needed
```

---

## 7. Maximum Extensibility: Model Context Protocol (MCP)

### 7.1 Configuration Landscape

**CRITICAL DISTINCTION:**

| Product | Config File | How to Add Servers |
|---------|-------------|-------------------|
| **claude CLI** (This Guide) | `~/.claude.json` OR `.mcp.json` | `claude mcp add...` OR manual JSON edit |
| **Claude Desktop** (GUI) | `~/Library/Application Support/Claude/claude_desktop_config.json` | GUI Settings OR manual JSON edit |

**⚠️ These are SEPARATE products with SEPARATE config files!**

### 7.2 The `claude mcp add` Command

**Syntax:**
```bash
claude mcp add [claude-flags] <server-name> -- [server-command-and-flags]
```

**The `--` separator is CRITICAL:**
- Before `--`: Flags for `claude mcp add`
- After `--`: Command to run the MCP server

**Example:**
```bash
claude mcp add \
  --scope user \
  --env API_KEY=123 \
  my-server \
  -- npx my-server-package --port 8080
```

### 7.3 Director's Method: Direct JSON Configuration

**File:** `~/.claude.json`

```json
{
  "mcpServers": {
    "sequential-thinking": {
      "type": "stdio",
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-sequential-thinking"
      ]
    },
    "filesystem": {
      "type": "stdio",
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem",
        "/Users/username/projects"
      ]
    },
    "custom-tool": {
      "type": "stdio",
      "command": "node",
      "args": [
        "/path/to/my/mcp-server/build/index.js"
      ],
      "env": {
        "API_KEY": "${MY_API_KEY}",
        "API_URL": "https://api.example.com"
      }
    }
  }
}
```

**Security:**
```bash
# MUST add to .gitignore
echo "~/.claude.json" >> ~/.gitignore
echo ".mcp.json" >> .gitignore
```

---

## 8. Integration Blueprints: Connecting the Crew

### 8.1 Blueprint 1: GitHub (Zero-Config)

**No MCP server needed!** Claude Code natively uses the GitHub CLI.

```bash
# Install
brew install gh

# Authenticate
gh auth login

# Add to project CLAUDE.md
echo "IMPORTANT: Use the 'gh' CLI for all GitHub tasks." >> CLAUDE.md
```

**Usage:**
```bash
claude "Create a PR for my current branch"
# Agent will use: gh pr create ...
```

### 8.2 Blueprint 2: Jira (3rd-Party MCP)

```bash
# Install and setup Composio Jira connector
npx @composio/mcp@latest setup "" "jira-mcp" --client claude

# Follow OAuth prompts
# Automatically adds to ~/.claude.json
```

**Verify:**
```bash
claude mcp list
# Should show: jira-mcp
```

### 8.3 Blueprint 3: Google Drive (Custom Build)

**Complexity:** High (Official MCP archived, must build custom)

**Steps:**

1. **Clone community server:**
```bash
git clone https://github.com/example/google-drive-mcp
cd google-drive-mcp
npm install
```

2. **Google Cloud Console:**
   - Create new project
   - Enable Google Drive API
   - Configure OAuth consent screen
   - Create OAuth 2.0 Client ID
   - Download `credentials.json`

3. **Build server:**
```bash
npm run build
```

4. **Register with Claude:**
```bash
claude mcp add gdrive-local --scope user \
  -- node /path/to/google-drive-mcp/build/index.js
```

5. **Verify:**
```bash
claude mcp list
claude "List my Google Drive files"
```

---

## 9. Ecosystem Augmentations

### 9.1 Force Multiplier: claudekit

**Install:**
```bash
brew install claudekit
```

**Instant Advanced Commands:**
- `/spec:create` - Generate feature specifications
- `/code-review` - Run 6-agent review squad
- `/git:status` - AI-powered git status
- Plus many more...

**Value:** Bridges gap between default CLI and full Agent SDK without development overhead.

### 9.2 Escalation Path: Claude Agent SDK

**When to use:**
- Task complexity exceeds slash command capabilities
- Need stateful, deeply custom agents
- Proprietary internal system integration required

**Not covered in this guide** (focus is on claude CLI, not SDK)

---

## 10. Director's Strategy & Checklist

### 10.1 5-Step Strategy

1. **Foundation (Control Room)**
   - Use Kitty as multiplexing terminal
   - Manage configs via Dotfiles repo
   - Implement hierarchical settings.json

2. **Instruction (Director's Notes)**
   - Master CLAUDE.md for persistent rules
   - Document architecture and constraints
   - Ensure consistent agent behavior

3. **Automation, Personal (Playbook)**
   - Build shell wrappers (fix, x())
   - Personal convenience functions
   - Rapid iteration tools

4. **Automation, Team (Screenplay)**
   - Create shared slash commands
   - Enforce team standards
   - Store in `.claude/commands/`

5. **Extensibility (The Crew)**
   - Start with native tools (gh CLI)
   - Add force multipliers (claudekit)
   - Connect 3rd-party MCPs (Jira)
   - Build custom MCPs when needed

### 10.2 Director's Certification Checklist

- [ ] **Kitty:** `kitty.conf` updated with Shift+Enter mapping
- [ ] **Dotfiles:** `~/.claude/settings.json` and `~/.claude/CLAUDE.md` symlinked from dotfiles repo
- [ ] **Security:** `~/.claude.json` added to `.gitignore`
- [ ] **Global Config:** `~/.claude/settings.json` exists with model and permissions
- [ ] **Instructions:** Project has `CLAUDE.md` with architecture and standards
- [ ] **Shell Functions:** At least one custom function (fix or x()) in `.zshrc`
- [ ] **Slash Commands:** At least one team command in `.claude/commands/`
- [ ] **Ecosystem:** `claudekit` installed
- [ ] **GitHub:** `gh` CLI installed and authenticated
- [ ] **MCP:** At least one MCP server connected (`claude mcp list`)

---

## 11. Integration with AiCan SOP v22.2 & v23

### 11.1 Alignment with SOP v22.2

**Claude Code as Development Agent:**
- Aligns with Cursor Composer integration
- Complements GitHub Copilot Enterprise
- Provides terminal-based agentic workflow
- Follows same quality gates (P0/P1/P2)

**Configuration Synergy:**
```json
{
  "cursor.ai.integration": {
    "claude_code": true,
    "shared_context": true,
    "unified_bus": true
  }
}
```

### 11.2 SOP v23 Roadmap Integration

**Q1 2025:**
- Integrate Claude Code with knowledge grounding layer
- Connect to semantic memory system
- Implement adaptive resource allocation

**Q2 2025:**
- Enable self-evolution experiments via Claude Code
- Autonomous architectural improvements
- Learning from execution history

---

## Appendix A: Quick Reference Card

```bash
# === ESSENTIAL COMMANDS ===
claude                          # Interactive REPL
claude -p "query"              # Headless mode
claude -c                      # Continue last session
claude mcp list                # List MCP servers

# === AUTOMATION ===
cat file | claude -p "task"    # Pipe data in
claude -p "task" --output-format json | jq '.'  # JSON out

# === CONFIGURATION ===
~/.claude/settings.json        # Global config
.claude/settings.json          # Project config
~/.claude/CLAUDE.md            # Global instructions
./CLAUDE.md                    # Project instructions

# === SAFETY ===
--append-system-prompt "..."   # Add to prompt (safe)
--disallowedTools "Bash(rm *)" # Block dangerous tools

# === MCP ===
claude mcp add server -- cmd   # Add MCP server
claude mcp list                # List servers
```

---

**Maintained by:** AiCan DSM Development Team  
**Last Updated:** 2025-11-02  
**Integration:** SOP v22.2 Development Tooling  
**Next Evolution:** SOP v23 Q1 2025

---

**End of Document**
