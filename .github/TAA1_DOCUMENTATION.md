# TAA1 Deep Review System - Documentation

## Overview

The **TAA1 (Triple Agent Assessment)** system provides autonomous deep review of the AiCan message bus and scientific notebook infrastructure. It executes three specialized subagents (Scientist, Statistician, Code) to analyze system state, validate scientific rigor, and produce actionable recommendations.

## Architecture

### Components

1. **GitHub Actions Workflow** (`.github/workflows/taa1-review-scheduled.yml`)
   - Scheduled execution (daily by default, configurable)
   - Manual trigger with configuration options
   - Artifact management and audit trail

2. **Python Review Script** (`.github/scripts/taa1_review.py`)
   - Message bus reader (local file + GitHub API fallback)
   - Three TAA1 subagent adapters
   - Evidence notebook generator
   - Archive creator and uploader
   - GitHub integration (issues/PRs)

3. **Subagents**
   - **Scientist**: Experimental design, H0M compliance, statistical validation
   - **Statistician**: Data quality, message patterns, temporal analysis
   - **Code**: Error detection, security signals, system health

### Safety Features

- **Safe-by-default**: Dry-run mode prevents external changes
- **Least privilege**: Minimal GitHub permissions (contents: read, issues: write, pull-requests: write)
- **Explicit confirmation**: Destructive operations require run_mode=execute
- **Audit trail**: 90-day retention of all workflow artifacts

## Execution Modes

### Dry-Run (Default)

Safe mode for testing and validation. No external changes made.

```yaml
run_mode: dry-run
drive_upload: false
```

**What happens:**
- ✅ Reads message bus
- ✅ Executes all three agents
- ✅ Generates notebooks and reports
- ✅ Creates ZIP archive
- ❌ No Drive upload
- ❌ No GitHub issues/PRs
- ✅ Uploads artifacts to GitHub Actions

**Use cases:**
- Testing TAA1 system
- Validating changes
- Training new team members

### Preview

Generates full reports without uploads or external changes.

```yaml
run_mode: preview
drive_upload: false
```

**What happens:**
- ✅ Full analysis and reporting
- ✅ Complete notebooks
- ✅ ZIP archive created
- ❌ No Drive upload
- ❌ No GitHub issues/PRs
- ✅ Artifacts available for review

**Use cases:**
- Review findings before taking action
- Generate reports for manual distribution
- Periodic health checks

### Execute

Full automation with all integrations enabled.

```yaml
run_mode: execute
drive_upload: true  # Optional
```

**What happens:**
- ✅ Complete analysis
- ✅ Drive upload (if drive_upload=true and credentials configured)
- ✅ GitHub issue creation (if critical findings detected)
- ✅ Full audit trail

**Use cases:**
- Production scheduled reviews
- Automated compliance checks
- Continuous monitoring

## Usage

### Manual Execution

Trigger via GitHub Actions UI:

1. Go to **Actions** → **TAA1 Deep Review - Scheduled**
2. Click **Run workflow**
3. Select options:
   - **run_mode**: `dry-run`, `preview`, or `execute`
   - **drive_upload**: `true` or `false`
   - **bus_lines**: Number of message bus lines to analyze (default: 100)
4. Click **Run workflow**

### Scheduled Execution

Default: Daily at 00:00 UTC

Edit `.github/workflows/taa1-review-scheduled.yml` to change:

```yaml
schedule:
  - cron: "0 0 * * *"  # Daily at midnight UTC
  # Examples:
  # - cron: "0 */6 * * *"   # Every 6 hours
  # - cron: "0 0 * * 1"     # Weekly on Monday
  # - cron: "0 0 1 * *"     # Monthly on 1st
```

### Testing

Run the test workflow:

```bash
# Via GitHub Actions UI
Actions → TAA1 Test - Dry Run Validation → Run workflow

# Or automatically on PR
# (triggers when TAA1 files are modified)
```

## Configuration

### Environment Variables

Set in `.github/workflows/taa1-review-scheduled.yml`:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `BUS_PATH` | No | `DevAge/bus/message_bus.jsonl` | Path to message bus file |
| `RUN_MODE` | No | `dry-run` | Execution mode |
| `DRIVE_UPLOAD` | No | `false` | Enable Drive upload |
| `BUS_LINES` | No | `100` | Number of bus lines to analyze |

### Secrets

Configure in **Settings** → **Secrets and variables** → **Actions**:

| Secret | Required | Description |
|--------|----------|-------------|
| `GITHUB_TOKEN` | Auto | Automatically provided by GitHub Actions |
| `GDRIVE_SERVICE_ACCOUNT_JSON` | Optional | Google Drive service account credentials (JSON format) |

#### Setting up Google Drive Integration

1. **Create a Google Cloud Project**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing

2. **Enable Drive API**
   - Navigate to **APIs & Services** → **Library**
   - Search for "Google Drive API"
   - Click **Enable**

3. **Create Service Account**
   - Go to **APIs & Services** → **Credentials**
   - Click **Create Credentials** → **Service Account**
   - Name: `taa1-reviewer`
   - Role: **Editor** (or custom role with Drive write access)
   - Click **Create**

4. **Generate Key**
   - Select the service account
   - Go to **Keys** tab
   - Click **Add Key** → **Create new key**
   - Select **JSON**
   - Save the JSON file

5. **Add to GitHub Secrets**
   - Copy the entire JSON file content
   - In GitHub: **Settings** → **Secrets** → **New repository secret**
   - Name: `GDRIVE_SERVICE_ACCOUNT_JSON`
   - Value: Paste JSON content
   - Click **Add secret**

6. **Share Drive Folder** (Optional)
   - Create a folder in Google Drive
   - Share with service account email (found in JSON: `client_email`)
   - Grant **Editor** access
   - Copy folder ID from URL for targeted uploads

## Output Structure

### Artifacts

All outputs are stored in `.github/workflow-logs/` and uploaded as GitHub Actions artifacts:

```
.github/workflow-logs/
├── taa1_bus_slice_<timestamp>.jsonl       # Verbatim bus excerpt
├── taa1_notebook_scientist_<timestamp>.md  # Scientist findings
├── taa1_notebook_statistician_<timestamp>.md
├── taa1_notebook_code_<timestamp>.md
├── taa1_results_<timestamp>.json          # Combined results
├── taa1_summary_<timestamp>.md            # Executive summary
├── taa1_final_results_<timestamp>.json    # Final status
└── taa1_review_<timestamp>_<run_id>.zip   # Complete archive
```

### Archive Contents

ZIP archive includes:

- `results.json` - Combined agent results
- `notebook_scientist.md` - Scientist evidence notebook
- `notebook_statistician.md` - Statistician evidence notebook
- `notebook_code.md` - Code evidence notebook
- `metadata.json` - Run metadata

### Summary Report

Markdown summary includes:

- Run metadata (mode, repository, SHA)
- Findings count by severity
- Agent results overview
- Top findings per agent
- Next steps recommendations

## TAA1 Subagents

### Scientist Agent

**Focus:** Scientific rigor and experimental design

**Checks:**
- H0M (Hypothesis-Outcome-Measurement) compliance
- Statistical validation (p-values, effect sizes)
- Zero-Fake principle adherence
- Experimental methodology

**Severity levels:**
- **CRITICAL**: Fabricated metrics, invalid experiments
- **HIGH**: Missing statistical validation for major claims
- **MEDIUM**: Experiments without explicit hypotheses
- **LOW**: Minor statistical issues
- **INFO**: Observations and recommendations

### Statistician Agent

**Focus:** Data quality and statistical validity

**Checks:**
- Message frequency and distribution patterns
- Data completeness (missing fields)
- Timestamp format validation
- Temporal patterns and anomalies
- Outlier detection

**Severity levels:**
- **CRITICAL**: Data corruption, critical data loss
- **HIGH**: Widespread data quality issues
- **MEDIUM**: Missing required fields
- **LOW**: Format inconsistencies
- **INFO**: Distribution observations

### Code Agent

**Focus:** Code quality, security, and system health

**Checks:**
- Error rates and failure patterns
- Security-sensitive data exposure
- System health monitoring coverage
- Technical debt indicators

**Severity levels:**
- **CRITICAL**: Security leaks, credential exposure
- **HIGH**: High error rates, system instability
- **MEDIUM**: Recurring failures, missing monitoring
- **LOW**: Minor technical issues
- **INFO**: Health status observations

## Troubleshooting

### Common Issues

#### "Message bus file not found"

**Cause:** `BUS_PATH` environment variable points to non-existent file

**Solution:**
1. Verify file exists: `ls -lh DevAge/bus/message_bus.jsonl`
2. Check path in workflow configuration
3. Ensure checkout step includes full repository

#### "Google Drive libraries not available"

**Cause:** Required Python packages not installed

**Solution:**
Add to workflow dependency installation:

```yaml
pip install google-api-python-client>=2.100.0
pip install google-auth>=2.23.0
```

#### "Drive upload failed"

**Causes:**
- Missing `GDRIVE_SERVICE_ACCOUNT_JSON` secret
- Invalid JSON format
- Insufficient Drive permissions
- API not enabled

**Solutions:**
1. Verify secret is set correctly
2. Validate JSON format
3. Check service account has Drive access
4. Enable Google Drive API in Cloud Console

#### "GitHub issue creation failed"

**Causes:**
- Missing `GITHUB_TOKEN`
- Insufficient permissions
- Repository settings block issue creation

**Solutions:**
1. Verify `GITHUB_TOKEN` is available (auto-provided by Actions)
2. Check workflow permissions in YAML
3. Verify repository allows issue creation

### Debug Mode

Enable verbose output:

```yaml
- name: Run TAA1 Deep Review
  env:
    PYTHONUNBUFFERED: "1"  # Real-time output
    # ... other env vars
  run: |
    python -u .github/scripts/taa1_review.py
```

### Manual Local Testing

```bash
# Set environment variables
export BUS_PATH="DevAge/bus/message_bus.jsonl"
export RUN_MODE="dry-run"
export DRIVE_UPLOAD="false"
export BUS_LINES="20"
export GITHUB_REPOSITORY="owner/repo"
export GITHUB_RUN_ID="local-test"
export GITHUB_SHA=$(git rev-parse HEAD)

# Install dependencies
pip install requests

# Run script
python .github/scripts/taa1_review.py

# Check outputs
ls -lh .github/workflow-logs/
```

## Security Considerations

### Least Privilege

Workflow uses minimal permissions:

```yaml
permissions:
  contents: read          # Read repository files
  issues: write          # Create issues (optional)
  pull-requests: write   # Create PRs (optional)
```

### Secret Management

- **Never commit secrets** to repository
- Use GitHub Secrets for all credentials
- Rotate service account keys regularly
- Monitor Drive access logs

### Audit Trail

All executions are logged:
- GitHub Actions logs (permanent)
- Workflow artifacts (90-day retention)
- Drive uploads (if enabled)
- GitHub issues (if created)

## SOP Compliance

TAA1 follows **AiDP SOP v13**:

- ✅ **§2 Coordination**: Posts to message bus
- ✅ **§3 Agent Topology**: TAA subagents (Autonomous Layer)
- ✅ **§4 Quality Gates**: Zero-fake, H0M validation
- ✅ **§5 Boundaries**: Least privilege, safe-by-default
- ✅ **§6 Tools**: GitHub Actions, Python, Drive API
- ✅ **§7 Execution**: KASD → H0M → KIO workflow

## Development

### Adding New Checks

1. **Edit `taa1_review.py`**
2. **Modify relevant agent class** (Scientist, Statistician, or Code)
3. **Add analysis method** following existing patterns
4. **Test locally** before committing
5. **Run test workflow** to validate

Example:

```python
def _check_new_pattern(self, messages: List[Dict]):
    """Check for new pattern"""
    issues = []
    
    for msg in messages:
        # Analysis logic
        if condition:
            issues.append(msg)
    
    if len(issues) > threshold:
        self.findings.append({
            'severity': SEVERITY_MEDIUM,
            'title': 'New pattern detected',
            'type': 'pattern_analysis',
            'description': f'Found {len(issues)} instances',
            'recommendation': 'Action to take',
            'evidence': f'{len(issues)} messages'
        })
```

### Testing Changes

```bash
# Run test workflow
.github/workflows/taa1-test-dry-run.yml

# Or manually
python .github/scripts/taa1_review.py
```

### Contributing

1. Create feature branch: `git checkout -b feature/taa1-enhancement`
2. Make changes
3. Test locally
4. Run dry-run workflow
5. Open PR with description
6. Wait for review

## Roadmap

### Planned Enhancements

- [ ] Machine learning anomaly detection
- [ ] Historical trend analysis
- [ ] Predictive alerts
- [ ] Integration with Notion
- [ ] Slack/Discord notifications
- [ ] Custom agent plugins
- [ ] Real-time monitoring dashboard

## Support

### Questions

- Check this documentation first
- Review existing GitHub issues
- Ask in team chat
- Create new issue with `[TAA1]` prefix

### Bug Reports

Include:
- Run ID
- Run mode
- Error message
- Relevant logs
- Steps to reproduce

### Feature Requests

Use template:
- Problem statement
- Proposed solution
- Expected impact
- Priority level

## License

Part of AiCan 2.0 project. See repository LICENSE.

---

**Version:** 1.0.0  
**Last Updated:** 2025-10-28  
**SOP Version:** v13  
**Maintainers:** AiCan Team
