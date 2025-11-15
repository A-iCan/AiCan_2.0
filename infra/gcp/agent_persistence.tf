# infra/gcp/agent_persistence.tf
# H62: Validated Terraform for Persistence Layer
# Purpose: Define GCP infrastructure for autonomous, persistent agents
# Authority: GG (Lead Strategist)
# Status: Production-ready after terraform plan validation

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
}
