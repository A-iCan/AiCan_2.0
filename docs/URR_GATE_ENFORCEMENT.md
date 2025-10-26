# URR Gate Enforcement

This directory contains the URR (Usage Request Record) validation system that enforces VAR (Verification Audit Record) presence checking.

## Overview

The URR validation system ensures that all URR entries reference valid VAR records before being accepted. This maintains audit trail integrity and compliance.

## Components

### 1. validate_urr.py

Validation script that:
- Parses URR records from `DevAge/bus/urr_bus.jsonl`
- Extracts VAR references (correlation_ids, run_ids, event_ids)
- Verifies VAR entries exist in `DevAge/bus/var_bus.jsonl`
- Generates detailed validation report in `artifacts/urr_validation.json`
- Returns exit code 0 (pass) or 1 (fail)

### 2. urr-gate.yml

GitHub Actions workflow that:
- Runs on push to main/develop or on PRs
- Executes validate_urr.py
- Uploads validation report as artifact
- Fails the build if VAR references are missing

## Usage

### Command Line

```bash
# Basic usage (uses defaults)
python scripts/validate_urr.py

# With custom paths
python scripts/validate_urr.py \
  --urr-file path/to/urr_bus.jsonl \
  --var-bus-file path/to/var_bus.jsonl \
  --output-dir path/to/artifacts
```

### GitHub Actions

The workflow runs automatically on:
- Push to main or develop branches
- Pull request events (opened, synchronize, reopened)
- Manual workflow dispatch

View results:
1. Check workflow run status
2. Download `urr-validation-report` artifact
3. Review `urr_validation.json` for details

## URR Format

URR records should reference VARs in the payload:

```json
{
  "event_id": "urr-usage-001",
  "correlation_id": "URR-001",
  "ts": "2025-10-26T23:10:00Z",
  "type": "usage",
  "payload": {
    "var_correlation_ids": ["VAR-001", "VAR-002"],
    "var_run_ids": [12345, 12346],
    "description": "Description of usage"
  }
}
```

## VAR Format

VAR records are indexed by correlation_id, run_id, and event_id:

```json
{
  "correlation_id": "VAR-001",
  "run_id": 12345,
  "event_id": "var-validation-001",
  "ts": "2025-10-26T23:00:00Z",
  "type": "verification",
  "payload": {
    "status": "COMPLETE"
  }
}
```

## Validation Report

The validation report includes:

```json
{
  "validation_timestamp": "2025-10-26T23:32:54.378540+00:00",
  "summary": {
    "total_urrs": 3,
    "passed": 2,
    "failed": 1,
    "no_var_refs": 0,
    "total_var_references": 4,
    "total_found": 3,
    "total_missing": 1,
    "overall_status": "PASSED|FAILED"
  },
  "validation_results": [
    {
      "urr_id": "urr-usage-001",
      "timestamp": "2025-10-26T23:33:52.841603+00:00",
      "var_references": ["VAR-001"],
      "missing_vars": [],
      "found_vars": ["VAR-001"],
      "status": "passed|failed|no_var_refs"
    }
  ],
  "errors": []
}
```

## Status Codes

- `passed`: All VAR references found
- `failed`: One or more VAR references missing
- `no_var_refs`: URR has no VAR references (not a failure)

## Exit Codes

- `0`: Validation passed (no missing VAR references)
- `1`: Validation failed (missing VAR references or errors)

## File Locations

- URR bus: `DevAge/bus/urr_bus.jsonl`
- VAR bus: `DevAge/bus/var_bus.jsonl`
- Validation report: `artifacts/urr_validation.json`

## Integration with SOP v13/v14

This system aligns with:
- KASD decision framework (Know, Assess, Strategize, Delegate)
- H0M hypothesis testing (measurable outcomes)
- Zero-Fake principle (no fabricated metrics)
- Bus architecture (JSONL message format)

## Troubleshooting

### Issue: VAR not found

**Cause**: VAR record missing from var_bus.jsonl

**Solution**: 
1. Verify VAR was created
2. Check VAR is written to var_bus.jsonl
3. Ensure correlation_id/run_id matches

### Issue: Empty bus files

**Cause**: Bus files don't exist

**Solution**: Script auto-creates empty files (passes validation)

### Issue: Invalid JSON

**Cause**: Malformed JSONL entries

**Solution**: Check logs for line numbers and fix JSON formatting
