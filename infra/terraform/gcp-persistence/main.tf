# ============================================================================
# GCP Persistence Layer for Autonomous AI Agents
# ============================================================================
# Priority: P1 Infrastructure
# Framework: Industry best practices (Google Cloud, AWS Bedrock, Anthropic)
# Pattern: Two-tier memory (Redis short-term + Cloud SQL long-term)
# Reference: https://cloud.google.com/architecture/choose-design-pattern-agentic-ai-system
# ============================================================================

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ============================================================================
# VARIABLES
# ============================================================================

variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Environment (dev/staging/prod)"
  type        = string
  default     = "dev"
}

variable "db_tier" {
  description = "Cloud SQL instance tier"
  type        = string
  default     = "db-f1-micro"  # Cost-effective for dev/testing
}

# ============================================================================
# LONG-TERM MEMORY: Cloud SQL (PostgreSQL)
# Pattern: AWS Bedrock AgentCore Memory long-term persistence
# ============================================================================

resource "google_sql_database_instance" "agent_memory" {
  name             = "aican-agent-memory-${var.environment}"
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier              = var.db_tier
    availability_type = var.environment == "prod" ? "REGIONAL" : "ZONAL"
    disk_autoresize   = true
    disk_size         = 10  # GB

    # Backup configuration (production-ready)
    backup_configuration {
      enabled                        = true
      start_time                     = "03:00"  # 3 AM UTC
      point_in_time_recovery_enabled = var.environment == "prod"
      transaction_log_retention_days = 7
    }

    # IP configuration
    ip_configuration {
      ipv4_enabled    = true
      private_network = null  # Public IP for simplicity (add VPC later for prod)

      authorized_networks {
        name  = "cloud-run-egress"
        value = "0.0.0.0/0"  # Allow Cloud Run (consider VPC Connector for prod)
      }
    }

    # Database flags for performance
    database_flags {
      name  = "max_connections"
      value = "100"
    }

    database_flags {
      name  = "shared_buffers"
      value = "32000"  # 32MB for f1-micro
    }
  }

  deletion_protection = var.environment == "prod"

  lifecycle {
    prevent_destroy = false  # Set to true for production
  }
}

# Create database for agent state
resource "google_sql_database" "agent_state" {
  name     = "agent_state"
  instance = google_sql_database_instance.agent_memory.name
}

# Create database user
resource "google_sql_user" "agent_user" {
  name     = "agent_orchestrator"
  instance = google_sql_database_instance.agent_memory.name
  password = random_password.db_password.result
}

resource "random_password" "db_password" {
  length  = 32
  special = true
}

# ============================================================================
# TASK QUEUE: Cloud Tasks
# Pattern: AWS SQS for persistent task queuing
# ============================================================================

resource "google_cloud_tasks_queue" "agent_tasks" {
  name     = "aican-agent-task-queue-${var.environment}"
  location = var.region

  rate_limits {
    max_concurrent_dispatches = 100
    max_dispatches_per_second = 50
  }

  retry_config {
    max_attempts       = 3
    max_retry_duration = "3600s"  # 1 hour
    min_backoff        = "10s"
    max_backoff        = "300s"
    max_doublings      = 5
  }
}

# ============================================================================
# FILE-BASED MEMORY: Cloud Storage (Optional)
# Pattern: Anthropic Claude memory tool (file-based system)
# Reference: https://www.anthropic.com/news/context-management
# ============================================================================

resource "google_storage_bucket" "agent_memory_files" {
  name          = "${var.project_id}-agent-memory-${var.environment}"
  location      = var.region
  force_destroy = var.environment != "prod"

  uniform_bucket_level_access = true

  versioning {
    enabled = true  # Checkpoint support (Anthropic pattern)
  }

  lifecycle_rule {
    condition {
      age = 90  # Days
    }
    action {
      type = "Delete"
    }
  }

  # Enable object retention for checkpoints
  retention_policy {
    retention_period = 2592000  # 30 days
  }
}

# ============================================================================
# SECRET MANAGER: Store DB credentials securely
# ============================================================================

resource "google_secret_manager_secret" "db_connection_string" {
  secret_id = "agent-db-connection-${var.environment}"

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "db_connection_string" {
  secret = google_secret_manager_secret.db_connection_string.id

  secret_data = format(
    "postgresql://%s:%s@%s/%s",
    google_sql_user.agent_user.name,
    random_password.db_password.result,
    google_sql_database_instance.agent_memory.public_ip_address,
    google_sql_database.agent_state.name
  )
}

# ============================================================================
# OUTPUTS
# ============================================================================

output "db_instance_name" {
  description = "Cloud SQL instance name"
  value       = google_sql_database_instance.agent_memory.name
}

output "db_connection_name" {
  description = "Cloud SQL connection name (for Cloud Run)"
  value       = google_sql_database_instance.agent_memory.connection_name
}

output "db_public_ip" {
  description = "Cloud SQL public IP address"
  value       = google_sql_database_instance.agent_memory.public_ip_address
}

output "task_queue_name" {
  description = "Cloud Tasks queue name"
  value       = google_cloud_tasks_queue.agent_tasks.name
}

output "storage_bucket_name" {
  description = "Cloud Storage bucket for agent memory files"
  value       = google_storage_bucket.agent_memory_files.name
}

output "secret_id" {
  description = "Secret Manager secret ID for DB connection"
  value       = google_secret_manager_secret.db_connection_string.secret_id
  sensitive   = true
}

# ============================================================================
# MONITORING & ALERTING (Production-Ready)
# ============================================================================

# TODO: Add Cloud Monitoring alerts for:
# - DB CPU/memory usage > 80%
# - Task queue depth > 1000
# - Failed task attempts > 10/minute
# - Storage bucket size > threshold
