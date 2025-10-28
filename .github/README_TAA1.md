# TAA1 (Triple Agent Assessment) System

## Overview

The **TAA1 Deep Review System** provides autonomous assessment of the AiCan message bus and scientific infrastructure through three specialized subagents.

## Quick Links

- 📚 **[Full Documentation](TAA1_DOCUMENTATION.md)** - Complete usage guide
- ⚡ **[Quick Reference](TAA1_QUICKREF.md)** - Cheat sheet
- 🔄 **[Main Workflow](.github/workflows/taa1-review-scheduled.yml)** - Scheduled review
- 🧪 **[Test Workflow](.github/workflows/taa1-test-dry-run.yml)** - Validation tests

## What is TAA1?

TAA1 performs deep analysis of the system through three independent agents:

### 🔬 Scientist Agent
Validates scientific rigor and experimental design:
- H0M (Hypothesis-Outcome-Measurement) compliance
- Statistical validation (p-values, effect sizes)
- Zero-Fake principle enforcement
- Experimental methodology review

### 📊 Statistician Agent  
Ensures data quality and validity:
- Message pattern analysis
- Data completeness checks
- Temporal distribution analysis
- Outlier and anomaly detection

### 💻 Code Agent
Monitors system health and security:
- Error rate tracking
- Security signal detection
- System health coverage
- Technical debt identification

## Usage

### Run a Review (Safe Mode)

```bash
# Via GitHub Actions UI:
# 1. Go to Actions → TAA1 Deep Review
# 2. Click "Run workflow"
# 3. Select "dry-run" mode
# 4. Click "Run workflow"
```

### Modes

| Mode | Safe? | Uploads | Issues | Use Case |
|------|-------|---------|--------|----------|
| `dry-run` | ✅ | ❌ | ❌ | Testing, training |
| `preview` | ✅ | ❌ | ❌ | Review findings first |
| `execute` | ⚠️ | ✅* | ✅** | Production automation |

\* If `drive_upload=true` and credentials configured  
\** Only for critical findings

## Outputs

All outputs are saved to `.github/workflow-logs/` and uploaded as artifacts:

- `taa1_bus_slice_*.jsonl` - Verbatim message bus excerpt
- `taa1_notebook_scientist_*.md` - Scientist findings
- `taa1_notebook_statistician_*.md` - Statistician findings  
- `taa1_notebook_code_*.md` - Code findings
- `taa1_summary_*.md` - Executive summary
- `taa1_review_*.zip` - Complete archive

## Security

✅ **Safe by default**: Dry-run mode prevents external changes  
✅ **Least privilege**: Minimal GitHub permissions  
✅ **Audit trail**: 90-day artifact retention  
✅ **No secrets in code**: All credentials via GitHub Secrets

## Configuration

### Required Secrets (for full execution)

Set in **Settings → Secrets and variables → Actions**:

- `GITHUB_TOKEN` - Auto-provided by GitHub Actions
- `GDRIVE_SERVICE_ACCOUNT_JSON` - Google Drive credentials (optional)

### Schedule

Default: Daily at 00:00 UTC

Edit `.github/workflows/taa1-review-scheduled.yml` to customize.

## Testing

Run the test workflow:

```bash
# Via GitHub Actions UI:
Actions → TAA1 Test - Dry Run Validation → Run workflow
```

Or locally:

```bash
export RUN_MODE="dry-run"
export BUS_PATH="DevAge/bus/message_bus.jsonl"
python .github/scripts/taa1_review.py
```

## Example Output

```
============================================================
TAA1 DEEP REVIEW - Triple Agent Assessment
============================================================

Run Mode: dry-run
Bus Lines: 100
Repository: teano-uTTu-9788/AiCan_2.0

[SCIENTIST] Starting analysis...
  ✓ Found 0 experiments, 0 hypotheses
  ✓ Generated 1 findings

[STATISTICIAN] Starting analysis...
  ✓ Analyzed 100 messages
  ✓ Generated 2 findings

[CODE] Starting analysis...
  ✓ Analyzed 100 messages
  ✓ Generated 2 findings (1 CRITICAL)

============================================================
Summary Report
============================================================

## Findings by Severity
- 🔴 CRITICAL: 1
- 🟠 HIGH: 1
- 🟡 MEDIUM: 2
- 🔵 LOW: 1
- ⚪ INFO: 2

✓ TAA1 review completed successfully
```

## Severity Levels

| Level | Action |
|-------|--------|
| 🔴 CRITICAL | Immediate attention required |
| 🟠 HIGH | Address within 24h |
| 🟡 MEDIUM | Plan to fix |
| 🔵 LOW | Nice to have |
| ⚪ INFO | Informational |

## SOP Compliance

TAA1 follows **AiDP SOP v13**:

✅ Agent Coordination Pattern (§2)  
✅ TAA Subagent Topology (§3)  
✅ Quality Gates (§4): H0M, Zero-Fake  
✅ Least Privilege (§5)  
✅ Standard Tools (§6)  
✅ KASD → H0M → KIO Execution (§7)

## Support

- **Issues**: Tag with `[TAA1]`
- **Documentation**: See links above
- **Team Chat**: Ask in #taa1-support

## Files

```
.github/
├── workflows/
│   ├── taa1-review-scheduled.yml    # Main workflow
│   └── taa1-test-dry-run.yml        # Test workflow
├── scripts/
│   └── taa1_review.py               # Core logic (1300+ lines)
├── TAA1_DOCUMENTATION.md            # Full docs
├── TAA1_QUICKREF.md                 # Quick reference
└── README_TAA1.md                   # This file
```

## Version

**Version:** 1.0.0  
**SOP:** v13  
**Last Updated:** 2025-10-28  
**Status:** ✅ Production Ready

---

For detailed instructions, see [TAA1_DOCUMENTATION.md](TAA1_DOCUMENTATION.md)
