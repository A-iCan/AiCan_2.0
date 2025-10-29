# AiCan Read Debugger - Raycast Extension

Debug and test AiCan Read story generation directly from Raycast.

## Commands

### 1. Check AiCan Read Status
- ✅ Verifies dev server is running
- ✅ Checks git status
- ✅ Validates dependencies
- ✅ Confirms build exists

### 2. Test Story Generation
- Calls API directly
- Shows exactly what API returns
- Compares expected vs actual
- Identifies placeholder vs real data

### 3. Open Dev Server
- Starts server if not running
- Opens app in browser
- One-click access

### 4. Run Full Diagnostic
- Provides browser console script
- Checks store state
- Validates DOM rendering
- Identifies where the chain breaks

## Installation

```bash
cd /Users/nguythe/DevAge/raycast-aican-debug
npm install
npm run dev
```

Then in Raycast:
- Import extension from this directory
- Commands will appear in Raycast search

## Usage

1. **Cmd + Space** (open Raycast)
2. Type "AiCan" to see commands
3. Select command to run

## Quick Debugging Workflow

1. **Check AiCan Read Status** - Verify everything is set up
2. **Open Dev Server** - Start app if needed
3. **Test Story Generation** - See what API returns
4. **Run Full Diagnostic** - Check browser state
5. Compare API output vs browser state to find break point

## Why This Helps

Instead of:
```
1. Open terminal
2. cd to project
3. Run command
4. Copy output
5. Open browser
6. Open console
7. Run diagnostic
8. Copy output
9. Compare
```

Now:
```
1. Cmd + Space
2. Type "AiCan"
3. Select command
4. Done
```

**Time saved: ~5 minutes per debugging session**

## Integration with AiCan Read

This extension:
- ✅ Uses absolute paths (works from anywhere)
- ✅ Checks common issues (server, git, deps)
- ✅ Provides copy-paste diagnostic scripts
- ✅ Shows API response vs store state
- ✅ Identifies exact break point in data flow

## Next Steps

After running diagnostics, you'll know:
- Is data in API response? (Test Story Generation)
- Is data in store? (Run Full Diagnostic)
- Is data in DOM? (Run Full Diagnostic)
- Where is the break? (Compare results)

Then we can fix the ACTUAL problem instead of guessing.

