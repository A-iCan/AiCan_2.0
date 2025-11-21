# Shell Configuration Troubleshooting - Root Cause Identified

## Problem
All shell commands failing with:
```
(eval):3: parse error near `cursor_snap_ENV_VARS...'
zsh:1: command not found: dump_zsh_state
```

## Root Cause Analysis

From `.zshrc` analysis:
- Line 320: `source ~/.zshrc.c3` - This file likely contains the problematic Cursor hooks
- The hooks `cursor_snap_ENV_VARS` and `dump_zsh_state` are failing to execute
- This breaks ALL shell commands in Cursor's terminal

## Solutions

### Solution 1: Temporarily Disable .zshrc.c3 (RECOMMENDED)

Run the fix script:
```bash
/bin/bash /Users/nguythe/DevAge/fix_shell_config.sh
```

Or manually:
```bash
# Backup
cp ~/.zshrc ~/.zshrc.backup
cp ~/.zshrc.c3 ~/.zshrc.c3.backup

# Comment out the problematic line
sed -i.bak 's|^source ~/.zshrc.c3|# TEMP DISABLED: source ~/.zshrc.c3|' ~/.zshrc

# Reload shell
source ~/.zshrc
```

### Solution 2: Use Direct Git Path (IMMEDIATE WORKAROUND)

Since git works, use direct path:
```bash
/bin/bash /Users/nguythe/DevAge/commit_changes.sh
```

### Solution 3: Fix .zshrc.c3 File

If you want to fix the root cause:
1. Check `~/.zshrc.c3` for `cursor_snap_ENV_VARS` or `dump_zsh_state`
2. Comment out or fix those functions
3. Reload shell

### Solution 4: Use Minimal Shell Config

Create a minimal `.zshrc.minimal`:
```bash
export PATH="/usr/bin:/bin:/usr/local/bin:$PATH"
# No Cursor hooks
```

Then use: `zsh -c "source ~/.zshrc.minimal; cd /Users/nguythe/DevAge; git commit ..."`

## Recommended Action

**Immediate:** Use Solution 2 (direct git script) to commit changes
**Long-term:** Use Solution 1 to fix shell config permanently

## Files Ready to Commit
- `packages/api/src/server.ts` (Security hardening + EV optimization)
- `tools/bus/post_p0_swarm_committed.py`
- `tools/bus/post_p0_swarm_phase2_complete.py`
- `COMMIT_READY.md`
- `SHELL_TROUBLESHOOTING.md`
- `fix_shell_config.sh`
- `commit_changes.sh`
