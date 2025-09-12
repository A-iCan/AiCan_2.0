# AiCan Multi-Cloud Serverless Infrastructure
# Terraform configuration for Google Cloud, AWS, and Azure

terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 4.0"
    }
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

# Variables
variable "project_name" {
  description = "AiCan project name"
  type        = string
  default     = "aican-serverless"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

# Google Cloud Provider
provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

variable "gcp_project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "gcp_region" {
  description = "GCP Region"
  type        = string
  default     = "us-central1"
}

# AWS Provider
provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  description = "AWS Region"
  type        = string
  default     = "us-east-1"
}

# Azure Provider
provider "azurerm" {
  features {}
}

variable "azure_location" {
  description = "Azure Location"
  type        = string
  default     = "East US"
}

#
# Google Cloud Resources
#

# Cloud Run Services
resource "google_cloud_run_service" "research_agent" {
  name     = "aican-research-agent"
  location = var.gcp_region

  template {
    spec {
      containers {
        image = "gcr.io/${var.gcp_project_id}/aican-research-agent:latest"
        ports {
          container_port = 8080
        }
        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
          requests = {
            cpu    = "1"
            memory = "1Gi"
          }
        }
        env {
          name  = "CLOUD_PROVIDER"
          value = "gcp"
        }
        env {
          name  = "ENVIRONMENT"
          value = var.environment
        }
      }
      service_account_name = google_service_account.agent_sa.email
    }
    
    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale"      = "10"
        "autoscaling.knative.dev/minScale"      = "1"
        "run.googleapis.com/cpu-throttling"     = "false"
        "run.googleapis.com/execution-environment" = "gen2"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}

resource "google_cloud_run_service" "code_generation_agent" {
  name     = "aican-codegen-agent"
  location = var.gcp_region

  template {
    spec {
      containers {
        image = "gcr.io/${var.gcp_project_id}/aican-codegen-agent:latest"
        ports {
          container_port = 8080
        }
        resources {
          limits = {
            cpu    = "4"
            memory = "4Gi"
          }
        }
      }
      service_account_name = google_service_account.agent_sa.email
    }
  }
}

# Service Account for Cloud Run
resource "google_service_account" "agent_sa" {
  account_id   = "aican-agent-sa"
  display_name = "AiCan Agent Service Account"
}

# Pub/Sub Topics
resource "google_pubsub_topic" "agent_events" {
  name = "aican-agent-events"
  
  message_retention_duration = "604800s"  # 7 days
}

resource "google_pubsub_subscription" "agent_events_sub" {
  name  = "aican-agent-events-subscription"
  topic = google_pubsub_topic.agent_events.name

  message_retention_duration = "1200s"
  retain_acked_messages      = false
  ack_deadline_seconds       = 20

  push_config {
    push_endpoint = "${google_cloud_run_service.research_agent.status[0].url}/events"
  }
}

# Firestore Database
resource "google_firestore_database" "agent_state" {
  name        = "aican-agent-state"
  location_id = var.gcp_region
  type        = "FIRESTORE_NATIVE"
}

#
# AWS Resources
#

# Lambda Functions
resource "aws_lambda_function" "testing_agent" {
  filename         = "lambda_functions/testing-agent.zip"
  function_name    = "aican-testing-agent"
  role            = aws_iam_role.lambda_role.arn
  handler         = "index.handler"
  source_code_hash = data.archive_file.testing_lambda_zip.output_base64sha256
  runtime         = "nodejs18.x"
  timeout         = 300
  memory_size     = 1024

  environment {
    variables = {
      CLOUD_PROVIDER = "aws"
      ENVIRONMENT    = var.environment
      STATE_TABLE    = aws_dynamodb_table.agent_state.name
      EVENT_BUS      = aws_cloudwatch_event_bus.agent_events.name
    }
  }

  vpc_config {
    subnet_ids         = [aws_subnet.lambda_subnet.id]
    security_group_ids = [aws_security_group.lambda_sg.id]
  }
}

# DynamoDB for state management
resource "aws_dynamodb_table" "agent_state" {
  name           = "aican-agent-state"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "agent_session_id"
  range_key      = "state_key"

  attribute {
    name = "agent_session_id"
    type = "S"
  }

  attribute {
    name = "state_key"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  tags = {
    Name        = "AiCan Agent State"
    Environment = var.environment
  }
}

# EventBridge Custom Bus
resource "aws_cloudwatch_event_bus" "agent_events" {
  name = "aican-agent-events"
}

# Lambda IAM Role
resource "aws_iam_role" "lambda_role" {
  name = "aican-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "aican-lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents",
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan",
          "events:PutEvents"
        ]
        Resource = "*"
      }
    ]
  })
}

# VPC for Lambda
resource "aws_vpc" "lambda_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
}

resource "aws_subnet" "lambda_subnet" {
  vpc_id     = aws_vpc.lambda_vpc.id
  cidr_block = "10.0.1.0/24"
}

resource "aws_security_group" "lambda_sg" {
  name_prefix = "aican-lambda-sg"
  vpc_id      = aws_vpc.lambda_vpc.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Step Functions State Machine
resource "aws_sfn_state_machine" "agent_workflow" {
  name     = "aican-agent-workflow"
  role_arn = aws_iam_role.step_functions_role.arn

  definition = jsonencode({
    Comment = "AiCan Agent Workflow Orchestration"
    StartAt = "ResearchPhase"
    States = {
      ResearchPhase = {
        Type     = "Task"
        Resource = aws_lambda_function.testing_agent.arn
        TimeoutSeconds = 300
        Retry = [
          {
            ErrorEquals     = ["States.ALL"]
            IntervalSeconds = 2
            MaxAttempts     = 3
            BackoffRate     = 2.0
          }
        ]
        Next = "ProcessResults"
      }
      ProcessResults = {
        Type = "Pass"
        End  = true
      }
    }
  })
}

resource "aws_iam_role" "step_functions_role" {
  name = "aican-step-functions-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "states.amazonaws.com"
        }
      }
    ]
  })
}

#
# Azure Resources
#

# Resource Group
resource "azurerm_resource_group" "aican" {
  name     = "rg-${var.project_name}-${var.environment}"
  location = var.azure_location
}

# Function App
resource "azurerm_linux_function_app" "security_agent" {
  name                = "aican-security-agent"
  resource_group_name = azurerm_resource_group.aican.name
  location            = azurerm_resource_group.aican.location

  storage_account_name       = azurerm_storage_account.function_storage.name
  storage_account_access_key = azurerm_storage_account.function_storage.primary_access_key
  service_plan_id           = azurerm_service_plan.function_plan.id

  site_config {
    application_stack {
      node_version = "18"
    }
    
    application_insights_key               = azurerm_application_insights.aican.instrumentation_key
    application_insights_connection_string = azurerm_application_insights.aican.connection_string
  }

  app_settings = {
    "CLOUD_PROVIDER"           = "azure"
    "ENVIRONMENT"             = var.environment
    "COSMOS_DB_ENDPOINT"      = azurerm_cosmosdb_account.agent_state.endpoint
    "COSMOS_DB_KEY"           = azurerm_cosmosdb_account.agent_state.primary_key
    "SERVICE_BUS_CONNECTION"  = azurerm_servicebus_namespace.agent_events.default_primary_connection_string
  }
}

# Storage Account for Functions
resource "azurerm_storage_account" "function_storage" {
  name                     = "aicanfunctionsstorage"
  resource_group_name      = azurerm_resource_group.aican.name
  location                 = azurerm_resource_group.aican.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

# App Service Plan
resource "azurerm_service_plan" "function_plan" {
  name                = "aican-function-plan"
  resource_group_name = azurerm_resource_group.aican.name
  location            = azurerm_resource_group.aican.location
  os_type             = "Linux"
  sku_name            = "Y1"  # Consumption plan
}

# Cosmos DB for state
resource "azurerm_cosmosdb_account" "agent_state" {
  name                = "aican-agent-state-cosmos"
  location            = azurerm_resource_group.aican.location
  resource_group_name = azurerm_resource_group.aican.name
  offer_type          = "Standard"
  kind                = "GlobalDocumentDB"

  consistency_policy {
    consistency_level       = "BoundedStaleness"
    max_interval_in_seconds = 300
    max_staleness_prefix    = 100000
  }

  geo_location {
    location          = azurerm_resource_group.aican.location
    failover_priority = 0
  }
}

# Service Bus for events
resource "azurerm_servicebus_namespace" "agent_events" {
  name                = "aican-agent-events"
  location            = azurerm_resource_group.aican.location
  resource_group_name = azurerm_resource_group.aican.name
  sku                 = "Standard"
}

resource "azurerm_servicebus_topic" "agent_events" {
  name         = "agent-events"
  namespace_id = azurerm_servicebus_namespace.agent_events.id

  enable_partitioning = true
  max_message_size_in_kilobytes = 256
}

# Application Insights
resource "azurerm_application_insights" "aican" {
  name                = "aican-appinsights"
  location            = azurerm_resource_group.aican.location
  resource_group_name = azurerm_resource_group.aican.name
  application_type    = "Node.JS"
}

#
# Shared Resources
#

# Redis Cluster (Google Cloud Memorystore)
resource "google_redis_instance" "agent_cache" {
  name           = "aican-agent-cache"
  tier           = "STANDARD_HA"
  memory_size_gb = 4
  region         = var.gcp_region

  location_id             = "${var.gcp_region}-a"
  alternative_location_id = "${var.gcp_region}-b"

  auth_enabled = true
  redis_version = "REDIS_6_X"

  display_name = "AiCan Agent Cache"
}

# Global Load Balancer (Google Cloud)
resource "google_compute_global_address" "agent_lb_ip" {
  name = "aican-agent-lb-ip"
}

resource "google_compute_managed_ssl_certificate" "agent_ssl" {
  name = "aican-agent-ssl"

  managed {
    domains = ["agents.aican.dev"]
  }
}

#
# Monitoring & Observability
#

# Cloud Monitoring Dashboard
resource "google_monitoring_dashboard" "agent_dashboard" {
  dashboard_json = jsonencode({
    displayName = "AiCan Serverless Agents"
    mosaicLayout = {
      tiles = [
        {
          width = 6
          height = 4
          widget = {
            title = "Cloud Run Request Rate"
            xyChart = {
              dataSets = [{
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "resource.type=\"cloud_run_revision\""
                    aggregation = {
                      alignmentPeriod  = "60s"
                      perSeriesAligner = "ALIGN_RATE"
                    }
                  }
                }
              }]
            }
          }
        }
      ]
    }
  })
}

#
# Outputs
#

output "gcp_cloud_run_urls" {
  value = {
    research_agent = google_cloud_run_service.research_agent.status[0].url
    codegen_agent  = google_cloud_run_service.code_generation_agent.status[0].url
  }
}

output "aws_lambda_arns" {
  value = {
    testing_agent = aws_lambda_function.testing_agent.arn
  }
}

output "azure_function_urls" {
  value = {
    security_agent = azurerm_linux_function_app.security_agent.default_hostname
  }
}

output "redis_connection" {
  value = google_redis_instance.agent_cache.host
  sensitive = true
}

# Archive file for Lambda deployment
data "archive_file" "testing_lambda_zip" {
  type        = "zip"
  output_path = "lambda_functions/testing-agent.zip"
  source_dir  = "lambda_functions/testing-agent/"
}