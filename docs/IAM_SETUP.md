# IAM Setup Guide - Max Capability with Guardrails

**SOP v25.1 Compliant**  
**Framework:** NNP, F2S2, H0M

## Overview

This guide sets up Google Cloud IAM with max capability and guardrails. Service accounts are split by job (deploy, runtime, gateway, schedulers) with least privilege. Uses Workload Identity Federation (WIF) to eliminate token prompts.

## Principles

- **Split service accounts by job** - Deploy vs runtime vs gateway (least privilege)
- **Avoid long-lived keys** - Use WIF from GitHub/CI (no prompts)
- **Use Secret Manager** - API keys injected at runtime, not in images
- **Attribute conditions** - Lock WIF to specific org/repo/branch

## Service Accounts

### 1. ci-deployer@... (CI/CD Deployment)

**Purpose:** Used by GitHub Actions/Cursor pipelines via WIF to deploy Cloud Run services.

**Roles:**
- `roles/run.developer` - Deploy Cloud Run services
- `roles/iam.serviceAccountUser` on runtime SA - Permission to deploy "as" runtime SA
- `roles/artifactregistry.writer` - Push Docker images

**WIF Configuration:**
- `roles/iam.workloadIdentityUser` on ci-deployer
- Attribute condition: `repository == "A-iCan/AiCan_2.0" AND ref == "refs/heads/main"`

**No keys** - Uses WIF (OIDC) only.

### 2. run-app@... (Cloud Run Runtime)

**Purpose:** Runtime identity for Cloud Run service. Minimal permissions.

**Roles:**
- `roles/secretmanager.secretAccessor` - Read AI Studio API key & other secrets
- `roles/logging.logWriter` - Write structured logs
- `roles/monitoring.metricWriter` - Write metrics

**Optional (add as needed):**
- `roles/pubsub.publisher` / `roles/pubsub.subscriber` - Pub/Sub access
- `roles/cloudtasks.enqueuer` - Cloud Tasks access
- `roles/storage.objectViewer` / `roles/storage.objectAdmin` - GCS access

**Secrets:** Mounted via Cloud Run `--update-secrets` (not env vars).

### 3. gateway-invoker@... (API Gateway)

**Purpose:** API Gateway service account to call Cloud Run.

**Roles:**
- `roles/run.invoker` on Cloud Run service

**Configuration:**
- Set in OpenAPI: `x-google-backend.authentication.service_account`
- Gateway sends ID token as this SA to backend

### 4. scheduler-bot@... (Cloud Scheduler)

**Purpose:** Cloud Scheduler service account for cron jobs.

**Roles:**
- `roles/run.invoker` on Cloud Run service (if hitting HTTP endpoint)
- OR `roles/pubsub.publisher` on topic (if publishing Pub/Sub)

### 5. workflows-ops@... (Optional - Workflows Orchestration)

**Purpose:** For multi-step orchestration (Jules fanout, batch EV sims).

**Roles:**
- `roles/workflows.invoker`
- `roles/run.invoker`
- `roles/secretmanager.secretAccessor`
- Specific Pub/Sub/Tasks roles as needed

**Keep narrow** - This SA becomes powerful quickly.

## Setup Steps

### Quick Setup (Automated)

```bash
# Set variables
export GCP_PROJECT_ID=your-project-id
export GCP_REGION=us-west1
export CLOUD_RUN_SERVICE_NAME=bsx-coach

# Run setup script
./scripts/setup-iam.sh
```

### Manual Setup

See `scripts/setup-iam.sh` for exact `gcloud` commands.

## WIF Attribute Conditions

**Critical:** Lock WIF to your GitHub org/repo/branch:

```bash
# Attribute condition example (CEL)
attribute.repository == "A-iCan/AiCan_2.0" && 
attribute.ref == "refs/heads/main"
```

This prevents other repos from minting tokens.

## Guardrails

### ✅ DO

- Use separate deploy vs runtime SAs
- Lock WIF with attribute conditions
- Use Secret Manager for API keys
- Set explicit service account on Cloud Run (not default compute SA)
- Grant minimal roles (least privilege)

### ❌ DON'T

- Give `Owner`/`Editor` to agents "for convenience"
- Keep JSON service-account keys on dev machines or CI
- Let Cloud Run use default compute SA in prod
- Skip attribute conditions on WIF

## Verification Checklist

Open IAM page and confirm:

1. ✅ `ci-deployer@...` exists with:
   - `roles/run.developer`
   - `roles/artifactregistry.writer`
   - `roles/iam.serviceAccountUser` on `run-app@...`
   - `roles/iam.workloadIdentityUser` (granted to GitHub OIDC principal)

2. ✅ WIF Pool configured:
   - Pool exists: `github-pool`
   - Provider exists: `github-provider`
   - Attribute condition: `repository == "A-iCan/AiCan_2.0"`

3. ✅ `run-app@...` has only:
   - `roles/secretmanager.secretAccessor`
   - `roles/logging.logWriter`
   - `roles/monitoring.metricWriter`
   - (Plus specific product roles as needed)

4. ✅ `gateway-invoker@...` has:
   - `roles/run.invoker` on Cloud Run service

5. ✅ `scheduler-bot@...` has:
   - `roles/run.invoker` on Cloud Run service (or Pub/Sub publisher)

6. ✅ Cloud Run service uses:
   - Explicit service account: `run-app@...` (not default compute SA)

## How This Stops Token Prompts

- **GitHub/Cursor CI:** Authenticate via OIDC WIF → no static key
- **App code:** Reads API keys from Secret Manager → no prompts
- **Gateway:** Uses its own SA to call Cloud Run → no user secrets in backend

## Related Documentation

- `docs/OIDC_SETUP.md` - WIF setup guide
- `docs/SECRET_MANAGER_SETUP.md` - Secret Manager guide
- `scripts/setup-iam.sh` - Automated IAM setup script
- Google Cloud: https://cloud.google.com/run/docs/deploying

---

**Last Updated:** 2025-11-09T09:00:00Z  
**Agent:** Cursor User 2  
**SOP Version:** v25.1

