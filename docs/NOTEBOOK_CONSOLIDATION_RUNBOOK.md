# Notebook Consolidation Runbook

## Overview

The Notebook Consolidation system automatically collects scattered agent activity logs from various locations in the repository and consolidates them into a canonical scientific notebook. This enables centralized log analysis, debugging, and historical tracking of agent behavior.

## Architecture

### Components

1. **Consolidation Script** (`.github/scripts/consolidate_notebook.py`)
   - Scans known log locations
   - Parses JSONL files
   - Adds source metadata
   - Sorts by timestamp
   - Writes consolidated output

2. **GitHub Actions Workflow** (`.github/workflows/notebook-consolidation.yml`)
   - Runs daily at midnight UTC (scheduled)
   - Can be manually triggered
   - Supports dry-run and production modes
   - Commits results to repository

3. **Canonical Notebook** (`.ai_can/notebook/message_notebook.jsonl`)
   - JSONL format
   - Each entry includes original data plus `_consolidation_metadata`
   - Sorted chronologically

### Data Sources

The consolidation script scans these locations:

- `DevAge/bus/message_bus.jsonl` - Primary message bus
- `DevAge/bus/telemetry_bus.jsonl` - Telemetry data
- `DevAge/bus/monitoring_bus.jsonl` - Monitoring events
- `DevAge/bus/outbox/bus_outbox.jsonl` - Outbox messages
- `DevAge/bus/outbox/sop_v17_3_1_envelopes.jsonl` - SOP envelopes
- `DevAge/coordination/CG_ASSESS_CU.jsonl` - Coordination logs
- `logs/asset_integrations.jsonl` - Asset integration logs
- `data/enhanced_monitor/events.jsonl` - Enhanced monitoring events

## Usage

### Manual Execution (Dry-Run)

To preview consolidation without writing the canonical notebook:

```bash
python .github/scripts/consolidate_notebook.py --dry-run
```

This creates a preview file at `.github/workflow-logs/consolidation_preview_<timestamp>.jsonl`

### Manual Execution (Production)

To write the canonical notebook:

```bash
python .github/scripts/consolidate_notebook.py --no-dry-run
```

This creates `.ai_can/notebook/message_notebook.jsonl`

### Custom Output Location

```bash
python .github/scripts/consolidate_notebook.py --no-dry-run --output /path/to/custom.jsonl
```

### Via GitHub Actions

#### Dry-Run Mode (Default)

Navigate to Actions → Notebook Consolidation → Run workflow

- Keep "Run in dry-run mode" checked
- Click "Run workflow"
- Download the preview artifact after completion

#### Production Mode

Navigate to Actions → Notebook Consolidation → Run workflow

- Uncheck "Run in dry-run mode"
- Click "Run workflow"
- The canonical notebook will be committed to the repository

## Automated Schedule

The workflow runs automatically:
- **Daily at midnight UTC** (production mode)
- Commits consolidated notebook to main branch
- No manual intervention required

## Safety Features

### Dry-Run by Default

The script defaults to dry-run mode to prevent accidental overwrites. You must explicitly use `--no-dry-run` to write the canonical notebook.

### Invalid JSON Handling

The script gracefully handles:
- Malformed JSON lines (logs warning, continues)
- Empty lines (skips)
- Non-JSON content (skips)
- Missing files (skips, logs warning)

### Metadata Preservation

Each consolidated entry includes:
```json
{
  ...original_entry_fields...,
  "_consolidation_metadata": {
    "source_file": "DevAge/bus/message_bus.jsonl",
    "consolidated_at": "2025-10-28T08:00:00Z"
  }
}
```

## Troubleshooting

### Issue: No entries consolidated

**Symptoms:** Script reports 0 entries found

**Possible Causes:**
1. No log files exist in scanned locations
2. All log files are empty
3. All JSON is malformed

**Resolution:**
1. Check that source files exist: `ls -la DevAge/bus/*.jsonl`
2. Verify file contents: `head DevAge/bus/message_bus.jsonl`
3. Review warnings in script output

### Issue: Workflow fails to commit

**Symptoms:** Workflow runs but doesn't create commit

**Possible Causes:**
1. No changes detected (notebook already up-to-date)
2. Permission issues
3. Git configuration issues

**Resolution:**
1. Check workflow logs for "No changes to commit" message (expected)
2. Verify workflow has `contents: write` permission
3. Ensure bot credentials are configured

### Issue: Preview file not created

**Symptoms:** Dry-run completes but no preview file exists

**Possible Causes:**
1. `.github/workflow-logs/` excluded by .gitignore
2. No entries to consolidate
3. Script error

**Resolution:**
1. Check script exit code and output
2. Verify `.github/workflow-logs/` directory is writable
3. Review script logs for errors

## Monitoring

### Workflow Status

Check workflow runs:
```
Actions → Notebook Consolidation → All workflow runs
```

### Log Analysis

View consolidated notebook:
```bash
# Count entries
wc -l .ai_can/notebook/message_notebook.jsonl

# View first entry
head -1 .ai_can/notebook/message_notebook.jsonl | jq .

# View last entry
tail -1 .ai_can/notebook/message_notebook.jsonl | jq .

# Count by source
jq -r '._consolidation_metadata.source_file' .ai_can/notebook/message_notebook.jsonl | sort | uniq -c
```

### Metrics

Track over time:
- Total entries consolidated
- Entries per source file
- Consolidation frequency
- File size growth

## Maintenance

### Adding New Log Sources

To scan additional log locations:

1. Edit `.github/scripts/consolidate_notebook.py`
2. Add path to `LOG_LOCATIONS` list:
   ```python
   LOG_LOCATIONS = [
       # ... existing entries ...
       "path/to/new/logfile.jsonl",
   ]
   ```
3. Update workflow documentation
4. Test with dry-run

### Modifying Consolidation Logic

The consolidation process:
1. `scan_jsonl_file()` - Reads and parses JSONL
2. `consolidate_logs()` - Collects and adds metadata
3. `write_notebook()` - Outputs consolidated data

Modify these functions as needed for custom behavior.

### Archival Strategy

Consider implementing:
- Monthly rotation of canonical notebook
- Compression of old notebooks
- Long-term archival to cloud storage

## Integration

### With Google Drive Archival

Future enhancement: Automatic upload to Google Drive for long-term storage and sharing.

### With Analysis Tools

The JSONL format is compatible with:
- jq for command-line analysis
- Python pandas for data analysis
- Jupyter notebooks for visualization
- Log aggregation tools (ELK, Splunk, etc.)

## Security Considerations

### Sensitive Data

Ensure logs don't contain:
- API keys or secrets
- Personal identifiable information (PII)
- Confidential business data

### Access Control

The canonical notebook is committed to the repository. Consider:
- Private repository settings
- Branch protection rules
- Limited access to production logs

## Performance

### Script Performance

Typical execution:
- **Small repo** (<1000 entries): <1 second
- **Medium repo** (1000-10000 entries): 1-5 seconds
- **Large repo** (>10000 entries): 5-30 seconds

### Optimization

For large repositories:
- Use streaming processing (already implemented)
- Consider incremental consolidation
- Implement pagination for very large notebooks

## References

- Script: `.github/scripts/consolidate_notebook.py`
- Workflow: `.github/workflows/notebook-consolidation.yml`
- Tests: `tests/test_consolidate_notebook.py`
- SOP: `DevAge/SOP_v13.md`

## Support

For issues or questions:
1. Check this runbook
2. Review workflow logs
3. Run tests: `pytest tests/test_consolidate_notebook.py -v`
4. Check script output with `--help`
