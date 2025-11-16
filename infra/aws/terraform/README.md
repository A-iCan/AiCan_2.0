# AiCan 2.0 - Cloud Infrastructure (Terraform)

Infrastructure as Code for deploying AiCan AI Agents to AWS.

## Architecture

- **AI Gateway**: ECS Fargate service providing centralized LLM access with guardrails
- **Agent Services**: Multiple ECS services for different agents
- **Message Bus**: SQS queue for agent coordination
- **Agent Memory**: EFS for persistent agent state
- **Networking**: VPC with public/private subnets
- **Security**: Secrets Manager for API keys, KMS for encryption

## Prerequisites

1. **AWS CLI**: Configured with appropriate credentials
2. **Terraform**: >= 1.0
3. **API Keys**: Anthropic and/or OpenAI API keys

## Quick Start

### 1. Initialize Terraform

```bash
cd infra/aws/terraform
terraform init
```

### 2. Create `terraform.tfvars`

```hcl
aws_region         = "us-east-1"
environment        = "dev"
project_name       = "aican-agents"
anthropic_api_key  = "sk-ant-..."  # Your Anthropic API key
openai_api_key     = "sk-..."      # Your OpenAI API key
```

**⚠️ IMPORTANT**: Never commit `terraform.tfvars` with secrets!

### 3. Plan

```bash
terraform plan
```

Review the planned changes carefully.

### 4. Apply

```bash
terraform apply
```

Type `yes` to confirm and deploy.

### 5. Get Outputs

```bash
terraform output
```

This will show:
- AI Gateway endpoint URL
- SQS queue URL
- EFS ID
- ECS cluster name

## Module Structure

```
terraform/
├── main.tf              # Main configuration
├── variables.tf         # Input variables
├── outputs.tf           # Output values
├── modules/
│   ├── networking/      # VPC, subnets, NAT, etc.
│   ├── ecs/             # ECS cluster configuration
│   ├── ai_gateway/      # AI Gateway service
│   └── agent_service/   # Template for agent services
└── README.md            # This file
```

## Cost Estimate

**Development Environment (minimal)**:
- ECS Fargate (2 vCPU, 4GB RAM, 24/7): ~$60/month
- EFS (100 GB): ~$30/month
- SQS (1M messages): ~$0.40/month
- Data transfer: ~$10/month

**Total estimate**: ~$100/month

**Production Environment**:
- Scale up based on load
- Use autoscaling for cost optimization
- Expect $300-1000/month depending on usage

## Security Notes

1. **API Keys**: Stored in AWS Secrets Manager, never in code
2. **Network**: Private subnets for services, public subnets for load balancers only
3. **Encryption**: EFS and secrets encrypted at rest
4. **IAM**: Least privilege principle for all roles

## Customization

### Add a New Agent Service

1. Copy `modules/agent_service` template
2. Customize for your agent
3. Add to `main.tf`:

```hcl
module "my_agent" {
  source = "./modules/agent_service"

  project_name     = var.project_name
  agent_name       = "my-agent"
  container_image  = "my-agent:latest"
  # ...
}
```

### Change Region

```hcl
# In terraform.tfvars
aws_region = "us-west-2"
```

Then run `terraform apply`.

### Enable Multi-Region

For disaster recovery:

1. Duplicate infrastructure in secondary region
2. Use Route 53 for failover routing
3. Replicate secrets and EFS to secondary region

## Maintenance

### Update Services

```bash
# After pushing new container images
terraform apply -target=module.ai_gateway
```

### View Logs

```bash
aws logs tail /ecs/aican-agents-dev --follow
```

### Destroy (Cleanup)

**⚠️ WARNING**: This will delete ALL resources!

```bash
terraform destroy
```

## Troubleshooting

### ECS Tasks Not Starting

```bash
# Check ECS task status
aws ecs list-tasks --cluster aican-agents-dev --desired-status STOPPED
aws ecs describe-tasks --cluster aican-agents-dev --tasks <task-id>
```

### Gateway Not Accessible

```bash
# Check target health
aws elbv2 describe-target-health --target-group-arn <tg-arn>

# Check security groups
aws ec2 describe-security-groups --group-ids <sg-id>
```

### High Costs

```bash
# Check cost by service
aws ce get-cost-and-usage \
  --time-period Start=2025-11-01,End=2025-11-30 \
  --granularity DAILY \
  --metrics BlendedCost \
  --group-by Type=SERVICE
```

## Support

For issues or questions:
- GitHub Issues: https://github.com/A-iCan/AiCan_2.0/issues
- Docs: docs/ai_agents_inventory.v3.md

## License

See LICENSE file in repository root.
