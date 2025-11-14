# GitHub Issue De-duplication Script

## Purpose

P0 Factory Cleanup: Remove duplicate issues to unblock Jules Bot subscription.

This script finds all open issues with the `jules:auto` label, groups them by title,
and closes duplicates, keeping only the oldest (original) issue.

## Prerequisites

1. **Python 3.8+** installed
2. **PyGithub library**: `pip install PyGithub`
3. **GitHub Token**: Set `GITHUB_TOKEN` environment variable

## Installation

```bash
pip install PyGithub
```

## Usage

### Dry Run (Default - Safe)

```bash
export GITHUB_TOKEN='your_token_here'
python3 DevAge/tools/jules/cleanup_duplicates.py --repo A-iCan/AiCan_2.0
```

This will show what *would* be closed without actually closing anything.

### Live Run (Actually Close Duplicates)

```bash
export GITHUB_TOKEN='your_token_here'
python3 DevAge/tools/jules/cleanup_duplicates.py --repo A-iCan/AiCan_2.0 --run
```

**⚠️ WARNING**: This will actually close duplicate issues. Use with caution.

## Behavior

1. Fetches all open issues with `jules:auto` label
2. Groups issues by title (exact match)
3. For each group:
   - Keeps the oldest issue (by `created_at`)
   - Closes all duplicates
   - Adds a comment referencing the original issue
4. Provides verbose logging of all actions

## Safety Features

- **Dry-run by default**: Must explicitly use `--run` to actually close issues
- **Comments before closing**: Adds comment referencing original issue
- **Error handling**: Continues processing even if one issue fails
- **Verbose logging**: Shows exactly what will happen before execution

## Example Output

```
================================================================================
GitHub Issue De-duplication Script
Mode: DRY RUN
Repository: A-iCan/AiCan_2.0
================================================================================

Authenticating to GitHub...
Accessing repository: A-iCan/AiCan_2.0
✓ Repository found: A-iCan/AiCan_2.0

Fetching all open issues with label 'jules:auto' from A-iCan/AiCan_2.0...
✓ Found 45 open issues with 'jules:auto' label

Grouping issues by title...
✓ Found 25 unique issue titles

================================================================================
Processing duplicate groups...
================================================================================

Found duplicate group for: "H01: Implement feature X" (2 issues)
  -> Keeping original: #100 (created 2025-01-10 10:00:00)
  -> [DRY RUN] Would close duplicate: #101 (created 2025-01-10 11:00:00)

...

================================================================================
--- Cleanup Complete ---
================================================================================
Total issues kept: 25
Total duplicates closed: 20
Mode: DRY RUN

NOTE: This was a DRY RUN. No issues were actually closed.
To actually close duplicates, run with --run flag:
  python3 cleanup_duplicates.py --repo A-iCan/AiCan_2.0 --run
```

## Correlation

- **Task**: P0 Factory Cleanup
- **Correlation ID**: gg-strat-factory-cleanup-20251114
- **Priority**: P0 (Factory Blocker)
