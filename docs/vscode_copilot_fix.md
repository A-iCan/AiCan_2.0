# VSCode Copilot 128 Tools Limit - Actual Fix

## The Real Problem
The "128 tools limit" error occurs at the **Claude API level**, not in our code. When VSCode extensions register tools through MCP (Model Context Protocol), they're all sent to Claude's API, which has a hard limit of 128 tools per request.

## Immediate Workarounds

### Option 1: Disable Tool-Heavy Extensions
1. Open VSCode Command Palette (`Cmd+Shift+P`)
2. Run: "Extensions: Show Installed Extensions"
3. Disable these common tool-heavy extensions:
   - Azure extensions (Azure Functions, Azure Storage, etc.)
   - AWS Toolkit
   - Database tools (MongoDB, PostgreSQL, etc.)
   - Unused language servers

### Option 2: Create Extension Profiles
1. Create a "Minimal" profile for Claude Code:
   ```
   Command Palette > Profiles: Create Profile
   Name: "Claude Code Minimal"
   ```
2. Only enable essential extensions in this profile
3. Switch profiles when using Claude Code

### Option 3: Manual Tool Selection (Current Best Practice)
1. Open VSCode Settings (`Cmd+,`)
2. Search for "mcp" or "model context"
3. Look for tool registration settings
4. Manually deselect tools until under 128

## Permanent Fix (Requires VSCode/Claude Update)

The permanent fix requires one of:
1. **Claude API Update** - Increase the 128 tool limit
2. **VSCode Copilot Update** - Implement intelligent tool batching
3. **MCP Protocol Update** - Support lazy loading of tools

## Automated Workaround Script

Create this script to temporarily disable extensions when using Claude Code: