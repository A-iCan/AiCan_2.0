# archive/2025-11-02-session-artifacts

This directory contains the local session archive created 2025-11-02.

Purpose:
- Keep deprecated or large artifacts out of repository default history.
- Follow SOP v13/v22.2: archive deprecated files not related to SOP v22.2.

Correlation:
- Correlation-ID: corr-20251102T093605Z

Guidance:
- Do NOT push these large artifacts to GitHub unless they are migrated to Git LFS.
- To migrate, follow the migration script in scripts/fix_large_files.sh and coordinate a history-rewriting push (force-with-lease).
- If you prefer not to rewrite history, keep this directory local-only and reference it in a separate storage solution.

Verification (examples):
````bash
# Verify Git LFS pointers after migration:
git lfs ls-files

# View pointer content in a commit:
git show <commit-sha>:bus/inbox/gg_inbox.jsonl
````
