# Archive Directory

**Correlation-ID:** corr-20251102T093605Z

## Purpose

This directory is designated for storing large session artifacts, experimental data, and temporary files that should remain local to developer machines and not be committed to the GitHub repository.

## Background

GitHub enforces a 100MB file size limit for repository files. Files exceeding this limit will cause push failures. This archive directory provides a standardized location for developers to store large artifacts locally without risking accidental commits.

## Usage Guidelines

### What Belongs Here

- Session recordings and transcripts (`*.jsonl` files from experiments)
- Database snapshots and development databases (`*.db` files)
- Large binary artifacts from local testing
- Temporary data dumps and analysis outputs
- Any file larger than 50MB (to stay well below GitHub's 100MB limit)

### What Does NOT Belong Here

- Production configuration files
- Source code
- Small documentation or metadata files
- Files required for CI/CD or deployment

## Git LFS Migration

Files with `*.jsonl` and `*.db` extensions are now configured for Git LFS tracking in the repository's `.gitattributes` file. However, **existing large files in git history must be migrated manually** by maintainers.

### Known Large Files to Migrate

1. `bus/inbox/gg_inbox.jsonl` - Message bus inbox
2. `s23g/monitoring/scientist_agent.db` - Monitoring database

### Migration Process

Maintainers can use the provided migration script to safely migrate these files to LFS:

````bash
# Review and run the migration script
./scripts/fix_large_files.sh

# The script will guide you through:
# 1. Creating a backup branch
# 2. Verifying prerequisites
# 3. Running git lfs migrate commands
# 4. Force-pushing with --force-with-lease
````

**Important:** History rewriting requires coordination with all collaborators. See `scripts/fix_large_files.sh` for detailed instructions.

## Local Development

Developers should add large artifacts to this directory and ensure it is listed in `.gitignore` (or use `.git/info/exclude` for local-only exclusions).

### Example `.gitignore` Entry

````gitignore
# Archive directory - keep session artifacts local
archive/*
!archive/README.md
````

## Verification

After the LFS migration is complete, verify that files are tracked correctly:

````bash
# Check which files are tracked by LFS
git lfs ls-files

# View an LFS pointer (not the full file)
git show HEAD:bus/inbox/gg_inbox.jsonl

# Expected output: "version https://git-lfs.github.com/spec/v1 ..."
````

## References

- **Correlation-ID:** corr-20251102T093605Z
- **Related PR:** LFS migration scaffolding
- **Git LFS Documentation:** https://git-lfs.github.com/
- **SOP v13:** Repository operating procedures

---

**Note:** This archive directory and LFS migration preparation are non-destructive changes. No history rewriting occurs in this PR. Maintainers must run the migration script manually when authorized.
