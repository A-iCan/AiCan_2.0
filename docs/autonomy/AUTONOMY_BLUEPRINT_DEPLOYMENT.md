# Autonomy Blueprint Deployment Guide (H62-E1)

**Status:** INTEGRATION PENDING – Experimental Implementation
**Version:** 1.0
**Last Updated:** 2025-11-15
**Hypothesis:** H62-E1 (Single-Team Sandbox)
**Authority:** SOP v25.1 § 0.9 IFF Protocol

---

## ⚠️ CRITICAL STATUS NOTICE

**This autonomy blueprint is in H62-E1 experimental phase.**

- ✅ Terraform validates successfully (`terraform plan` passes)
- ✅ Agent YAML schema compliant (Bus v3)
- ✅ Anti-hallucination checks pass (structure AND behavior)
- ⏳ **NOT DEPLOYED TO PRODUCTION YET**
- ⏳ Awaiting E1 sandbox deployment and validation
- ⏳ Full rollout blocked until E1 metrics prove < 2 hour deployment target

**Do NOT use for production teams until H62-E1 completes successfully.**

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start (< 2 Hours Target)](#quick-start)
3. [Detailed Deployment Steps](#detailed-deployment-steps)
4. [Validation and Testing](#validation-and-testing)
5. [Operational Maintenance](#operational-maintenance)
6. [Troubleshooting](#troubleshooting)
7. [Rollback Procedures](#rollback-procedures)
8. [Architecture Overview](#architecture-overview)

---

## Prerequisites

### Required Tools

- **Terraform:** v1.6.0 or later
  ```bash
  terraform --version
  # Expected: Terraform v1.6.0 or later
  ```

- **AWS CLI:** v2.x configured with credentials
  ```bash
  aws --version
  aws sts get-caller-identity
  # Should return your AWS account identity
  ```

- **Python:** 3.11+ (for agent runtime and validation)
  ```bash
  python3 --version
  # Expected: Python 3.11 or later
  ```

- **Git:** For cloning and version control
  ```bash
  git --version
  ```

### Required Permissions

Your AWS IAM user/role must have permissions to create:

- SQS queues and policies
- IAM roles and policies
- CloudWatch log groups and metric alarms
- DynamoDB tables

**Recommended:** Use a dedicated service account with least-privilege IAM, not your personal credentials.

### Repository Access

```bash
git clone https://github.com/A-iCan/AiCan_2.0.git
cd AiCan_2.0
git checkout claude/h62-autonomy-blueprint-scientific-method-01BPQCT1B8pZTZJMETVmdfbs
```

---

## Quick Start (< 2 Hours Target)

**Goal:** Deploy H62-E1 sandbox agent from scratch in under 2 hours.

### Step 1: Validate Terraform (5 minutes)

```bash
cd infra/autonomy

# Initialize Terraform
terraform init

# Validate configuration
terraform validate

# Preview changes (dry-run, no apply)
terraform plan
```

**Expected:** No errors, plan succeeds with exit code 0 (no changes) or 2 (changes planned).

### Step 2: Apply Infrastructure (10 minutes)

```bash
# Apply Terraform configuration
terraform apply

# Review plan, type 'yes' to confirm
```

**Expected:** Creates:
- SQS queue: `aican-autonomy-dev-sandbox`
- Dead letter queue: `aican-autonomy-dev-sandbox-dlq`
- IAM role: `aican-autonomy-dev-sandbox-agent-role`
- CloudWatch log group: `/ecs/aican-autonomy-dev/sandbox-agent`
- DynamoDB table: `aican-autonomy-dev-idempotency`

### Step 3: Validate Deployment (5 minutes)

```bash
# Check SQS queue exists
aws sqs list-queues --queue-name-prefix aican-autonomy

# Check IAM role exists
aws iam get-role --role-name aican-autonomy-dev-sandbox-agent-role

# Check CloudWatch log group exists
aws logs describe-log-groups --log-group-name-prefix /ecs/aican-autonomy
```

**Expected:** All resources exist and return valid JSON.

### Step 4: Run Integration Tests (10 minutes)

```bash
cd ../../tests/autonomy

# Run H62-E1 integration test
./h62_e1_integration.test
```

**Expected:** All tests pass, no failures.

### Step 5: Measure Deployment Time

**Record your actual deployment time:**

- Start: When you ran `terraform init`
- End: When all tests passed
- **Target:** < 2 hours (120 minutes)

**Report to:** GitHub Issue #525 (Team Bus) with results.

---

## Detailed Deployment Steps

### Phase 1: Pre-Deployment Validation

#### 1.1 Verify Repository State

```bash
# Check current branch
git branch --show-current

# Verify you're on H62 branch
# Expected: claude/h62-autonomy-blueprint-scientific-method-*
```

#### 1.2 Review Terraform Configuration

```bash
cd infra/autonomy

# Inspect main.tf
cat main.tf

# Verify no missing module references
grep -r "source\s*=\s*\"\.\/modules\/" *.tf || echo "✅ No missing modules"
```

**Anti-Hallucination Check:** Per `CLAUDE.md`:
> "Structure without behavior is worthless. Always test actual functionality with real data."

Do NOT proceed if:
- Terraform references missing modules
- Terraform fails `terraform validate`
- Integration tests don't exist

#### 1.3 Set Environment Variables (Optional)

```bash
# Customize deployment parameters
export TF_VAR_aws_region="us-east-1"
export TF_VAR_environment="dev"
export TF_VAR_project_name="aican-autonomy"
```

### Phase 2: Terraform Deployment

#### 2.1 Initialize Terraform

```bash
cd infra/autonomy

terraform init -backend=false  # Use local state for E1 sandbox
# For production (E2+), configure S3 backend
```

**Expected Output:**
```
Initializing the backend...
Initializing provider plugins...
- Finding hashicorp/aws versions matching "~> 5.0"...
- Installing hashicorp/aws v5.x.x...

Terraform has been successfully initialized!
```

#### 2.2 Plan Deployment

```bash
terraform plan -out=tfplan

# Review plan output carefully
# Verify resources to be created:
# - aws_sqs_queue.sandbox_agent_queue
# - aws_sqs_queue.sandbox_agent_dlq
# - aws_iam_role.sandbox_agent_role
# - aws_cloudwatch_log_group.sandbox_agent_logs
# - aws_dynamodb_table.idempotency_table
```

**Expected:** Plan succeeds, shows 5-7 resources to create.

#### 2.3 Apply Deployment

```bash
terraform apply tfplan

# Wait for resources to be created (typically 2-5 minutes)
```

**Expected Output:**
```
Apply complete! Resources: 7 added, 0 changed, 0 destroyed.

Outputs:

cloudwatch_log_group = "/ecs/aican-autonomy-dev/sandbox-agent"
deployment_validation = "✅ H62-E1 Terraform configuration is valid and ready for deployment"
dlq_queue_url = "https://sqs.us-east-1.amazonaws.com/.../aican-autonomy-dev-sandbox-dlq"
iam_role_arn = "arn:aws:iam::...:role/aican-autonomy-dev-sandbox-agent-role"
idempotency_table_name = "aican-autonomy-dev-idempotency"
sqs_queue_arn = "arn:aws:sqs:us-east-1:...:aican-autonomy-dev-sandbox"
sqs_queue_url = "https://sqs.us-east-1.amazonaws.com/.../aican-autonomy-dev-sandbox"
```

#### 2.4 Capture Outputs

```bash
# Save outputs for later use
terraform output -json > ../../tests/autonomy/terraform_outputs.json

# Extract SQS queue URL
export SQS_QUEUE_URL=$(terraform output -raw sqs_queue_url)
echo "SQS Queue URL: $SQS_QUEUE_URL"
```

### Phase 3: Post-Deployment Validation

#### 3.1 Verify Infrastructure Health

```bash
# Check SQS queue health
aws sqs get-queue-attributes \
  --queue-url "$SQS_QUEUE_URL" \
  --attribute-names All

# Check IAM role trust policy
aws iam get-role \
  --role-name aican-autonomy-dev-sandbox-agent-role \
  | jq '.Role.AssumeRolePolicyDocument'

# Check CloudWatch log group retention
aws logs describe-log-groups \
  --log-group-name-prefix /ecs/aican-autonomy \
  | jq '.logGroups[].retentionInDays'
```

**Expected:** All commands return valid JSON, no errors.

#### 3.2 Run Integration Tests

```bash
cd ../../tests/autonomy

# Set environment variables for test
export TERRAFORM_DIR="../../infra/autonomy"
export AGENT_YAML="../../DevAge/agents/autonomy-sandbox-agent.yaml"

# Run tests
./h62_e1_integration.test
```

**Expected:** All tests pass:
```
✅ Anti-Hallucination checks passed
✅ Terraform validation tests passed
✅ No missing module references found
✅ Terraform resources exist
✅ Agent YAML schema compliance validated
✅ F²S² Fast - Validation completed
✅ F²S² Safe - No secrets in code
✅ F²S² Simple - Reasonable complexity
✅ F²S² Scalable - Stateless design patterns validated
✅ Integration health checks passed

ALL TESTS PASSED
```

#### 3.3 Send Test Message to SQS

```bash
# Send a test Bus v3 DIRECTIVE message
aws sqs send-message \
  --queue-url "$SQS_QUEUE_URL" \
  --message-body '{
    "schema": "v3",
    "from": "deployment-test",
    "to": ["autonomy-sandbox-agent"],
    "kind": "DIRECTIVE",
    "correlation_id": "test-deployment-1",
    "idempotency_key": "test-'$(date +%s)'",
    "summary": "H62-E1 deployment validation test",
    "details": {
      "task_type": "health_check"
    }
  }'

# Receive message (verify it was queued)
aws sqs receive-message \
  --queue-url "$SQS_QUEUE_URL" \
  --max-number-of-messages 1
```

**Expected:** Message is successfully sent and received from queue.

---

## Validation and Testing

### Anti-Hallucination Protocol

Per `CLAUDE.md` Critical Lesson:

> **"Structure without behavior is worthless."**
> Testing that files exist or modules import is like checking a car has wheels but never starting the engine. Always test actual functionality with real data.

### Validation Checklist

Before claiming "deployment successful":

- [ ] **Terraform Plan Passed:** Exit code 0 or 2 (not 1)
- [ ] **Resources Created:** All 7 resources exist in AWS
- [ ] **Integration Tests Passed:** All tests in `h62_e1_integration.test` pass
- [ ] **SQS Message Test:** Successfully sent and received test message
- [ ] **CloudWatch Logs Accessible:** Log group exists and is writable
- [ ] **IAM Permissions Validated:** Role can access SQS + CloudWatch only (least-privilege)
- [ ] **No Secrets in Code:** No hardcoded passwords/API keys in Terraform
- [ ] **Deployment Time Measured:** Actual time recorded (target: < 2 hours)

**Never report "100% operational" without passing ALL checks above.**

### F²S² Compliance Validation

| Principle | Validation Method | Target | Status |
|-----------|-------------------|--------|--------|
| **Fast** | Deployment time | < 2 hours | Measure in E1 |
| **Safe** | No secrets scan | 0 secrets | `grep -r password` returns nothing |
| **Simple** | Terraform line count | < 1000 lines/file | Count with `wc -l main.tf` |
| **Scalable** | Stateless design | No in-memory state | Verify in agent YAML |

---

## Operational Maintenance

### Monitoring

**CloudWatch Dashboards:** (TBD in H62-E2)

**Key Metrics:**
- SQS queue depth (messages in queue)
- Message processing latency (P50, P95, P99)
- Agent execution success rate
- DLQ message count (should be near 0)

**Alerts:** (TBD in H62-E2)

### Logs

**View CloudWatch Logs:**
```bash
# Tail logs in real-time
aws logs tail /ecs/aican-autonomy-dev/sandbox-agent --follow

# Search logs for errors
aws logs filter-log-events \
  --log-group-name /ecs/aican-autonomy-dev/sandbox-agent \
  --filter-pattern "ERROR"
```

### Cost Monitoring

**Estimated Monthly Costs (E1 Sandbox):**

| Resource | Usage | Cost (USD) |
|----------|-------|------------|
| SQS Queue | 1M requests/month | $0.40 |
| CloudWatch Logs | 1 GB ingestion | $0.50 |
| DynamoDB | On-demand, low traffic | $1.25 |
| **Total** | | **~$2.15/month** |

**Note:** E1 is designed for minimal cost. Production (E2+) will scale costs with usage.

---

## Troubleshooting

### Common Issues

#### Issue 1: `terraform init` fails with "module not found"

**Symptom:**
```
Error: Module not found
│ Module source does not exist: ./modules/networking
```

**Cause:** You're using the OLD broken Terraform (pre-H62).

**Solution:**
```bash
# Verify you're in the correct directory
pwd
# Expected: .../AiCan_2.0/infra/autonomy

# Check main.tf does NOT reference ./modules/*
grep -r "source\s*=\s*\"\.\/modules\/" *.tf

# If found, you have the wrong Terraform file
# Use the H62-E1 version from this branch:
git checkout claude/h62-autonomy-blueprint-scientific-method-* -- infra/autonomy/main.tf
```

#### Issue 2: `terraform plan` fails with IAM errors

**Symptom:**
```
Error: Error creating IAM role: AccessDenied
```

**Cause:** Your AWS credentials lack IAM permissions.

**Solution:**
```bash
# Check your current IAM permissions
aws iam get-user
aws iam list-attached-user-policies --user-name <your-username>

# Required permissions: iam:CreateRole, iam:PutRolePolicy
# Contact AWS admin to grant permissions, or use a service account
```

#### Issue 3: Integration tests fail with "Terraform not found"

**Symptom:**
```
❌ TEST FAILED: Terraform init failed (structure exists but broken)
```

**Cause:** Terraform not installed, or not in PATH.

**Solution:**
```bash
# Install Terraform
# macOS:
brew install terraform

# Linux:
wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip
unzip terraform_1.6.0_linux_amd64.zip
sudo mv terraform /usr/local/bin/

# Verify
terraform --version
```

#### Issue 4: SQS messages not being processed

**Symptom:** Messages sent to SQS but never consumed.

**Cause:** Agent container not deployed yet (E1 is infrastructure-only).

**Expected:** H62-E1 deploys infrastructure (SQS, IAM, logs). Agent container deployment is deferred to H62-E2.

**Workaround:** Manually consume messages for testing:
```bash
aws sqs receive-message --queue-url "$SQS_QUEUE_URL"
```

---

## Rollback Procedures

### Emergency Rollback

If deployment causes issues:

```bash
cd infra/autonomy

# Destroy all resources
terraform destroy

# Type 'yes' to confirm
```

**Warning:** This will delete:
- SQS queues (messages lost)
- IAM roles (agents will lose permissions)
- CloudWatch logs (historical data lost)
- DynamoDB table (idempotency state lost)

**Before rollback:**
1. Export CloudWatch logs (if needed)
2. Drain SQS queues (process remaining messages)
3. Notify teams using the autonomy blueprint

### Partial Rollback

To remove specific resources:

```bash
# Remove only SQS queue
terraform destroy -target=aws_sqs_queue.sandbox_agent_queue

# Remove only IAM role
terraform destroy -target=aws_iam_role.sandbox_agent_role
```

### Git Rollback

To revert to previous Terraform version:

```bash
# Check git history
git log --oneline -- infra/autonomy/main.tf

# Revert to specific commit
git checkout <commit-hash> -- infra/autonomy/main.tf

# Reapply
terraform apply
```

---

## Architecture Overview

### Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     H62-E1 Autonomy Blueprint                │
└─────────────────────────────────────────────────────────────┘

┌──────────────────┐       ┌──────────────────┐       ┌──────────────────┐
│                  │       │                  │       │                  │
│  External        │──────▶│  SQS Queue       │──────▶│  Agent           │
│  Systems         │       │  (Bus v3)        │       │  Container       │
│  (GitHub, etc)   │       │                  │       │  (H62-E2)        │
│                  │       └──────────────────┘       │                  │
└──────────────────┘              │                   └──────────────────┘
                                  │                            │
                                  │                            │
                                  ▼                            ▼
                         ┌──────────────────┐       ┌──────────────────┐
                         │                  │       │                  │
                         │  Dead Letter     │       │  CloudWatch      │
                         │  Queue (DLQ)     │       │  Logs            │
                         │                  │       │                  │
                         └──────────────────┘       └──────────────────┘

                                  │
                                  ▼
                         ┌──────────────────┐
                         │                  │
                         │  IAM Role        │
                         │  (Least-Priv)    │
                         │                  │
                         └──────────────────┘

                                  │
                                  ▼
                         ┌──────────────────┐
                         │                  │
                         │  DynamoDB        │
                         │  (Idempotency)   │
                         │                  │
                         └──────────────────┘
```

### Big Tech Patterns Implemented

| Pattern Source | Pattern Name | Implementation |
|----------------|--------------|----------------|
| **Google Cloud Run** | Stateless agents | Agent YAML: `no_in_memory_state: true` |
| **AWS ECS Fargate** | Least-privilege IAM | IAM policy with `DenyDestructiveActions` |
| **Azure Landing Zone** | Golden path | Opinionated Terraform template |
| **Salesforce Agentforce** | Pub-sub architecture | SQS queues for Bus v3 protocol |

---

## Next Steps

### After Successful E1 Deployment

1. **Measure H62-E1 Metrics:**
   - Deployment time (actual vs. < 2 hour target)
   - Infrastructure failure rate
   - Integration test pass rate

2. **Report to Team Bus:**
   - Post results to GitHub Issue #525
   - Include deployment time, test results, blockers

3. **Proceed to H62-E2 (Multi-Team Module):**
   - Refactor `main.tf` into reusable module
   - Create `infra/autonomy/modules/team_blueprint/`
   - Add CI matrix for multi-team validation

4. **Deferred to H62-E2:**
   - ECS Fargate task definition (requires container image)
   - VPC/networking (use default VPC for E1)
   - Auto-scaling
   - Load balancer

---

## References

- **Hypothesis:** `docs/hypotheses/H62_autonomy_blueprint.md`
- **Agent YAML:** `DevAge/agents/autonomy-sandbox-agent.yaml`
- **Terraform:** `infra/autonomy/main.tf`
- **Integration Tests:** `tests/autonomy/h62_e1_integration.test`
- **CI Workflow:** `.github/workflows/h62-terraform-validation.yml`
- **Team Bus:** GitHub Issue #525
- **SOP:** `.claude/CLAUDE.md` (SOP v25.1)
- **Anti-Hallucination Protocol:** `CLAUDE.md` (Critical Lesson: Why Hallucinations Happen)

---

**Version:** 1.0
**Status:** INTEGRATION PENDING – Awaiting H62-E1 Validation
**Last Updated:** 2025-11-15
**Correlation ID:** h62-e1-deployment-guide-01BPQCT1B8pZTZJMETVmdfbs
