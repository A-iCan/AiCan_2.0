# AiCan 2.0 - Cloud Agent Infrastructure (AWS)
# Terraform configuration for deploying AI Gateway and agents to AWS

terraform {
  required_version = ">= 1.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Recommended: Use S3 backend for state
  # backend "s3" {
  #   bucket         = "aican-terraform-state"
  #   key            = "agents/terraform.tfstate"
  #   region         = "us-east-1"
  #   encrypt        = true
  #   dynamodb_table = "terraform-lock"
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "AiCan2.0"
      Environment = var.environment
      ManagedBy   = "Terraform"
      Component   = "AI-Agents"
    }
  }
}

# Variables
variable "aws_region" {
  description = "AWS region"
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment (dev/staging/prod)"
  default     = "dev"
}

variable "project_name" {
  description = "Project name"
  default     = "aican-agents"
}

variable "anthropic_api_key" {
  description = "Anthropic API key (stored in Secrets Manager)"
  type        = string
  sensitive   = true
  default     = ""  # Pass via TF_VAR_anthropic_api_key
}

variable "openai_api_key" {
  description = "OpenAI API key (stored in Secrets Manager)"
  type        = string
  sensitive   = true
  default     = ""  # Pass via TF_VAR_openai_api_key
}

# Networking
module "networking" {
  source = "./modules/networking"

  project_name = var.project_name
  environment  = var.environment
  vpc_cidr     = "10.0.0.0/16"
}

# Security - Secrets Manager for API keys
resource "aws_secretsmanager_secret" "anthropic_api_key" {
  count = var.anthropic_api_key != "" ? 1 : 0

  name        = "${var.project_name}-${var.environment}-anthropic-api-key"
  description = "Anthropic API key for AI Gateway"

  tags = {
    Name = "anthropic-api-key"
  }
}

resource "aws_secretsmanager_secret_version" "anthropic_api_key" {
  count = var.anthropic_api_key != "" ? 1 : 0

  secret_id     = aws_secretsmanager_secret.anthropic_api_key[0].id
  secret_string = var.anthropic_api_key
}

resource "aws_secretsmanager_secret" "openai_api_key" {
  count = var.openai_api_key != "" ? 1 : 0

  name        = "${var.project_name}-${var.environment}-openai-api-key"
  description = "OpenAI API key for AI Gateway"

  tags = {
    Name = "openai-api-key"
  }
}

resource "aws_secretsmanager_secret_version" "openai_api_key" {
  count = var.openai_api_key != "" ? 1 : 0

  secret_id     = aws_secretsmanager_secret.openai_api_key[0].id
  secret_string = var.openai_api_key
}

# Message Bus - SQS Queue
resource "aws_sqs_queue" "agent_bus" {
  name                       = "${var.project_name}-${var.environment}-agent-bus"
  delay_seconds              = 0
  max_message_size           = 262144  # 256 KB
  message_retention_seconds  = 1209600  # 14 days
  visibility_timeout_seconds = 300      # 5 minutes

  tags = {
    Name = "agent-coordination-bus"
  }
}

# Dead Letter Queue
resource "aws_sqs_queue" "agent_bus_dlq" {
  name                      = "${var.project_name}-${var.environment}-agent-bus-dlq"
  message_retention_seconds = 1209600  # 14 days

  tags = {
    Name = "agent-bus-dead-letter"
  }
}

resource "aws_sqs_queue_redrive_policy" "agent_bus" {
  queue_url = aws_sqs_queue.agent_bus.id

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.agent_bus_dlq.arn
    maxReceiveCount     = 3
  })
}

# ECS Cluster for agent services
module "ecs_cluster" {
  source = "./modules/ecs"

  project_name       = var.project_name
  environment        = var.environment
  vpc_id             = module.networking.vpc_id
  private_subnet_ids = module.networking.private_subnet_ids
}

# AI Gateway Service
module "ai_gateway" {
  source = "./modules/ai_gateway"

  project_name           = var.project_name
  environment            = var.environment
  ecs_cluster_id         = module.ecs_cluster.cluster_id
  ecs_cluster_name       = module.ecs_cluster.cluster_name
  vpc_id                 = module.networking.vpc_id
  private_subnet_ids     = module.networking.private_subnet_ids
  anthropic_secret_arn   = var.anthropic_api_key != "" ? aws_secretsmanager_secret.anthropic_api_key[0].arn : ""
  openai_secret_arn      = var.openai_api_key != "" ? aws_secretsmanager_secret.openai_api_key[0].arn : ""
}

# Agent Memory Storage - EFS
resource "aws_efs_file_system" "agent_memory" {
  creation_token = "${var.project_name}-${var.environment}-agent-memory"
  encrypted      = true

  tags = {
    Name = "agent-memory-bank"
  }
}

resource "aws_efs_mount_target" "agent_memory" {
  count = length(module.networking.private_subnet_ids)

  file_system_id  = aws_efs_file_system.agent_memory.id
  subnet_id       = module.networking.private_subnet_ids[count.index]
  security_groups = [aws_security_group.efs.id]
}

resource "aws_security_group" "efs" {
  name        = "${var.project_name}-${var.environment}-efs-sg"
  description = "Security group for EFS mount targets"
  vpc_id      = module.networking.vpc_id

  ingress {
    description = "NFS from ECS tasks"
    from_port   = 2049
    to_port     = 2049
    protocol    = "tcp"
    cidr_blocks = [module.networking.vpc_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "efs-security-group"
  }
}

# CloudWatch Log Groups
resource "aws_cloudwatch_log_group" "agents" {
  name              = "/ecs/${var.project_name}-${var.environment}"
  retention_in_days = 14

  tags = {
    Name = "agent-logs"
  }
}

# Outputs
output "vpc_id" {
  description = "VPC ID"
  value       = module.networking.vpc_id
}

output "ecs_cluster_name" {
  description = "ECS Cluster name"
  value       = module.ecs_cluster.cluster_name
}

output "ai_gateway_endpoint" {
  description = "AI Gateway endpoint URL"
  value       = module.ai_gateway.endpoint_url
}

output "sqs_queue_url" {
  description = "SQS queue URL for agent bus"
  value       = aws_sqs_queue.agent_bus.url
}

output "efs_id" {
  description = "EFS file system ID for agent memory"
  value       = aws_efs_file_system.agent_memory.id
}
