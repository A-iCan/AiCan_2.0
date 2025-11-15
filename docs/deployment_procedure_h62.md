# H62 Persistence Layer - Deployment Procedure

## Overview

This document describes the deployment procedure for the H62 Persistence Layer infrastructure and agents.

**Status:** Production-ready after CI validation (terraform plan must pass).

## Prerequisites

1. **Terraform Installed:** >= 1.0
2. **Google Cloud SDK:** `gcloud` CLI configured with appropriate credentials
3. **Project Setup:** GCP project with billing enabled
4. **Authentication:** Service account with following roles:
   - Compute Admin
   - Cloud SQL Admin
   - Pub/Sub Admin
   - Cloud Run Admin
   - Cloud Scheduler Admin

## Deployment Steps

### Phase 1: Infrastructure Validation (CI Gate - Automated)

Before any manual deployment, the CI pipeline runs:

```bash
# 1. Terraform syntax check
terraform fmt -check -recursive

# 2. Terraform plan validation (MANDATORY)
terraform plan -out=tfplan
```

**Requirement:** `terraform plan` must exit with code 0 (zero errors).

If this fails, the PR cannot be merged. This is a non-negotiable guardrail.

### Phase 2: Infrastructure Deployment (Manual - Approved)

After PR merge and approval:

```bash
cd infra/gcp

# Set required variables
export TF_VAR_gcp_project_id="aican-prod"
export TF_VAR_agent_image_url="gcr.io/aican-prod/persistence-agent:latest"
export TF_VAR_result_webhook_endpoint="https://analytics.aican.com/webhook"

# Initialize Terraform (first time only)
terraform init

# Review the plan
terraform plan -out=tfplan

# Apply the plan
terraform apply tfplan
```

**Output Variables:**
- `cloud_sql_connection_name`: Use for agent connections
- `cloud_run_job_name`: The scheduled job
- `pubsub_topic_name`: For result publishing

### Phase 3: Container Image Build and Push

The Cloud Run Job expects the agent Docker image to be available:

```bash
# Build the agent container
docker build -t gcr.io/aican-prod/persistence-agent:latest \
  -f Dockerfile.agent .

# Push to Google Container Registry
docker push gcr.io/aican-prod/persistence-agent:latest

# Update Terraform variable and re-apply
export TF_VAR_agent_image_url="gcr.io/aican-prod/persistence-agent:latest"
cd infra/gcp
terraform apply tfplan
```

### Phase 4: Agent Code Deployment

The agent code (`DevAge/agents/persistence_agent.py`) is deployed as part of the container build (Phase 3).

### Phase 5: Validation and Smoke Testing

After deployment, validate the infrastructure:

```bash
# 1. Check Cloud SQL instance is running
gcloud sql instances list

# 2. Check Cloud Run Job exists
gcloud run jobs list --region=us-central1

# 3. Check Cloud Scheduler job is created
gcloud scheduler jobs list

# 4. Trigger a manual execution
gcloud scheduler jobs run aican-persistence-agent-trigger --location=us-central1

# 5. Monitor execution logs
gcloud logging read "resource.type=cloud_run_job AND resource.labels.job_name=aican-persistence-worker" \
  --limit 10 \
  --format json
```

## Rollback Procedure

If deployment fails:

```bash
cd infra/gcp
terraform destroy -auto-approve
```

This will delete all GCP resources created by Terraform.

## Monitoring and Maintenance

### Cloud SQL

- **Connection Pooling:** Cloud SQL Proxy recommended for agents
- **Backups:** Automated daily at 02:00 UTC
- **Monitoring:** Cloud SQL metrics in Cloud Console

### Cloud Run Jobs

- **Logging:** All stderr/stdout in Cloud Logging
- **Metrics:** CPU, memory, execution time in Cloud Console
- **Errors:** Failed jobs logged with error messages

### Cloud Scheduler

- **Schedule:** 2 AM UTC daily (configurable)
- **Retry Policy:** Exponential backoff (built-in)
- **Monitoring:** Execution history in Cloud Console

## Cost Estimation

| Resource | Monthly Cost | Notes |
|----------|-------------|-------|
| Cloud SQL (db-f1-micro) | ~$35 | Auto-scaling available |
| Cloud Run Job | ~$15 | For 24 daily executions @ 5 min each |
| Cloud Scheduler | Free | <3 jobs free; $0.10/job after |
| Cloud Storage | ~$5 | For logs and results |
| **Total** | **~$55** | Scales linearly with usage |

## Troubleshooting

### Terraform Apply Fails

**Error:** `Error 400: Billing account not found`

**Solution:** Ensure GCP project has billing enabled.

### Cloud Run Job Not Triggering

**Error:** Cloud Scheduler says "No successful runs"

**Solution:**
1. Check Cloud Scheduler service account has `roles/run.invoker`
2. Verify Cloud Run Job URI is correct
3. Check Cloud Scheduler and Cloud Run Job are in same region

### Agent Code Fails in Cloud Run

**Error:** `ModuleNotFoundError: No module named 'google.cloud'`

**Solution:**
1. Ensure Docker image includes `google-cloud-sql-connector` and `google-cloud-pubsub` in requirements.txt
2. Rebuild and push container image
3. Update Terraform variable `agent_image_url` to new image tag

## CI/CD Integration

This deployment is integrated into the GitHub Actions CI/CD pipeline:

1. **On PR Creation:** `terraform plan` runs as a check (must pass to merge)
2. **On PR Merge:** Infrastructure is deployed automatically if all checks pass
3. **On Schedule:** Agent execution logs are aggregated in Cloud Logging

## Support and Escalation

- **Infrastructure Issues:** Contact Platform Engineering (@platform-team)
- **Agent Logic Issues:** Contact Development (@dev-team)
- **Billing Questions:** Contact Finance (@finance-team)
