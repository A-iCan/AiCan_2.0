# GCP CI/CD Guardrail Setup Guide

## Overview

This guide explains the GCP-native CI/CD pipeline for AiCan 2.0, implementing the **Scientific Method Framework** as a zero-regression guardrail.

### What This Replaces

- ❌ **GitHub Actions** (currently disabled)
- ❌ **Vercel CI/CD** (failing with integration errors)
- ❌ **Fragmented workflow files** (`.github/workflows/*.yml`)

### What This Provides

- ✅ **PR Guardrail Trigger** - Validates all PRs before merge
- ✅ **Automated Testing** - Runs 193+ tests on every PR
- ✅ **Code Quality Checks** - Linting, type checking, security scanning
- ✅ **Build Verification** - Ensures Docker images build successfully
- ✅ **Automatic Deployment** - Deploys to Cloud Run on main branch merges

## Architecture

```
┌─────────────────┐
│   Developer     │
│  Creates PR     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Cloud Build PR Guardrail Trigger       │
│  (cloudbuild-pr.yaml)                   │
├─────────────────────────────────────────┤
│  Phase 1: Environment Setup             │
│  Phase 2: Dependency Installation       │
│  Phase 3: Code Quality                  │
│    • Ruff linting                       │
│    • MyPy type checking                 │
│    • Bandit security scan               │
│  Phase 4: Test Execution (CRITICAL)     │
│    • Smoke tests (fast feedback)        │
│    • Full test suite with coverage      │
│    • Minimum coverage: 60%              │
│  Phase 5: Build Verification            │
│    • Docker build test                  │
│  Phase 6: Report Results                │
└────────┬────────────────────────────────┘
         │
         │ ✅ All checks pass
         ▼
┌─────────────────┐
│   PR Approved   │
│  & Merged       │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Cloud Build Deployment Trigger         │
│  (cloudbuild.yaml)                      │
├─────────────────────────────────────────┤
│  • Build Docker image                   │
│  • Push to Container Registry           │
│  • Deploy to Cloud Run                  │
│  • Service available at production URL  │
└─────────────────────────────────────────┘
```

## Files Created

### 1. `cloudbuild-pr.yaml`
PR validation configuration that runs on every PR targeting `main`:
- **Purpose**: CI guardrail for quality assurance
- **Trigger**: Pull requests to main branch
- **Duration**: ~5-10 minutes
- **Blocking**: YES - PR cannot merge if this fails

### 2. `cloudbuild.yaml`
Production deployment configuration (already exists):
- **Purpose**: CD pipeline for Cloud Run deployment
- **Trigger**: Pushes to main branch
- **Duration**: ~10-15 minutes
- **Blocking**: NO - errors are reported but don't block

### 3. `scripts/setup-gcp-ci-guardrail.sh`
Automated setup script that creates Cloud Build triggers:
- Creates PR Guardrail Trigger
- Creates Deployment Trigger
- Handles both GitHub App and Cloud Source Repositories connections

## Prerequisites

Before running the setup script, ensure you have:

### 1. GCP Project Setup
```bash
# Your GCP project ID
export GCP_PROJECT_ID="your-project-id"
```

### 2. Service Account Credentials
```bash
# Base64-encoded service account key JSON
export GCP_ENCODED_KEY="base64-encoded-key-here"
```

**To create a service account:**
```bash
# 1. Create service account
gcloud iam service-accounts create claude-migration-agent \
    --display-name="Claude Migration Agent" \
    --project="$GCP_PROJECT_ID"

# 2. Grant necessary permissions
gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member="serviceAccount:claude-migration-agent@${GCP_PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/cloudbuild.builds.editor"

gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member="serviceAccount:claude-migration-agent@${GCP_PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/run.admin"

# 3. Create and download key
gcloud iam service-accounts keys create key.json \
    --iam-account="claude-migration-agent@${GCP_PROJECT_ID}.iam.gserviceaccount.com"

# 4. Encode key
export GCP_ENCODED_KEY=$(cat key.json | base64 -w 0)

# 5. Clean up local key file
rm key.json
```

### 3. GitHub Repository Connection

**Option A: GitHub App (Recommended)**
1. Go to [Cloud Build Triggers](https://console.cloud.google.com/cloud-build/triggers)
2. Click "Connect Repository"
3. Select "GitHub (Cloud Build GitHub App)"
4. Authenticate and select `A-iCan/AiCan_2.0`

**Option B: Cloud Source Repositories Mirror**
```bash
# Create mirror repository
gcloud source repos create aican-platform --project="$GCP_PROJECT_ID"

# Configure GitHub mirroring in Cloud Console
# Navigate to: Source Repositories > aican-platform > Settings > Mirroring
# Add GitHub repository: https://github.com/A-iCan/AiCan_2.0
```

### 4. Enable Required APIs
```bash
gcloud services enable cloudbuild.googleapis.com \
    cloudrun.googleapis.com \
    containerregistry.googleapis.com \
    sourcerepo.googleapis.com \
    --project="$GCP_PROJECT_ID"
```

## Installation

### Step 1: Set Environment Variables
```bash
export GCP_PROJECT_ID="your-actual-project-id"
export GCP_ENCODED_KEY="your-base64-encoded-service-account-key"
```

### Step 2: Run Setup Script
```bash
cd /home/user/AiCan_2.0
bash scripts/setup-gcp-ci-guardrail.sh
```

### Step 3: Verify Triggers
```bash
# List all triggers
gcloud builds triggers list --project="$GCP_PROJECT_ID"

# Expected output:
# - aican-pr-guardrail (PR trigger)
# - aican-deploy-main (branch trigger)
```

## Usage

### For Developers: Creating a PR

1. **Create feature branch:**
   ```bash
   git checkout -b feature/my-new-feature
   # Make changes
   git add .
   git commit -m "feat: add new feature"
   git push origin feature/my-new-feature
   ```

2. **Open Pull Request on GitHub**
   - Target branch: `main`
   - The PR Guardrail will automatically trigger

3. **Monitor Build Status**
   - Check status in PR (GitHub UI will show "Checks" tab)
   - View detailed logs: [Cloud Build History](https://console.cloud.google.com/cloud-build/builds)

4. **Address Failures (if any)**
   ```bash
   # Common fixes:

   # Linting issues
   ruff check . --fix

   # Type checking issues
   mypy aican/

   # Test failures
   pytest tests/ -v

   # Coverage issues
   pytest --cov=aican --cov-report=term-missing
   ```

5. **Merge PR**
   - Once all checks pass, PR can be merged
   - Deployment trigger will automatically deploy to Cloud Run

### For Agents: Automated Workflow

The `/bus` command integrates with this CI/CD pipeline:

```bash
# Example: Bus command creates PR with automatic guardrail validation
/bus "Implement feature X" --agents=CC1,CU1 --monitor
```

**Workflow:**
1. Agent creates feature branch
2. Agent commits changes
3. Agent creates PR via `gh pr create`
4. **CI Guardrail automatically triggers**
5. Agent monitors build status via Cloud Build API
6. If tests pass, agent requests approval for merge
7. Upon merge, deployment trigger runs

## Test Execution Details

### Smoke Tests (Fast Feedback)
```bash
pytest -m smoke -v
```
- **Duration**: ~30 seconds
- **Purpose**: Quick validation of critical paths
- **Marker**: `@pytest.mark.smoke`

### Full Test Suite
```bash
pytest --cov=aican --cov-report=term-missing
```
- **Duration**: ~3-5 minutes
- **Coverage Requirement**: ≥60%
- **Test Paths**: `aican/testing/`, `tests/`

### Test Categories
- **Unit Tests**: Test individual functions/classes
- **Integration Tests**: Test component interactions
- **Smoke Tests**: Test critical user journeys

## Monitoring & Debugging

### View Build Logs
```bash
# Get recent builds
gcloud builds list --limit=10 --project="$GCP_PROJECT_ID"

# View specific build log
gcloud builds log BUILD_ID --project="$GCP_PROJECT_ID"
```

### Common Issues

#### Issue: "Trigger not found"
**Solution**: Ensure repository is connected to Cloud Build
```bash
gcloud builds repositories list --project="$GCP_PROJECT_ID"
```

#### Issue: "Permission denied"
**Solution**: Grant Cloud Build service account necessary roles
```bash
PROJECT_NUMBER=$(gcloud projects describe "$GCP_PROJECT_ID" --format="value(projectNumber)")

gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" \
    --member="serviceAccount:${PROJECT_NUMBER}@cloudbuild.gserviceaccount.com" \
    --role="roles/run.admin"
```

#### Issue: "Tests failing in Cloud Build but passing locally"
**Solution**: Check for environment-specific dependencies
```bash
# Add missing dependencies to pyproject.toml [project.optional-dependencies.dev]
# Ensure cloudbuild-pr.yaml installs dev dependencies: pip3 install -e .[dev]
```

#### Issue: "Docker build timeout"
**Solution**: Increase timeout in cloudbuild-pr.yaml
```yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    timeout: 1200s  # Increase from default 600s
```

## Scientific Method Framework Compliance

This CI/CD setup implements the framework observed in your Jules Bot workflow:

| **Jules Bot Workflow** | **GCP Cloud Build Implementation** |
|------------------------|-------------------------------------|
| Auto-create PR | Agent uses `gh pr create` |
| Run 193 tests (101 engine + 92 API) | `pytest` execution in cloudbuild-pr.yaml |
| Coverage requirement | `--cov-fail-under=60` |
| Code quality checks | Ruff, MyPy, Bandit steps |
| Decision (KEEP/ITERATE/OMIT) | Pass/Fail status reported to PR |
| Block merge on failure | PR cannot merge if guardrail fails |

## Cost Estimation

**Cloud Build Pricing (us-central1):**
- First 120 build-minutes/day: **FREE**
- Additional build-minutes: **$0.003/minute**

**Typical PR Build:**
- Duration: ~10 minutes
- Machine type: E2_HIGHCPU_8
- Cost: **$0.03 per PR** (if over free tier)

**Monthly estimate for active development:**
- 50 PRs/month × 10 min = 500 minutes
- 500 - 120 (free tier) = 380 billable minutes
- **~$1.14/month** (minimal cost for significant quality improvement)

## Next Steps

1. **Run the setup script** to create triggers
2. **Create a test PR** to verify the guardrail works
3. **Update team documentation** with PR workflow
4. **Configure Slack/Discord notifications** (optional)
5. **Set up Cloud Build badge** for README

## Resources

- [Cloud Build Documentation](https://cloud.google.com/build/docs)
- [Cloud Run Documentation](https://cloud.google.com/run/docs)
- [GitHub Cloud Build Integration](https://cloud.google.com/build/docs/automating-builds/github/build-repos-from-github)
- [AiCan SOP v22.2.3](/.claude/commands/bus.md)

## Support

For issues or questions:
- **GitHub Issues**: [A-iCan/AiCan_2.0/issues](https://github.com/A-iCan/AiCan_2.0/issues)
- **Cloud Build Logs**: [Build History](https://console.cloud.google.com/cloud-build/builds)
- **SOP Reference**: `.claude/commands/bus.md` § 0.9 IFF Protocol
