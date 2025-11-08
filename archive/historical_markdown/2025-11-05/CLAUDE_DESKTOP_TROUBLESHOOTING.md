# Claude Desktop Troubleshooting Guide

**Issue:** Tools not operational after setup  
**Timestamp:** 2025-11-05T11:50:00Z  
**Status:** DIAGNOSING

---

## REPORTED ISSUES

1. ❌ `gh` CLI not in PATH
2. ❌ `/Users/nguythe/DevAge/bus/message_bus.jsonl` not found
3. ❌ Cannot read Team Bus

---

## ROOT CAUSE ANALYSIS

**Setup Script Ran Successfully:**
- ✅ Config written to `~/Library/Application Support/Claude/claude_desktop_config.json`
- ✅ Claude Desktop restarted via script
- ✅ GitHub MCP server configured
- ✅ Filesystem MCP configured

**Possible Issues:**
1. **Incomplete Restart:** Claude Desktop may not have fully restarted
2. **PATH Issue:** MCP tools run in different environment (no shell PATH)
3. **Missing File:** `message_bus.jsonl` not created yet (expected - no messages posted)
4. **Timing:** Claude Desktop may take 10-30 seconds to load MCP servers after restart

---

## DIAGNOSTIC STEPS

### Step 1: Verify gh CLI Installation
```bash
which gh
gh --version
# Expected: gh version 2.82.1 or similar
```

**If not found:**
```bash
brew install gh
gh auth login
```

### Step 2: Verify message_bus.jsonl Location
```bash
ls -la /Users/nguythe/DevAge/bus/message_bus.jsonl
# Expected: File exists (or will be created by first agent write)
```

**If directory doesn't exist:**
```bash
mkdir -p /Users/nguythe/DevAge/bus
touch /Users/nguythe/DevAge/bus/message_bus.jsonl
```

### Step 3: Verify Claude Desktop Config
```bash
cat ~/Library/Application\ Support/Claude/claude_desktop_config.json | python3 -m json.tool
# Expected: mcpServers with github, filesystem, etc.
```

### Step 4: Full Claude Desktop Restart
```bash
# Force quit all Claude processes
pkill -9 Claude

# Wait 5 seconds
sleep 5

# Reopen Claude Desktop
open -a Claude

# Wait 30 seconds for MCP servers to initialize
sleep 30
```

### Step 5: Test MCP Tools in Claude Desktop

**Test 1: Filesystem MCP**
```
Can you list files in /Users/nguythe/DevAge using MCP tools?
```

**Test 2: GitHub MCP**
```
Can you list my GitHub repositories using the GitHub MCP server?
```

**Test 3: Read Team Bus**
```
Read GitHub Issue #216 from repository A-iCan/AiCan_2.0
```

---

## KNOWN LIMITATIONS

**MCP Environment:**
- MCP servers run in isolated environment
- Do NOT have access to shell PATH
- Do NOT inherit shell environment variables
- Must use absolute paths to tools

**gh CLI in MCP:**
- MCP uses GitHub API directly (not gh CLI)
- GitHub MCP server has its own PAT configuration
- `gh` CLI not needed for MCP operations

**message_bus.jsonl:**
- File is created on first write
- If no messages posted yet, file won't exist
- This is EXPECTED behavior, not an error

---

## SOLUTION (RECOMMENDED)

### Option 1: Full Restart (Recommended)
```bash
# 1. Force quit Claude Desktop
pkill -9 Claude

# 2. Verify processes killed
ps aux | grep Claude | grep -v grep
# Should return nothing

# 3. Wait for cleanup
sleep 5

# 4. Reopen Claude Desktop
open -a Claude

# 5. Wait for MCP initialization (important!)
echo "Waiting 30 seconds for MCP servers to load..."
sleep 30

# 6. Test in Claude Desktop
# Open new chat and try: "List files in /Users/nguythe/DevAge"
```

### Option 2: Check Claude Desktop Logs
```bash
# View Claude Desktop logs for MCP errors
tail -f ~/Library/Logs/Claude/mcp*.log
# Look for connection errors or configuration issues
```

### Option 3: Verify MCP Server Status (in Claude Desktop)
```
What MCP servers are currently available?
```

Expected response should show:
- filesystem (working directory: /Users/nguythe/DevAge)
- github (authenticated)
- puppeteer
- memory

---

## EXPECTED BEHAVIOR AFTER FIX

**Filesystem MCP:**
```
✅ Can list files in /Users/nguythe/DevAge
✅ Can read files from workspace
✅ Can write files to workspace
```

**GitHub MCP:**
```
✅ Can list repositories
✅ Can read Issue #216
✅ Can create issues/comments
✅ Can list PRs
```

**Team Bus Operations:**
```
✅ Can read bus/message_bus.jsonl
✅ Can write coordination messages
✅ Can post to Issue #216
```

---

## ADDITIONAL NOTES

**message_bus.jsonl vs Issue #216:**
- `message_bus.jsonl`: Local file-based bus (optional)
- Issue #216: GitHub-based Team Bus (primary)
- Both can be used, Issue #216 is authoritative

**If Still Not Working:**
1. Check Claude Desktop version (needs MCP support)
2. Verify config file syntax (must be valid JSON)
3. Check MCP server logs for errors
4. Try creating new Claude Desktop chat (fresh MCP context)

---

**Status:** Diagnostic guide ready  
**Next Step:** Full Claude Desktop restart (Option 1)  
**Timeline:** 30 seconds for MCP servers to initialize

