# Phase 0: Validate Subscription Tooling

## Overview

This workflow implements the **Phase 0 Validation Experiment** as specified in the adversarial analysis. It tests the hypothesis that Google subscription-covered command-line tools (`jules` and `gemini`) can be installed and authenticated in the GitHub Actions Ephemeral Sandbox environment.

## Purpose

The workflow addresses a critical P0 blocker identified in the system analysis:
- **P0 Blocker**: `jules` and `gemini` CLI tools are not installed/available
- **Impact**: The entire "Subscription-First Tool Router" architecture cannot function without these tools
- **Action**: Test if these tools CAN be installed before proceeding with cloud agent implementation

## Workflow Structure

### Triggers
1. **Manual dispatch** (`workflow_dispatch`): Enables rapid experimentation via GitHub Actions UI
2. **Automatic on push**: Runs when the workflow file itself is modified

### Steps

1. **Checkout Code**: Standard repository checkout using `actions/checkout@v4`
2. **Setup Python**: Installs Python 3.11 using `actions/setup-python@v5`
3. **Authenticate to Google Cloud**: 
   - Uses `google-github-actions/auth@v2`
   - Requires `GOOGLE_APPLICATION_CREDENTIALS_JSON` secret
4. **H1(Jules): Install Jules CLI**: Attempts to install the `jules` CLI tool
5. **H1(Jules): Validate Jules CLI**: Verifies installation with `jules --version`
6. **H1(Gemini): Install Gemini CLI**: Attempts to install via `gcloud components install gemini-cli`
7. **H1(Gemini): Validate Gemini CLI**: Verifies installation with `gemini --version`
8. **Report Validation Results**: Generates structured report with pass/fail status
9. **Final Gate**: Enforces zero-regression by failing if tools cannot be verified

## Prerequisites

### Required Secret

You **MUST** configure the following GitHub secret before running this workflow:

1. Navigate to: `Settings > Secrets and variables > Actions`
2. Create a new repository secret named: `GOOGLE_APPLICATION_CREDENTIALS_JSON`
3. Value: Your Google Cloud service account key in JSON format

### Service Account Requirements

The service account JSON must have:
- Permissions to authenticate with Google Cloud
- Access to install gcloud components
- Any additional permissions required by `jules` and `gemini` tools

## Running the Workflow

### Via GitHub UI

1. Go to the **Actions** tab in your repository
2. Select **"Phase 0: Validate Subscription Tooling"** from the workflow list
3. Click **"Run workflow"** button
4. Wait for results

### Expected Outcomes

#### Success Scenario
```
✅ H1(Jules): VERIFIED. 'jules' command-line interface is functional.
✅ H1(Gemini): VERIFIED. 'gemini' command-line interface is functional.
```
**Action**: Proceed with cloud agent implementation

#### Failure Scenario (Current Expected State)
```
❌ H1(Jules): REJECTED. 'jules' command-line interface failed to install or validate.
❌ H1(Gemini): REJECTED. 'gemini' command-line interface failed to install or validate.
::error::Phase 0 Validation FAILED. The 'Subscription-First Tool Router' architecture is NOT VIABLE with the current setup.
::error::DO NOT proceed with 'cloud agent' implementation until all tools are VERIFIED.
```
**Action**: DO NOT proceed. Address installation issues first.

## Alignment with SOP v13

This workflow follows the repository's Standard Operating Procedures:

### KASD Framework
- **Know**: Understand current tool availability state
- **Assess**: Evaluate installation feasibility in GitHub Actions
- **Strategize**: Test hypothesis before committing to architecture
- **Delegate**: Automated validation via CI/CD

### H0M (Hypothesis-Outcome-Measurement)
- **Hypothesis (H1)**: Google CLI tools CAN be installed in Ephemeral Sandbox
- **Null Hypothesis (H0)**: Tools CANNOT be installed (current state)
- **Measurement**: Binary pass/fail with version verification

### Zero Regression Principle
- Workflow uses `continue-on-error: true` to collect all results
- Final gate blocks progression if ANY tool fails
- No fabricated metrics (Zero-Fake principle)

## Integration with Existing Architecture

This workflow complements:
- `.github/workflows/agent-executor.yml`: The Ephemeral Sandbox pattern
- `.github/workflows/ave_autovalidation.yml`: Statistical gate pattern
- `.github/workflows/validation_engine.yml`: H0M validation framework

## Next Steps

1. **Configure Secret**: Add `GOOGLE_APPLICATION_CREDENTIALS_JSON` to repository secrets
2. **Run Workflow**: Execute manually to test hypothesis
3. **Analyze Results**: Review workflow logs for specific failure points
4. **Iterate**: 
   - If tools install successfully: Proceed with cloud agent implementation
   - If tools fail: Investigate installation methods or alternative approaches
5. **Document Findings**: Update system architecture based on validation results

## Troubleshooting

### Common Issues

**Issue**: Workflow fails at authentication step
- **Cause**: Missing or invalid `GOOGLE_APPLICATION_CREDENTIALS_JSON` secret
- **Fix**: Verify secret is properly configured and contains valid JSON

**Issue**: `jules` installation fails with "unknown command"
- **Cause**: Installation path for `jules` is not documented/available
- **Fix**: Research Google documentation for `jules` CLI installation method

**Issue**: `gemini` installation fails
- **Cause**: Component not available in gcloud or requires different installation
- **Fix**: Verify component name and installation method with Google Cloud docs

## References

- Problem Statement: Adversarial analysis of Agent Status Reports
- Issue Reference: #216 (BUS Protocol Loop)
- Related Coordination Pattern Protocols: CPP #41, #42, #45
- Workflow File: `.github/workflows/phase-0-validation.yml`
