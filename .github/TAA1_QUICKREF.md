# TAA1 Quick Reference

## Quick Start

### Run TAA1 Review

**Via GitHub UI:**
1. Go to **Actions** → **TAA1 Deep Review - Scheduled**
2. Click **Run workflow**
3. Select mode: `dry-run` (safe), `preview`, or `execute`
4. Click **Run workflow**

**Via Command Line (local testing):**
```bash
export RUN_MODE="dry-run"
export BUS_LINES="50"
python .github/scripts/taa1_review.py
```

## Execution Modes

| Mode | Analysis | Reports | Drive Upload | GitHub Issues | Safe? |
|------|----------|---------|--------------|---------------|-------|
| `dry-run` | ✅ | ✅ | ❌ | ❌ | ✅ Yes |
| `preview` | ✅ | ✅ | ❌ | ❌ | ✅ Yes |
| `execute` | ✅ | ✅ | ✅* | ✅** | ⚠️ Use with care |

\* Requires `drive_upload=true` and credentials  
\** Only if critical findings detected

## TAA1 Agents

### 🔬 Scientist
- Experimental design
- H0M compliance
- Statistical validation
- Zero-fake principle

### 📊 Statistician
- Data quality
- Message patterns
- Temporal analysis
- Outlier detection

### 💻 Code
- Error detection
- Security checks
- System health
- Technical debt

## Severity Levels

| Level | Emoji | Priority | Action Required |
|-------|-------|----------|----------------|
| CRITICAL | 🔴 | P0 | Immediate action |
| HIGH | 🟠 | P1 | Address soon |
| MEDIUM | 🟡 | P2 | Plan to fix |
| LOW | 🔵 | P3 | Nice to have |
| INFO | ⚪ | - | Informational |

## Common Commands

### Test Locally
```bash
export RUN_MODE="dry-run"
export BUS_PATH="DevAge/bus/message_bus.jsonl"
export BUS_LINES="20"
python .github/scripts/taa1_review.py
```

### Check Outputs
```bash
ls -lh .github/workflow-logs/taa1_*
```

### View Summary
```bash
cat .github/workflow-logs/taa1_summary_*.md
```

### Extract Archive
```bash
unzip .github/workflow-logs/taa1_review_*.zip -d /tmp/taa1-review
```

## Configuration

### Schedule (Edit .github/workflows/taa1-review-scheduled.yml)
```yaml
schedule:
  - cron: "0 0 * * *"     # Daily at midnight
  # - cron: "0 */6 * * *"   # Every 6 hours
  # - cron: "0 0 * * 1"     # Weekly on Monday
```

### Bus Lines to Analyze
```yaml
env:
  BUS_LINES: "100"  # Increase for deeper analysis
```

## Outputs

**Location:** `.github/workflow-logs/`

| File | Description |
|------|-------------|
| `taa1_bus_slice_*.jsonl` | Verbatim bus excerpt |
| `taa1_notebook_scientist_*.md` | Scientist findings |
| `taa1_notebook_statistician_*.md` | Statistician findings |
| `taa1_notebook_code_*.md` | Code findings |
| `taa1_summary_*.md` | Executive summary |
| `taa1_review_*.zip` | Complete archive |

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Bus file not found" | Check `BUS_PATH` points to `DevAge/bus/message_bus.jsonl` |
| "Drive upload failed" | Verify `GDRIVE_SERVICE_ACCOUNT_JSON` secret is set |
| "No findings" | Normal if bus is healthy. Check longer time range. |
| Script fails | Check Python 3.11+, install `requests` package |

## Secrets Setup

**Required for Drive Upload:**

1. Create Google Cloud service account
2. Download JSON key
3. GitHub → Settings → Secrets → New secret
4. Name: `GDRIVE_SERVICE_ACCOUNT_JSON`
5. Value: Paste entire JSON content

## SOP Compliance

✅ Safe-by-default (dry-run)  
✅ Least privilege permissions  
✅ Audit trail (90-day retention)  
✅ H0M validation  
✅ Zero-fake principle  
✅ Agent coordination pattern

## Support

- **Documentation:** `.github/TAA1_DOCUMENTATION.md`
- **Issues:** Tag with `[TAA1]`
- **Test Workflow:** `.github/workflows/taa1-test-dry-run.yml`

---

**Version:** 1.0.0  
**SOP:** v13
