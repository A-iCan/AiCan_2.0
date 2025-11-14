# AiCan 2.0 - AWS Cloud Infrastructure

This directory contains Terraform modules for deploying the AiCan 2.0 AI agent system to AWS.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     GitHub Actions CI/CD                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                  AWS Account (us-east-1)                     │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  VPC (10.0.0.0/16)                                     │ │
│  │                                                         │ │
│  │  ├─ Public Subnets (ALB, NAT Gateway)                 │ │
│  │  │                                                      │ │
│  │  └─ Private Subnets (ECS, Lambda)                     │ │
│  │     ├─ AI Gateway (ECS Fargate)                       │ │
│  │     │  - Input/Output Guardrails                       │ │
│  │     │  - Multi-provider routing                        │ │
│  │     │  - Rate limiting & cost control                  │ │
│  │     │                                                   │ │
│  │     ├─ Agent Cluster (ECS Fargate)                    │ │
│  │     │  - SupervisorAgent                               │ │
│  │     │  - ClaudeSDKAgent                                │ │
│  │     │  - TuNotionAgent                                 │ │
│  │     │  - Other KEEP agents                             │ │
│  │     │                                                   │ │
│  │     └─ Event-Driven Agents (Lambda)                   │ │
│  │        - EmailAgent                                     │ │
│  │        - AutoPRSystem                                   │ │
│  │        - GumroadSaleListener                            │ │
│  │                                                         │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Message Bus (SQS)                                     │ │
│  │  - coordination-queue                                   │ │
│  │  - coordination-dlq                                     │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Secrets & Config                                       │ │
│  │  - AWS Secrets Manager (API keys)                      │ │
│  │  - SSM Parameter Store (config)                         │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Observability                                          │ │
│  │  - CloudWatch Logs                                      │ │
│  │  - CloudWatch Metrics                                   │ │
│  │  - X-Ray Tracing                                        │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## Prerequisites

- AWS CLI configured with appropriate credentials
- Terraform >= 1.6.0
- Docker (for building container images)
- GitHub repository secrets configured:
  - `AWS_ACCESS_KEY_ID`
  - `AWS_SECRET_ACCESS_KEY`
  - `ANTHROPIC_API_KEY`
  - `OPENAI_API_KEY`
  - `NOTION_API_KEY`

## Modules

### 1. `modules/networking`
- VPC with public and private subnets
- NAT Gateway for private subnet internet access
- Security groups for agents and AI Gateway

### 2. `modules/ai_gateway`
- ECS Fargate service for AI Gateway
- Application Load Balancer
- Auto-scaling policies
- CloudWatch logs and metrics

### 3. `modules/agent_cluster`
- ECS Fargate services for long-running agents
- Lambda functions for event-driven agents
- ECS task definitions with resource limits

### 4. `modules/bus`
- SQS queues for message bus
- Dead-letter queues
- Monitoring alarms

## Deployment

### Local Development

```bash
# Use local JSONL bus
export BUS_BACKEND=local_jsonl
export AI_GATEWAY_ENDPOINT=http://localhost:8000

# Run AI Gateway locally
cd services/ai_gateway
docker-compose up

# Run agent
python aican/agents/my_agent.py
```

### Cloud Deployment

```bash
# Navigate to terraform directory
cd infra/aws/terraform

# Initialize Terraform
terraform init

# Review planned changes
terraform plan -var-file=environments/dev.tfvars

# Deploy infrastructure
terraform apply -var-file=environments/dev.tfvars

# Outputs will include:
# - AI Gateway endpoint URL
# - SQS queue URLs
# - ECS cluster ARN
```

### Deploy via GitHub Actions

```bash
# Push to feature branch
git push origin feature/cloud-migration

# Create PR - CI will validate
gh pr create --title "Cloud migration" --body "See docs/ai_agents_inventory.v3.md"

# Merge to main - CD will deploy to staging
# Manual approval required for production deployment
```

## Cost Estimation

**Monthly costs** (us-east-1, moderate usage):

| Service | Configuration | Est. Cost |
|---------|--------------|-----------|
| **AI Gateway** | 1 ECS Fargate task (1 vCPU, 2GB RAM) | $30-40 |
| **Agent Cluster** | 10 ECS Fargate tasks (avg 1 vCPU, 2GB RAM each) | $200-250 |
| **Lambda Functions** | 3 functions, 1M invocations/month | $5-10 |
| **SQS** | 10M requests/month | $4 |
| **ALB** | 1 load balancer | $20 |
| **Data Transfer** | 100GB/month | $9 |
| **CloudWatch** | Logs + metrics | $10-15 |
| **Secrets Manager** | 10 secrets | $4 |
| **LLM Calls** | Anthropic/OpenAI (optimized routing) | $30-50 |
| **Total** | | **~$312-432/month** |

**Cost Optimization**:
- Use Spot instances where possible (50% savings on ECS)
- Intelligent model routing (use Haiku for simple tasks)
- Scheduled scaling (scale down nights/weekends)
- Response caching (reduce redundant LLM calls)

**Expected savings from optimizations**: 20-30% = **~$250-340/month**

## Security

- All agents run in private subnets (no direct internet access)
- API keys stored in AWS Secrets Manager (encrypted at rest)
- Inter-service communication via VPC endpoints
- AI Gateway enforces input/output guardrails
- CloudWatch logs for audit trail
- Network ACLs and security groups restrict traffic

## Monitoring

- **Golden Signals**:
  - Latency: P50, P95, P99 tracked per agent
  - Error Rate: Target <0.1%
  - Throughput: Requests per second
  - Saturation: CPU/memory utilization

- **Alarms**:
  - AI Gateway latency > 2s (P95)
  - Any agent error rate > 1%
  - SQS queue depth > 1000
  - Monthly budget exceeds $400

## Rollback

If deployment fails:

```bash
# Rollback to previous version
terraform apply -var-file=environments/prod.tfvars -var="image_tag=v1.2.3"

# Or destroy and redeploy
terraform destroy -var-file=environments/prod.tfvars
terraform apply -var-file=environments/prod.tfvars
```

## Support

For issues:
- Check CloudWatch logs: `/aws/ecs/aican-agents`
- Review X-Ray traces for distributed tracing
- Post to Issue #525 for cloud migration questions
