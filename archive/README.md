# Archive Directory

This directory contains session artifacts and large files that should be kept locally and not committed to the repository.

## Correlation-ID

corr-20251102T093605Z

## Archived Artifacts

Large files that exceed GitHub's 100MB limit have been identified and should be migrated to Git LFS:

- `bus/inbox/gg_inbox.jsonl` - Message bus inbox file
- `s23g/monitoring/scientist_agent.db` - Monitoring database

## Local Migration Steps

See `scripts/fix_large_files.sh` for guidance on migrating these files to Git LFS locally.

## Note

This directory is for documentation purposes. Actual large files should be tracked via Git LFS using the patterns defined in `.gitattributes`.
