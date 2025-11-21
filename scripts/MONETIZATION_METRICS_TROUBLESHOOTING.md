# Monetization Metrics Verification - Troubleshooting Guide

## Overview

The `verify_monetization_metrics.py` script validates monetization evidence for Guardrail 0. This document explains common issues and how the guards prevent them.

## File Structure

### Two JSONL Files (Different Schemas)

1. **`DevAge/monetization/_generated/experiment_results.jsonl`** (AGGREGATED)
   - **Schema:** Aggregated results with `samples.contacted`, `metrics.revenue_total`
   - **Used by:** Scientific Pruner, `verify_monetization_metrics.py`
   - **Format:**
     ```json
     {
       "experiment_id": "...",
       "samples": {"contacted": 20, "responded": 0, "calls": 0, "deals": 0},
       "metrics": {"revenue_total": 0.0},
       "ts": "2025-11-20T11:25:13.400542+00:00"
     }
     ```

2. **`DevAge/monetization/logs/mergeproof_experiments.jsonl`** (RAW EVENTS)
   - **Schema:** Raw monetization events with `event_type`, `event_id`
   - **Used by:** Event logging, telemetry
   - **Format:**
     ```json
     {
       "event_type": "monetization.offer_shown",
       "event_id": "...",
       "experiment_id": "...",
       "user_id": "...",
       "ts": "2025-11-20T11:35:10.169448Z"
     }
     ```

## Guards & Defenses

### Guard 1: Multi-Path Resolution

**Problem:** Script fails if file is in different location due to workspace structure.

**Solution:** Checks multiple paths in priority order:
1. `DevAge/monetization/_generated/experiment_results.jsonl` (primary)
2. `monetization/_generated/experiment_results.jsonl` (fallback)
3. `DevAge/monetization/logs/mergeproof_experiments.jsonl` (raw events)
4. `monetization/logs/mergeproof_experiments.jsonl` (fallback)

**How to verify:**
```bash
python3 scripts/verify_monetization_metrics.py --verbose
# Look for "[INFO] Using JSONL path: ..."
```

### Guard 2: Schema Detection

**Problem:** Script expects aggregated results but receives raw events (or vice versa).

**Solution:** Automatically detects schema and converts if needed:
- Detects `SCHEMA_RAW_EVENT` (has `event_type`, `event_id`)
- Detects `SCHEMA_AGGREGATED` (has `samples.contacted`)
- Converts raw events to aggregated format if needed

**How to verify:**
```bash
python3 scripts/verify_monetization_metrics.py --verbose
# Look for "[INFO] Detected schema: ..."
```

### Guard 3: Repository Root Detection

**Problem:** Script can't find repo root due to different workspace structures.

**Solution:** Multiple detection strategies:
1. `DEVAGE_ROOT` environment variable (explicit override)
2. Look for markers: `DevAge/`, `.git/`, `scripts/`
3. Walk up directory tree (max 6 levels)

**How to verify:**
```bash
python3 scripts/verify_monetization_metrics.py --verbose
# Look for "[INFO] Repository root: ..."
```

### Guard 4: Graceful Degradation

**Problem:** Script fails hard when evidence is missing, blocking CI.

**Solution:** `--allow-empty` flag treats missing evidence as warning:
```bash
python3 scripts/verify_monetization_metrics.py --allow-empty
# Returns 0 (success) with warning instead of failure
```

### Guard 5: Evidence Verification

**Problem:** False claims about evidence counts without verification.

**Solution:** Script outputs verified counts:
```
[OK ] Monetization evidence validated.
   Recent entries: 33/33 (last 72h)
   Unique experiments: 4
   Total leads contacted: 99
   Total revenue: $397.00
```

**How to use:** Always run script and use its output, don't claim counts without verification.

## Common Issues & Solutions

### Issue 1: "No monetization JSONL files found"

**Symptoms:**
```
[LOSS] No monetization JSONL files found. Checked paths relative to: ...
```

**Causes:**
- Wrong repository root detection
- Files in different location
- Workspace structure mismatch

**Solutions:**
1. Set `DEVAGE_ROOT` environment variable:
   ```bash
   export DEVAGE_ROOT=/path/to/repo
   python3 scripts/verify_monetization_metrics.py
   ```
2. Check file locations:
   ```bash
   find . -name "experiment_results.jsonl" -o -name "mergeproof_experiments.jsonl"
   ```
3. Use `--verbose` to see searched paths:
   ```bash
   python3 scripts/verify_monetization_metrics.py --verbose
   ```

### Issue 2: "All entries invalid (missing required fields)"

**Symptoms:**
```
[LOSS] All entries invalid (missing required fields or contacted <= 0).
```

**Causes:**
- Looking at raw events file instead of aggregated results
- Schema mismatch
- Missing `samples.contacted` field

**Solutions:**
1. Script should auto-detect and convert, but verify:
   ```bash
   python3 scripts/verify_monetization_metrics.py --verbose
   # Check "[INFO] Detected schema: ..."
   ```
2. If schema is wrong, check file:
   ```bash
   head -n 1 DevAge/monetization/_generated/experiment_results.jsonl | jq '.'
   ```
3. Ensure aggregated results are being written (not just raw events)

### Issue 3: "No entries within last 72 hours"

**Symptoms:**
```
[LOSS] No monetization entries within last 72 hours.
```

**Causes:**
- Stale data
- Timestamp format issues
- Wrong timezone

**Solutions:**
1. Check timestamps:
   ```bash
   tail -n 1 DevAge/monetization/_generated/experiment_results.jsonl | jq '.ts'
   ```
2. Adjust `--recent-hours` if needed:
   ```bash
   python3 scripts/verify_monetization_metrics.py --recent-hours 168  # 1 week
   ```
3. Use `--allow-empty` for non-blocking warnings:
   ```bash
   python3 scripts/verify_monetization_metrics.py --allow-empty
   ```

## CI Integration

### Guardrail 0 Step

```yaml
- name: 💰 Guardrail 0 - Monetization Evidence
  run: |
    python3 scripts/verify_monetization_metrics.py || {
      echo "❌ Monetization evidence validation failed"
      exit 1
    }
```

### Non-Blocking (Warning Only)

```yaml
- name: 💰 Guardrail 0 - Monetization Evidence (Warning)
  run: |
    python3 scripts/verify_monetization_metrics.py --allow-empty || {
      echo "⚠️  Monetization evidence missing or stale (non-blocking)"
    }
```

## Verification Checklist

Before making claims about monetization evidence:

- [ ] Run `python3 scripts/verify_monetization_metrics.py --verbose`
- [ ] Verify repository root is correct
- [ ] Verify JSONL path is correct
- [ ] Verify schema is detected correctly
- [ ] Copy exact output (counts, experiments, revenue)
- [ ] Don't claim counts without running script
- [ ] Don't claim "operational" without verification

## Prevention Rules

1. **Never claim file exists without checking:**
   ```bash
   test -f path && echo "EXISTS" || echo "MISSING"
   ```

2. **Never claim script works without running:**
   ```bash
   python3 scripts/verify_monetization_metrics.py --help
   ```

3. **Never claim statistics without verification:**
   ```bash
   python3 scripts/verify_monetization_metrics.py
   # Use exact output
   ```

4. **Always include evidence in claims:**
   - Command executed
   - Output received
   - Verification method

## Related Files

- `scripts/verify_monetization_metrics.py` - Main verification script
- `scripts/scientific_pruner.py` - Uses aggregated results
- `DevAge/monetization/_generated/experiment_results.jsonl` - Aggregated results
- `DevAge/monetization/logs/mergeproof_experiments.jsonl` - Raw events

