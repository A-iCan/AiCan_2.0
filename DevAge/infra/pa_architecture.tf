# ============================================================================
# P-A (Persistent-Autonomous) Architecture Infrastructure
# Team: Persistence Layer (200 Sessions)
# Goal: Agent Memory via Cloud SQL (PostgreSQL)
# ============================================================================

# --- Terraform Configuration ---
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }

  backend "gcs" {
    bucket = "aican-terraform-state"
    prefix = "pa-architecture"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# --- VPC Network for Private SQL Connection ---
resource "google_compute_network" "vpc_network" {
  name                    = "aican-vpc-${var.environment}"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "subnet" {
  name          = "aican-subnet-${var.environment}"
  ip_cidr_range = "10.0.0.0/24"
  region        = var.region
  network       = google_compute_network.vpc_network.id
}

# --- Service Account for Agents ---
resource "google_service_account" "agent_service" {
  account_id   = "agent-service-${var.environment}"
  display_name = "Agent Service Account"
  description  = "Service account for autonomous agents"
}

# Grant Cloud SQL Client permissions
resource "google_project_iam_member" "agent_cloudsql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.agent_service.email}"
}

# Grant Pub/Sub permissions
resource "google_project_iam_member" "agent_pubsub_subscriber" {
  project = var.project_id
  role    = "roles/pubsub.subscriber"
  member  = "serviceAccount:${google_service_account.agent_service.email}"
}

resource "google_project_iam_member" "agent_pubsub_publisher" {
  project = var.project_id
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.agent_service.email}"
}

# Grant Secret Manager access
resource "google_project_iam_member" "agent_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.agent_service.email}"
}

# --- Secret Manager for Database Password ---
resource "google_secret_manager_secret" "db_password" {
  secret_id = "agent-db-password-${var.environment}"

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "db_password_version" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = var.db_password
}

# --- Cloud SQL (PostgreSQL) for Agent State/Memory ---
resource "google_sql_database_instance" "agent_memory" {
  name             = "aican-agent-memory-${var.environment}"
  database_version = "POSTGRES_15"
  region           = var.region

  settings {
    tier              = "db-f1-micro" # Start small, scale as needed
    availability_type = "REGIONAL"    # Multi-zone for production

    backup_configuration {
      enabled            = true
      start_time         = "03:00"
      point_in_time_recovery_enabled = true
    }

    ip_configuration {
      ipv4_enabled    = true
      private_network = google_compute_network.vpc_network.id
      require_ssl     = true
    }

    database_flags {
      name  = "max_connections"
      value = "100"
    }
  }

  deletion_protection = true
}

resource "google_sql_database" "agent_db" {
  name     = "agent_state"
  instance = google_sql_database_instance.agent_memory.name
}

resource "google_sql_user" "agent_user" {
  name     = "agent_service"
  instance = google_sql_database_instance.agent_memory.name
  password = google_secret_manager_secret_version.db_password_version.secret_data
}

# --- Pub/Sub for Event-Driven Autonomy ---
resource "google_pubsub_topic" "agent_triggers" {
  name = "agent-triggers-${var.environment}"

  message_retention_duration = "86400s" # 24 hours
}

resource "google_pubsub_subscription" "agent_trigger_subscription" {
  name  = "agent-trigger-sub-${var.environment}"
  topic = google_pubsub_topic.agent_triggers.name

  ack_deadline_seconds = 60

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.agent_deadletter.id
    max_delivery_attempts = 5
  }
}

resource "google_pubsub_topic" "agent_deadletter" {
  name = "agent-triggers-deadletter-${var.environment}"
}

# --- Cloud Scheduler for Time-Based Autonomy ---
resource "google_cloud_scheduler_job" "h61_lead_scoring" {
  name             = "h61-lead-scoring-${var.environment}"
  description      = "Trigger H61 Lead Scoring Agent hourly"
  schedule         = "0 * * * *" # Every hour
  time_zone        = "America/New_York"
  attempt_deadline = "320s"

  pubsub_target {
    topic_name = google_pubsub_topic.agent_triggers.id
    data       = base64encode(jsonencode({
      agent_type = "lead_scoring"
      hypothesis = "H61"
      priority   = "P1"
    }))
  }

  retry_config {
    retry_count = 3
  }
}

# --- Variables ---
variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "db_password" {
  description = "Database password for initial setup"
  type        = string
  sensitive   = true
}

# --- Cloud Run Service for Scheduler Handler ---
resource "google_cloud_run_v2_service" "scheduler_handler" {
  name     = "agent-scheduler-${var.environment}"
  location = var.region

  template {
    service_account = google_service_account.agent_service.email

    containers {
      image = "gcr.io/${var.project_id}/agent-scheduler:latest"

      env {
        name  = "DB_CONNECTION_NAME"
        value = google_sql_database_instance.agent_memory.connection_name
      }

      env {
        name  = "DB_NAME"
        value = google_sql_database.agent_db.name
      }

      env {
        name  = "DB_USER"
        value = google_sql_user.agent_user.name
      }

      env {
        name  = "ENVIRONMENT"
        value = var.environment
      }

      resources {
        limits = {
          cpu    = "2"
          memory = "1Gi"
        }
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }
  }

  depends_on = [
    google_sql_database_instance.agent_memory,
    google_service_account.agent_service
  ]
}

# Allow Pub/Sub to invoke Cloud Run
resource "google_cloud_run_v2_service_iam_member" "pubsub_invoker" {
  name   = google_cloud_run_v2_service.scheduler_handler.name
  location = google_cloud_run_v2_service.scheduler_handler.location
  role   = "roles/run.invoker"
  member = "serviceAccount:${google_service_account.agent_service.email}"
}

# --- Pub/Sub Push Subscription to Cloud Run ---
resource "google_pubsub_subscription" "agent_trigger_push_subscription" {
  name  = "agent-trigger-push-${var.environment}"
  topic = google_pubsub_topic.agent_triggers.name

  ack_deadline_seconds = 60

  push_config {
    push_endpoint = google_cloud_run_v2_service.scheduler_handler.uri

    oidc_token {
      service_account_email = google_service_account.agent_service.email
    }
  }

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.agent_deadletter.id
    max_delivery_attempts = 5
  }
}

# --- Outputs ---
output "db_connection_name" {
  value       = google_sql_database_instance.agent_memory.connection_name
  description = "Cloud SQL connection name for agent services"
}

output "pubsub_topic_id" {
  value       = google_pubsub_topic.agent_triggers.id
  description = "Pub/Sub topic ID for agent triggers"
}

output "cloud_run_service_url" {
  value       = google_cloud_run_v2_service.scheduler_handler.uri
  description = "Cloud Run service URL for scheduler handler"
}

output "service_account_email" {
  value       = google_service_account.agent_service.email
  description = "Service account email for agents"
}
