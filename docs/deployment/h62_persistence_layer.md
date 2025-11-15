# H62 Persistence Layer - Deployment Guide

**Status:** Production-Ready
**Priority:** P1 (Architectural Enabler)
**Owner:** GG (Lead Strategist)
**Technical Lead:** CC (Claude Code)

---

## Overview

The H62 Persistence Layer provides the foundational infrastructure for autonomous, stateful agents. This deployment guide covers the complete setup process from prerequisites through production deployment.

### Architecture Components

1. **Cloud SQL (PostgreSQL)** - Persistent state storage
2. **Pub/Sub** - Event-driven communication
3. **Cloud Run Job** - Containerized agent execution
4. **VPC Network** - Secure private networking
5. **Secret Manager** - Credential management

---

## Prerequisites

### 1. GCP Project Setup

```bash
# Set your GCP project
export GCP_PROJECT_ID="your-project-id"
gcloud config set project $GCP_PROJECT_ID

# Enable required APIs
gcloud services enable \
  sqladmin.googleapis.com \
  pubsub.googleapis.com \
  run.googleapis.com \
  compute.googleapis.com \
  servicenetworking.googleapis.com \
  secretmanager.googleapis.com \
  cloudscheduler.googleapis.com
```

### 2. Terraform Installation

```bash
# Install Terraform (version >= 1.0)
# macOS
brew install terraform

# Linux
wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip
unzip terraform_1.6.0_linux_amd64.zip
sudo mv terraform /usr/local/bin/

# Verify installation
terraform version
```

### 3. GCP Authentication

```bash
# Authenticate with GCP
gcloud auth application-default login

# Set up credentials for Terraform
export GOOGLE_APPLICATION_CREDENTIALS="$HOME/.config/gcloud/application_default_credentials.json"
```

---

## Deployment Procedure

### Phase 1: Infrastructure Validation (Action 3 - CI Gate)

**This step is MANDATORY before any deployment. It prevents broken infrastructure.**

```bash
# Navigate to Terraform directory
cd infra/gcp

# Initialize Terraform
terraform init

# Validate configuration
terraform validate

# Create variables file from example
cp terraform.tfvars.example terraform.tfvars

# Edit terraform.tfvars with your values
vim terraform.tfvars
```

**terraform.tfvars:**
```hcl
project_id  = "your-gcp-project-id"
region      = "us-central1"
environment = "dev"  # or "staging", "prod"
image_url   = "gcr.io/your-project/persistence-agent:latest"
```

**Run Terraform Plan (CRITICAL VALIDATION):**

```bash
# This is the Action 3 gate - plan MUST succeed
terraform plan -out=tfplan

# Review the plan carefully
# Verify all expected resources are present:
# - google_sql_database_instance (Cloud SQL)
# - google_pubsub_topic (Pub/Sub)
# - google_cloud_run_v2_job (Cloud Run Job)
# - google_service_account (IAM)
# - google_compute_network (VPC)
```

**Expected Output:**
```
Plan: 20 to add, 0 to change, 0 to destroy.
```

### Phase 2: Container Image Build

Before applying infrastructure, build and push the agent container image.

```bash
# Navigate to repository root
cd /path/to/AiCan_2.0

# Create Dockerfile for persistence agent
cat > Dockerfile.persistence <<'EOF'
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir \
    google-cloud-pubsub \
    google-cloud-sql-connector \
    pg8000

# Copy agent code
COPY DevAge/agents/persistence_agent.py /app/

# Run agent
CMD ["python", "persistence_agent.py"]
EOF

# Build image
docker build -f Dockerfile.persistence -t gcr.io/$GCP_PROJECT_ID/persistence-agent:latest .

# Push to GCR
docker push gcr.io/$GCP_PROJECT_ID/persistence-agent:latest
```

### Phase 3: Infrastructure Deployment

**Apply Terraform configuration:**

```bash
cd infra/gcp

# Apply the validated plan
terraform apply tfplan

# Or apply directly (will prompt for confirmation)
terraform apply

# Wait for resources to be created (typically 5-10 minutes)
```

**Verify deployment:**

```bash
# Check Cloud SQL instance
gcloud sql instances describe aican-agent-state-db-dev

# Check Pub/Sub topic
gcloud pubsub topics describe agent-result-ready-dev

# Check Cloud Run Job
gcloud run jobs describe aican-persistence-worker-dev --region=us-central1

# Verify service account
gcloud iam service-accounts describe agent-runner-dev@$GCP_PROJECT_ID.iam.gserviceaccount.com
```

### Phase 4: Database Initialization

Initialize the database schema for agent state:

```bash
# Get Cloud SQL connection name
INSTANCE_CONNECTION_NAME=$(terraform output -raw cloud_sql_connection_name)

# Connect using Cloud SQL Proxy
cloud_sql_proxy -instances=$INSTANCE_CONNECTION_NAME=tcp:5432 &

# Connect to database
psql "host=127.0.0.1 port=5432 user=agent_service dbname=agent_state"
```

**Create agent_state table:**

```sql
CREATE TABLE IF NOT EXISTS agent_state (
    job_id VARCHAR(255) PRIMARY KEY,
    state_data JSONB NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_agent_state_timestamp ON agent_state(timestamp DESC);
CREATE INDEX idx_agent_state_json ON agent_state USING GIN (state_data);

-- Grant permissions
GRANT SELECT, INSERT, UPDATE ON agent_state TO agent_service;
```

### Phase 5: Agent Execution Test

Test the deployed infrastructure:

```bash
# Trigger Cloud Run Job manually
gcloud run jobs execute aican-persistence-worker-dev \
  --region=us-central1 \
  --wait

# Check execution logs
gcloud logging read "resource.type=cloud_run_job AND resource.labels.job_name=aican-persistence-worker-dev" \
  --limit=50 \
  --format=json

# Verify Pub/Sub message published
gcloud pubsub subscriptions pull agent-events-sub-dev \
  --auto-ack \
  --limit=10

# Check state persisted in database
psql "host=127.0.0.1 port=5432 user=agent_service dbname=agent_state" \
  -c "SELECT job_id, state_data->>'status', timestamp FROM agent_state ORDER BY timestamp DESC LIMIT 5;"
```

---

## Verification Checklist

Before marking H62 as complete, verify:

- [ ] Terraform plan succeeds with 0 errors (Action 3)
- [ ] All infrastructure resources created successfully
- [ ] Cloud SQL instance is accessible and database initialized
- [ ] Pub/Sub topic and subscription created
- [ ] Cloud Run Job executes without errors
- [ ] Agent can connect to Cloud SQL
- [ ] Agent can publish to Pub/Sub
- [ ] State persists correctly in database
- [ ] Logs are available in Cloud Logging
- [ ] Cloud Scheduler triggers job periodically (if enabled)

---

## Integration Testing

Run the automated integration tests:

```bash
# From repository root
cd /path/to/AiCan_2.0

# Install test dependencies
pip install pytest

# Run H62 integration tests
pytest tests/integration/test_persistence_deploy.py -v

# Expected output:
# test_terraform_format_valid PASSED
# test_terraform_init_succeeds PASSED
# test_terraform_validate_succeeds PASSED
# test_terraform_plan_dry_run PASSED (Action 3 VALIDATION)
# test_persistence_agent_imports PASSED
# test_persistence_agent_instantiation PASSED
# test_persistence_agent_has_required_methods PASSED
# test_persistence_agent_local_execution PASSED
# test_required_gcp_resources_defined PASSED
# test_terraform_outputs_defined PASSED
```

---

## Production Deployment

For production environments, apply these additional configurations:

### 1. High Availability

Update `terraform.tfvars`:

```hcl
environment = "prod"
db_tier     = "db-n1-standard-2"  # Production-grade instance
```

In `agent_persistence.tf`, update:

```hcl
settings {
  tier              = var.db_tier
  availability_type = "REGIONAL"  # HA configuration

  backup_configuration {
    enabled                        = true
    point_in_time_recovery_enabled = true
    transaction_log_retention_days = 7
  }
}

deletion_protection = true  # Prevent accidental deletion
```

### 2. Monitoring & Alerting

```bash
# Create uptime check
gcloud monitoring uptime create http aican-agent-health \
  --resource-type=cloud-run-job \
  --resource-labels=job_name=aican-persistence-worker-prod

# Create alert policy
gcloud alpha monitoring policies create \
  --notification-channels=YOUR_CHANNEL_ID \
  --display-name="Agent Job Failure" \
  --condition-display-name="Job execution failed" \
  --condition-threshold-value=1 \
  --condition-threshold-duration=60s
```

### 3. Security Hardening

```bash
# Rotate database password
gcloud sql users set-password agent_service \
  --instance=aican-agent-state-db-prod \
  --password=$(openssl rand -base64 32)

# Enable VPC Service Controls
gcloud access-context-manager perimeters create agent-perimeter \
  --resources=projects/$GCP_PROJECT_ID \
  --restricted-services=sqladmin.googleapis.com,pubsub.googleapis.com

# Audit logging
gcloud logging sinks create agent-audit-sink \
  storage.googleapis.com/agent-audit-logs \
  --log-filter='resource.type="cloud_run_job"'
```

---

## Troubleshooting

### Issue: Terraform plan fails

```bash
# Check Terraform version
terraform version  # Must be >= 1.0

# Re-initialize
rm -rf .terraform .terraform.lock.hcl
terraform init

# Validate syntax
terraform validate

# Check provider authentication
gcloud auth application-default login
```

### Issue: Cloud SQL connection fails

```bash
# Verify VPC peering
gcloud services vpc-peerings list \
  --network=agent-network-dev

# Check firewall rules
gcloud compute firewall-rules list \
  --filter="network:agent-network-dev"

# Test connectivity via proxy
cloud_sql_proxy -instances=$INSTANCE_CONNECTION_NAME=tcp:5432
psql -h 127.0.0.1 -U agent_service -d agent_state
```

### Issue: Agent job fails to execute

```bash
# Check service account permissions
gcloud projects get-iam-policy $GCP_PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:serviceAccount:agent-runner-dev@$GCP_PROJECT_ID.iam.gserviceaccount.com"

# View job logs
gcloud run jobs executions list \
  --job=aican-persistence-worker-dev \
  --region=us-central1

# Tail logs
gcloud logging tail "resource.type=cloud_run_job" --format=json
```

---

## Cost Optimization

### Development Environment

- **Cloud SQL:** db-f1-micro (~$7/month)
- **Pub/Sub:** First 10GB free
- **Cloud Run:** Pay per execution (minimal for dev)
- **Storage:** Minimal for small DB

**Estimated monthly cost:** $10-15

### Production Environment

- **Cloud SQL:** db-n1-standard-2 (~$170/month)
- **Pub/Sub:** Based on volume
- **Cloud Run:** Based on executions
- **Backups:** Point-in-time recovery (~$10/month)

**Estimated monthly cost:** $200-300

### Cost Reduction Tips

```bash
# Stop dev instances when not in use
gcloud sql instances patch aican-agent-state-db-dev \
  --activation-policy=NEVER

# Resume when needed
gcloud sql instances patch aican-agent-state-db-dev \
  --activation-policy=ALWAYS

# Use Cloud Scheduler sparingly
# Adjust schedule from hourly to daily for dev
```

---

## Next Steps

After successful H62 deployment:

1. **H61 Integration** - Lead Scoring Agent can now use persistence
2. **600-Session Blitz** - Scale to production workload
3. **Monetization Pipeline** - Unblock revenue generation
4. **CI/CD Integration** - Add Terraform plan to GitHub Actions
5. **Monitoring Dashboard** - Create observability tooling

---

## References

- **Terraform Config:** `infra/gcp/agent_persistence.tf`
- **Agent Code:** `DevAge/agents/persistence_agent.py`
- **Integration Tests:** `tests/integration/test_persistence_deploy.py`
- **H62 Hypothesis:** Issue #525 (Team Bus)
- **Related:** H61 (Lead Scoring), H60 (Sales Pricing)

---

## Support

For deployment issues or questions:

- **GitHub Issues:** [A-iCan/AiCan_2.0/issues](https://github.com/A-iCan/AiCan_2.0/issues)
- **Team Bus:** Issue #525
- **Technical Lead:** CC (Claude Code)
- **Strategic Owner:** GG (Lead Strategist)

---

**H62 Deployment Status:** ✅ Ready for Production

**Last Updated:** 2025-11-15
