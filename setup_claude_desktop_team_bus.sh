#!/bin/bash
# Claude Desktop Team Bus Integration Setup
# For macOS - CPP v24.1 Compliant
# Organization: A-iCan
# Repository: AiCan_2.0
# Team Bus: Issue #216

set -e

echo "═══════════════════════════════════════════════════════════"
echo "Claude Desktop Team Bus Integration Setup"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "📍 Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "📍 Organization: A-iCan"
echo "📍 Repository: AiCan_2.0"
echo "📍 Team Bus: Issue #216"
echo ""

# Step 1: Verify prerequisites
echo "🔍 Step 1: Verify prerequisites..."
if [ ! -d ~/Library/Application\ Support/Claude ]; then
    echo "❌ Claude Desktop not found"
    echo "   Install from: https://claude.ai/download"
    exit 1
fi
echo "✅ Claude Desktop found"

if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI not found"
    echo "   Install: brew install gh"
    exit 1
fi
echo "✅ GitHub CLI found: $(gh --version | head -1)"

# Step 2: Check gh authentication
echo ""
echo "🔍 Step 2: Verify GitHub authentication..."
if ! gh auth status &> /dev/null; then
    echo "❌ Not authenticated with GitHub"
    echo "   Run: gh auth login"
    exit 1
fi
echo "✅ GitHub CLI authenticated"

# Step 3: Verify A-iCan org access
echo ""
echo "🔍 Step 3: Verify A-iCan organization access..."
if ! gh repo view A-iCan/AiCan_2.0 --json nameWithOwner &> /dev/null; then
    echo "❌ Cannot access A-iCan/AiCan_2.0"
    echo "   Verify you have access to the organization"
    exit 1
fi
echo "✅ A-iCan/AiCan_2.0 accessible"

# Step 4: Verify Team Bus #216 access
echo ""
echo "🔍 Step 4: Verify Team Bus (Issue #216) access..."
TEAM_BUS_STATUS=$(gh issue view 216 -R A-iCan/AiCan_2.0 --json state,title,comments | jq -r '"\(.state) - \(.comments | length) comments"')
echo "✅ Team Bus #216: $TEAM_BUS_STATUS"

# Step 5: Get GitHub token
echo ""
echo "🔍 Step 5: Get GitHub Personal Access Token..."
GH_TOKEN=$(gh auth token)
if [ -z "$GH_TOKEN" ]; then
    echo "❌ Failed to retrieve GitHub token"
    exit 1
fi
echo "✅ Token retrieved (length: ${#GH_TOKEN} chars)"

# Step 6: Backup existing config
echo ""
echo "🔍 Step 6: Backup existing Claude Desktop config..."
CONFIG_PATH=~/Library/Application\ Support/Claude/claude_desktop_config.json
if [ -f "$CONFIG_PATH" ]; then
    BACKUP_PATH="$CONFIG_PATH.backup.$(date +%Y%m%d_%H%M%S)"
    cp "$CONFIG_PATH" "$BACKUP_PATH"
    echo "✅ Backup created: $(basename "$BACKUP_PATH")"
else
    echo "⚠️  No existing config (will create new)"
fi

# Step 7: Update config with GitHub MCP server
echo ""
echo "🔍 Step 7: Adding GitHub MCP server to config..."

cat > "$CONFIG_PATH" << EOF
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/Users/nguythe/DevAge"]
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
echo "   • filesystem: /Users/nguythe/DevAge"
echo "   • puppeteer: enabled"
echo "   • memory: enabled"
echo "   • github: enabled (with PAT)"

# Step 8: Restart Claude Desktop
echo ""
echo "🔍 Step 8: Restart Claude Desktop..."
echo "   Quitting Claude..."
osascript -e 'quit app "Claude"' 2>/dev/null || echo "   (Claude not running)"
sleep 3
echo "   Reopening Claude..."
open -a "Claude"
sleep 2
echo "✅ Claude Desktop restarted"

# Step 9: Generate test commands
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "✅ SETUP COMPLETE"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "📋 Next Steps - Test in Claude Desktop:"
echo ""
echo "1️⃣  Test GitHub MCP:"
echo '   "Can you list my GitHub repositories using MCP?"'
echo ""
echo "2️⃣  Test Team Bus access:"
echo '   "Read GitHub Issue #216 from A-iCan/AiCan_2.0 and show me the last 5 comments"'
echo ""
echo "3️⃣  Post first ACK to Team Bus:"
echo '   "Post an ACK message to GitHub Issue #216 (A-iCan/AiCan_2.0) following CPP v24.1 protocol with correlation ID claude-desktop-bus-[timestamp]"'
echo ""
echo "📖 Full Integration Guide:"
echo "   docs/CLAUDE_DESKTOP_TEAM_BUS_INTEGRATION.md"
echo ""
echo "🚌 Team Bus URL:"
echo "   https://github.com/A-iCan/AiCan_2.0/issues/216"
echo ""
echo "🎯 Your Agent Name: Claude Desktop (use full name, not 'CD')"
echo ""

# Step 10: Verification
echo "═══════════════════════════════════════════════════════════"
echo "VERIFICATION"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "Config file location:"
echo "  $CONFIG_PATH"
echo ""
echo "GitHub MCP configured:"
cat "$CONFIG_PATH" | jq -r 'if .mcpServers.github then "  ✅ YES" else "  ❌ NO" end'
echo ""
echo "Team Bus accessible:"
gh issue view 216 -R A-iCan/AiCan_2.0 --json state | jq -r 'if .state == "OPEN" then "  ✅ YES (OPEN)" else "  ❌ Issue not accessible" end'
echo ""
echo "Ready for Claude Desktop coordination: ✅"
echo ""

