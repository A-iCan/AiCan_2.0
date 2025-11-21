# Cloud Build Substitution Variables Guide

## Overview

This guide explains how to properly use substitution variables in Google Cloud Build configuration files to avoid the error:

```
generic::invalid_argument: invalid value for 'build.substitutions':
key in the template "VARIABLE_NAME" is not a valid built-in substitution
```

## Root Cause

Google Cloud Build pre-processes ALL `$VARIABLE` references in YAML files before executing build steps. It attempts to resolve them as **substitution variables**. If a variable is not defined in the `substitutions:` section or is not a built-in variable, the build fails.

## Valid Cloud Build Substitutions

### Built-in Substitutions

These are automatically available in all builds:

```yaml
$PROJECT_ID         # GCP project ID
$PROJECT_NUMBER     # GCP project number
$BUILD_ID           # Unique build identifier
$COMMIT_SHA         # Full git commit SHA
$SHORT_SHA          # Short git commit SHA (first 7 chars)
$REPO_NAME          # Repository name
$BRANCH_NAME        # Git branch name
$TAG_NAME           # Git tag name (if triggered by tag)
$REVISION_ID        # Git revision ID
$REPO_FULL_NAME     # Full repository name (org/repo)
$TRIGGER_NAME       # Cloud Build trigger name
```

Reference: https://cloud.google.com/build/docs/configuring-builds/substitute-variable-values

### Custom Substitutions

Define custom substitutions at the top of your `cloudbuild.yaml`:

```yaml
substitutions:
  _REGION: 'us-central1'
  _DEPLOY_TIMEOUT: '600s'
  _CUSTOM_VAR: 'value'
```

**Important:** Custom substitutions MUST start with `_` (underscore).

## The Problem: Bash Variables vs Substitutions

When you use bash scripts in build steps, bash variables conflict with Cloud Build substitutions:

### ❌ WRONG - Will cause build failure

```yaml
- name: 'gcr.io/cloud-builders/gcloud'
  entrypoint: 'bash'
  args:
    - '-c'
    - |
      # This fails because Cloud Build tries to resolve $SERVICE_URL
      # as a substitution variable before bash runs
      SERVICE_URL=$(gcloud run services describe my-service --format 'value(status.url)')
      curl $SERVICE_URL/health
```

**Error:**
```
generic::invalid_argument: invalid value for 'build.substitutions':
key in the template "SERVICE_URL" is not a valid built-in substitution
```

### ✅ CORRECT - Escape bash variables with $$

```yaml
- name: 'gcr.io/cloud-builders/gcloud'
  entrypoint: 'bash'
  args:
    - '-c'
    - |
      # Use $$ to escape the variable
      # Cloud Build converts $$ → $ before passing to bash
      SERVICE_URL=$(gcloud run services describe my-service --format 'value(status.url)')
      curl $$SERVICE_URL/health

      # Also escape loop variables and exit codes
      for i in {1..5}; do
        echo "Attempt $$i"
        EXIT_CODE=$$?
        if [ $$EXIT_CODE -eq 0 ]; then
          echo "Success"
        fi
      done
```

## Escaping Rules

| Context | Use | Example |
|---------|-----|---------|
| Cloud Build substitution (built-in) | Single `$` | `$PROJECT_ID` |
| Cloud Build substitution (custom) | Single `$` | `$_REGION` |
| Bash variable in build step | Double `$$` | `$$MY_VAR` |
| Bash special variables (`$?`, `$i`) | Double `$$` | `$$?`, `$$i` |

## Complete Example

```yaml
substitutions:
  _REGION: 'us-central1'
  _SERVICE_NAME: 'my-service'

steps:
  - name: 'gcr.io/cloud-builders/gcloud'
    entrypoint: 'bash'
    args:
      - '-c'
      - |
        # ✅ Cloud Build substitution (single $)
        echo "Deploying to region: ${_REGION}"
        echo "Service: ${_SERVICE_NAME}"
        echo "Project: $PROJECT_ID"

        # ✅ Bash variables (double $$)
        SERVICE_URL=$(gcloud run services describe ${_SERVICE_NAME} \
          --region ${_REGION} \
          --format 'value(status.url)')

        echo "Testing: $$SERVICE_URL"

        # ✅ Bash loop and conditionals
        for i in {1..3}; do
          HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" $$SERVICE_URL/health)
          if [ "$$HTTP_CODE" == "200" ]; then
            echo "✅ Health check passed (attempt $$i)"
            exit 0
          fi
          sleep 5
        done

        echo "❌ Health check failed"
        exit 1
```

## Validation

Use the provided validation script to catch these issues before pushing:

```bash
./scripts/validate-cloudbuild.sh
```

This script:
- Scans all `cloudbuild*.yaml` files
- Identifies unescaped bash variables
- Reports errors before they reach Cloud Build
- Runs automatically in CI/CD via GitHub Actions

## Prevention Checklist

Before committing `cloudbuild.yaml` changes:

- [ ] Run `./scripts/validate-cloudbuild.sh`
- [ ] Verify all Cloud Build substitutions are in `substitutions:` section or are built-ins
- [ ] Verify all bash variables use `$$` escaping
- [ ] Test locally with `gcloud builds submit` (if possible)
- [ ] Review error messages for "invalid substitution" warnings

## Historical Context

**Date:** 2025-11-16
**Issue:** Build failure on main branch with error about `ORCH_URL` not being a valid substitution
**Root Cause:** Bash variable `$ORCH_URL` was not escaped, causing Cloud Build to interpret it as a missing substitution variable
**Resolution:** Changed `$ORCH_URL` → `$$ORCH_URL` and added validation tooling

## References

- [Cloud Build Substitutions Documentation](https://cloud.google.com/build/docs/configuring-builds/substitute-variable-values)
- [Cloud Build Configuration Schema](https://cloud.google.com/build/docs/build-config-file-schema)
- [Bash in Cloud Build Best Practices](https://cloud.google.com/build/docs/building/build-python)

## Related Files

- `/scripts/validate-cloudbuild.sh` - Validation script
- `/.github/workflows/validate-cloudbuild.yml` - CI/CD validation
- `/cloudbuild.yaml` - Main build configuration
- `/cloudbuild-pr.yaml` - PR build configuration
