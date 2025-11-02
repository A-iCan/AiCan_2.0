# Archive Directory

This directory is intended for local session artifacts that exceed GitHub's file size limits.

## Correlation-ID
corr-20251102T093605Z

## Large Files Identified

The following files have been identified as exceeding GitHub's 100MB file size limit:

- `bus/inbox/gg_inbox.jsonl` - Message bus inbox artifact
- `s23g/monitoring/scientist_agent.db` - Agent monitoring database

## LFS Migration

Git LFS tracking has been configured via `.gitattributes` for:
- `*.jsonl` files
- `*.db` files

## Local Migration Steps

To migrate large files to LFS locally, use the provided script:
```bash
chmod +x scripts/fix_large_files.sh
./scripts/fix_large_files.sh <commit-sha>:bus/inbox/gg_inbox.jsonl
```

**Note:** History rewriting operations should be coordinated with maintainers before execution.

## Verification

After LFS migration:
```bash
git lfs ls-files
git show <commit-sha>:bus/inbox/gg_inbox.jsonl
```
