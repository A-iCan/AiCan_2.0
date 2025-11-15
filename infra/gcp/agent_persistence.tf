# infra/gcp/agent_persistence.tf
# H62: Validated Terraform for Persistence & Autonomy Layer
#
# This infrastructure enables autonomous, stateful agents by providing:
# 1. Cloud SQL - Persistent state storage across agent executions
# 2. Pub/Sub - Event-driven communication and async workflows
# 3. Cloud Run Job - Containerized execution environment
#
# Design Principles:
# - Cost-optimized for development (f1-micro tier)
# - Production-ready architecture
# - Horizontally scalable
# - Event-driven autonomy

terraform {
  required_version = ">= 1.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

# ============================================================================
# 1. PERSISTENCE LAYER: Cloud SQL (State Storage)
# ============================================================================

resource "google_sql_database_instance" "agent_state_db" {
  name               = "aican-agent-state-db"
  database_version   = "POSTGRES_15"
  region             = var.gcp_region
  deletion_protection = false  # Allow terraform destroy for dev/staging

  settings {
    tier              = "db-f1-micro"
    availability_type = "REGIONAL"
    backup_configuration {
      enabled                        = true
      start_time                     = "02:00"
      transaction_log_retention_days = 7
    }
    database_flags {
      name  = "cloudsql_iam_authentication"
      value = "on"
    }
    ip_configuration {
      require_ssl = true
    }
  }
}

resource "google_sql_database" "agent_state" {
  name     = "agent_state"
  instance = google_sql_database_instance.agent_state_db.name
}

# ============================================================================
# 2. AUTONOMY LAYER: Cloud Scheduler + Cloud Run Job (Scheduled Execution)
# ============================================================================

resource "google_service_account" "agent_executor" {
  account_id   = "aican-autonomy-executor"
  display_name = "AiCan Autonomy Agent Executor"
}

# IAM: Allow Cloud Run Job execution
resource "google_project_iam_member" "cloud_run_invoker" {
  project = var.gcp_project_id
  role    = "roles/run.invoker"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

# IAM: Allow Cloud SQL access
resource "google_project_iam_member" "cloudsql_client" {
  project = var.gcp_project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

# IAM: Allow Pub/Sub publishing
resource "google_project_iam_member" "pubsub_publisher" {
  project = var.gcp_project_id
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

resource "google_cloud_run_v2_job" "persistence_worker" {
  name     = "aican-persistence-worker"
  location = var.gcp_region

  deletion_protection = false
  launch_stage        = "GENERAL_AVAILABILITY"

  template {
    parallelism = 1
    task_count  = 1

    template {
      service_account = google_service_account.agent_executor.email
      timeout         = "3600s"  # 1 hour max execution time

      containers {
        image = var.agent_image_url
# Variables for configuration
variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "region" {
  description = "GCP Region for resources"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "image_url" {
  description = "Container image URL for the persistence agent"
  type        = string
  default     = "gcr.io/cloudrun/placeholder"
}

variable "db_tier" {
  description = "Cloud SQL instance tier"
  type        = string
  default     = "db-f1-micro"
}

# Cloud SQL Instance - State Storage
# Provides persistent PostgreSQL database for agent state management
resource "google_sql_database_instance" "agent_state_db" {
  name             = "aican-agent-state-db-${var.environment}"
  database_version = "POSTGRES_14"
  region           = var.region
  project          = var.project_id

  settings {
    tier              = var.db_tier
    availability_type = "ZONAL"
    disk_size         = 10 # GB - minimum for development
    disk_type         = "PD_SSD"

    backup_configuration {
      enabled            = true
      start_time         = "03:00"
      point_in_time_recovery_enabled = false
    }

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.agent_network.id
      require_ssl     = true
    }

    database_flags {
      name  = "max_connections"
      value = "100"
    }
  }

  deletion_protection = false # Set to true for production

  depends_on = [
    google_service_networking_connection.private_vpc_connection
  ]
}

# Database for agent state
resource "google_sql_database" "agent_state" {
  name     = "agent_state"
  instance = google_sql_database_instance.agent_state_db.name
  project  = var.project_id
}

# Database user for agents
resource "google_sql_user" "agent_user" {
  name     = "agent_service"
  instance = google_sql_database_instance.agent_state_db.name
  password = random_password.db_password.result
  project  = var.project_id
}

# Generate secure password for database
resource "random_password" "db_password" {
  length  = 32
  special = true
}

# Store password in Secret Manager
resource "google_secret_manager_secret" "db_password" {
  secret_id = "agent-db-password-${var.environment}"
  project   = var.project_id

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "db_password_version" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = random_password.db_password.result
}

# VPC Network for private Cloud SQL access
resource "google_compute_network" "agent_network" {
  name                    = "agent-network-${var.environment}"
  auto_create_subnetworks = false
  project                 = var.project_id
}

resource "google_compute_subnetwork" "agent_subnet" {
  name          = "agent-subnet-${var.environment}"
  ip_cidr_range = "10.0.0.0/24"
  region        = var.region
  network       = google_compute_network.agent_network.id
  project       = var.project_id
}

# Private IP allocation for Cloud SQL
resource "google_compute_global_address" "private_ip_address" {
  name          = "agent-sql-private-ip-${var.environment}"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 16
  network       = google_compute_network.agent_network.id
  project       = var.project_id
}

# VPC peering for private Cloud SQL connection
resource "google_service_networking_connection" "private_vpc_connection" {
  network                 = google_compute_network.agent_network.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_ip_address.name]
}

# Pub/Sub Topic - Eventing/Autonomy
# Enables async communication between agents and downstream services
resource "google_pubsub_topic" "agent_events" {
  name    = "agent-result-ready-${var.environment}"
  project = var.project_id

  message_retention_duration = "86400s" # 24 hours

  labels = {
    environment = var.environment
    purpose     = "agent-autonomy"
  }
}

# Pub/Sub Subscription for event consumers
resource "google_pubsub_subscription" "agent_events_subscription" {
  name    = "agent-events-sub-${var.environment}"
  topic   = google_pubsub_topic.agent_events.name
  project = var.project_id

  ack_deadline_seconds = 20

  expiration_policy {
    ttl = "2678400s" # 31 days
  }

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }
}

# Service Account for Cloud Run Job
resource "google_service_account" "agent_runner" {
  account_id   = "agent-runner-${var.environment}"
  display_name = "Agent Runner Service Account"
  project      = var.project_id
}

# IAM: Cloud SQL Client permissions
resource "google_project_iam_member" "agent_sql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.agent_runner.email}"
}

# IAM: Pub/Sub Publisher permissions
resource "google_project_iam_member" "agent_pubsub_publisher" {
  project = var.project_id
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.agent_runner.email}"
}

# IAM: Secret Manager accessor
resource "google_project_iam_member" "agent_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.agent_runner.email}"
}

# Cloud Run Job - Scheduled Execution
# Runs the persistence agent as a containerized job
resource "google_cloud_run_v2_job" "persistence_worker" {
  name     = "aican-persistence-worker-${var.environment}"
  location = var.region
  project  = var.project_id

  template {
    template {
      service_account = google_service_account.agent_runner.email

      containers {
        image = var.image_url

        env {
          name  = "GCP_PROJECT_ID"
          value = var.project_id
        }

        env {
          name  = "CLOUD_SQL_CONNECTION_NAME"
          value = google_sql_database_instance.agent_state_db.connection_name
        }

        env {
          name  = "GCP_PROJECT_ID"
          value = var.gcp_project_id
        }

        env {
          name  = "AGENT_ID"
          value = "h62-persistence-reference"
        }

        # Resource requests
        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }
      }
    }
  }
}

# ============================================================================
# 3. EVENTING LAYER: Pub/Sub Topics (Agent Communication)
# ============================================================================

resource "google_pubsub_topic" "agent_result_ready" {
  name = "agent_result_ready"

  labels = {
    environment = "production"
    system      = "h62-persistence"
  }
}

resource "google_pubsub_subscription" "agent_result_subscription" {
  name   = "agent_result_ready_sub"
  topic  = google_pubsub_topic.agent_result_ready.name
  ack_deadline = 60

  push_config {
    # This would point to downstream service (e.g., analytics pipeline)
    push_endpoint = var.result_webhook_endpoint
  }
}

# ============================================================================
# 4. SCHEDULING: Cloud Scheduler (Triggers Cloud Run Jobs)
# ============================================================================

resource "google_cloud_scheduler_job" "autonomy_trigger" {
  name             = "aican-persistence-agent-trigger"
  description      = "Daily trigger for H62 persistence agent"
  schedule         = var.agent_schedule  # e.g., "0 2 * * *" (2 AM daily)
  time_zone        = "UTC"
  attempt_deadline = "3600s"
  region           = var.gcp_region

  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_v2_job.persistence_worker.uri}/executions"

    oidc_token {
      service_account_email = google_service_account.agent_executor.email
    }
  }

  depends_on = [google_cloud_run_v2_job.persistence_worker]
}

# ============================================================================
# VARIABLES
# ============================================================================

variable "gcp_project_id" {
  type        = string
  description = "GCP Project ID"
}

variable "gcp_region" {
  type        = string
  default     = "us-central1"
  description = "GCP region for resources"
}

variable "agent_image_url" {
  type        = string
  description = "Docker image URL for the persistence agent (e.g., gcr.io/project/image:tag)"
}

variable "agent_schedule" {
  type        = string
  default     = "0 2 * * *"
  description = "Cron schedule for agent execution (default: 2 AM UTC daily)"
}

variable "result_webhook_endpoint" {
  type        = string
  description = "Webhook URL for Pub/Sub to push results (downstream consumer)"
}

# ============================================================================
# OUTPUTS
# ============================================================================

output "cloud_sql_connection_name" {
  value       = google_sql_database_instance.agent_state_db.connection_name
  description = "Cloud SQL connection name for agents"
}

output "cloud_sql_private_ip" {
  value       = google_sql_database_instance.agent_state_db.private_ip_address
  description = "Cloud SQL private IP address"
}

output "cloud_run_job_name" {
  value       = google_cloud_run_v2_job.persistence_worker.name
  description = "Cloud Run Job name"
}

output "cloud_scheduler_job_name" {
  value       = google_cloud_scheduler_job.autonomy_trigger.name
  description = "Cloud Scheduler job name"
}

output "pubsub_topic_name" {
  value       = google_pubsub_topic.agent_result_ready.name
  description = "Pub/Sub topic for agent results"
          name  = "DB_NAME"
          value = google_sql_database.agent_state.name
        }

        env {
          name  = "DB_USER"
          value = google_sql_user.agent_user.name
        }

        env {
          name = "DB_PASSWORD"
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.db_password.secret_id
              version = "latest"
            }
          }
        }

        env {
          name  = "PUBSUB_TOPIC_NAME"
          value = google_pubsub_topic.agent_events.name
        }

        env {
          name  = "ENVIRONMENT"
          value = var.environment
        }

        resources {
          limits = {
            cpu    = "1"
            memory = "512Mi"
          }
        }
      }

      timeout = "3600s" # 1 hour max execution
      max_retries = 3

      vpc_access {
        network_interfaces {
          network    = google_compute_network.agent_network.id
          subnetwork = google_compute_subnetwork.agent_subnet.id
        }
      }
    }
  }

  labels = {
    environment = var.environment
    purpose     = "h62-persistence"
  }
}

# Cloud Scheduler - Periodic Agent Execution (Optional)
resource "google_cloud_scheduler_job" "agent_trigger" {
  name             = "trigger-persistence-agent-${var.environment}"
  description      = "Periodic trigger for autonomous agent execution"
  schedule         = "0 */6 * * *" # Every 6 hours
  time_zone        = "UTC"
  project          = var.project_id
  region           = var.region
  attempt_deadline = "320s"

  retry_config {
    retry_count = 3
  }

  http_target {
    http_method = "POST"
    uri         = "https://${var.region}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${var.project_id}/jobs/${google_cloud_run_v2_job.persistence_worker.name}:run"

    oauth_token {
      service_account_email = google_service_account.agent_runner.email
    }
  }
}

# Outputs
output "cloud_sql_connection_name" {
  description = "Cloud SQL connection name for agents"
  value       = google_sql_database_instance.agent_state_db.connection_name
}

output "pubsub_topic_name" {
  description = "Pub/Sub topic for agent events"
  value       = google_pubsub_topic.agent_events.name
}

output "cloud_run_job_name" {
  description = "Cloud Run Job name"
  value       = google_cloud_run_v2_job.persistence_worker.name
}

output "service_account_email" {
  description = "Service account for agent execution"
  value       = google_service_account.agent_runner.email
}

output "database_name" {
  description = "Agent state database name"
  value       = google_sql_database.agent_state.name
}
