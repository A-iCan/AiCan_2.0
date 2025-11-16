# H62 Persistence Layer - Infrastructure as Code

## Overview

Production-grade Terraform infrastructure for autonomous, persistent agents. This implements the H62 Blueprint architecture with industry best practices from Google Cloud, Salesforce Agentforce, and leading tech companies.

## Architecture

```
Cloud Scheduler (cron trigger)
    ↓
Pub/Sub Topic (decoupled eventing)
    ↓
Cloud Run Service (stateless compute)
    ↓
Cloud SQL PostgreSQL (persistent state)
    ↓
Cloud Storage (artifacts & logs)
```

## Key Features

- **IAM Authentication**: No passwords, service account-based access
- **Private Networking**: VPC peering, no public IPs
- **High Availability**: Automated backups, PITR, regional deployment
- **Event-Driven**: Decoupled via Pub/Sub with dead letter queues
- **Security**: SSL required, encrypted at rest, least privilege IAM
- **Observability**: Structured logging, metrics, monitoring

## Prerequisites

1. GCP Project with billing enabled
2. Terraform >= 1.6
3. gcloud CLI authenticated
4. Required APIs enabled:
   - Cloud SQL Admin API
   - Cloud Run API
   - Cloud Scheduler API
   - Pub/Sub API
   - VPC Access API
   - Service Networking API

## Setup

### 1. Enable Required APIs

```bash
gcloud services enable \
  sqladmin.googleapis.com \
  run.googleapis.com \
  cloudscheduler.googleapis.com \
  pubsub.googleapis.com \
  vpcaccess.googleapis.com \
  servicenetworking.googleapis.com \
  --project=YOUR_PROJECT_ID
```

### 2. Create Remote State Bucket

```bash
gsutil mb -p YOUR_PROJECT_ID -l us-central1 gs://aican-terraform-state
gsutil versioning set on gs://aican-terraform-state
```

### 3. Configure Variables

```bash
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your project details
```

### 4. Initialize Terraform

```bash
terraform init
```

### 5. Validate Configuration

```bash
terraform validate
terraform fmt -check
```

### 6. Plan Deployment

```bash
terraform plan -out=tfplan
```

### 7. Apply Infrastructure

```bash
terraform apply tfplan
```

## Database Schema Setup

After Terraform deployment, initialize the database schema:

```bash
# Get Cloud SQL connection name
CONNECTION_NAME=$(terraform output -raw db_connection_name)

# Connect via Cloud SQL Proxy
cloud-sql-proxy $CONNECTION_NAME &

# Apply schema
psql -h 127.0.0.1 -U postgres -d agent_state < ../../schemas/agent_state_schema.sql
```

## Outputs

All critical infrastructure values are exported as outputs:

```bash
terraform output db_connection_name
terraform output agent_executor_email
terraform output pubsub_topic_id
```

## Security Best Practices

1. **Secrets Management**: Never commit `terraform.tfvars` or `.tfstate` files
2. **IAM Principle**: Least privilege - agents only get required roles
3. **Network Security**: Private IP only, SSL enforced
4. **State Protection**: Remote state with versioning enabled

## Cost Optimization

- **Development**: Uses `db-f1-micro` (~$35/month)
- **Production**: Scale to `db-custom-2-8192` as needed
- **Cloud Run**: Pay-per-use, no idle costs
- **Storage**: Lifecycle policies auto-delete old data

## Testing

```bash
# Validate Terraform syntax
terraform validate

# Check formatting
terraform fmt -check -recursive

# Security scanning (requires tfsec)
tfsec .

# Policy compliance (requires checkov)
checkov -d .
```

## Monitoring

Monitor infrastructure health:

```bash
# Cloud SQL status
gcloud sql instances describe aican-agent-state-dev

# Pub/Sub metrics
gcloud pubsub topics list

# Cloud Scheduler jobs
gcloud scheduler jobs list --location=us-central1
```

## Troubleshooting

### Cloud SQL Connection Issues

```bash
# Check VPC peering
gcloud services vpc-peerings list --network=aican-agent-vpc-dev

# Verify IAM user
gcloud sql users list --instance=aican-agent-state-dev
```

### Pub/Sub Delivery Failures

```bash
# Check dead letter queue
gcloud pubsub topics list | grep deadletter
gcloud pubsub subscriptions pull aican-agent-deadletter-dev --limit=10
```

## Disaster Recovery

- **RPO**: 5 minutes (transaction log retention)
- **RTO**: < 30 minutes (automated failover)
- **Backups**: 7-day retention with PITR

## Roadmap

- [ ] Multi-region deployment
- [ ] Cloud Armor for DDoS protection
- [ ] Cloud CDN for artifact delivery
- [ ] Eventarc for advanced workflows

## References

- [H62 Persistence Blueprint](../../../DevAge/architecture/persistence_blueprint.md)
- [Agent State Schema](../../schemas/agent_state_schema.sql)
- [Google Cloud Best Practices](https://cloud.google.com/docs/terraform/best-practices)
- [Salesforce Agentforce Architecture](https://architect.salesforce.com/fundamentals/enterprise-agentic-architecture)
