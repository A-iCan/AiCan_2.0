# IaC Blueprint: Agent Persistence and Autonomy Layer
# Goal: Enable persistent, scheduled agents using Cloud Run Jobs and Cloud SQL
# Authority: GG (Lead Strategist)
# Date: 2025-11-15

terraform {
  required_version = ">= 1.0"
}

# 1. Cloud SQL Instance for Persistent Agent State
resource "google_sql_database_instance" "agent_state_db" {
  name             = "aican-agent-state"
  database_version = "POSTGRES_15"
  region           = var.gcp_region

  settings {
    tier = "db-f1-micro"

    backup_configuration {
      enabled = true
    }

    database_flags {
      name  = "cloudsql_iam_authentication"
      value = "on"
    }
  }
}

resource "google_sql_database" "agent_state" {
  name     = "agent_state"
  instance = google_sql_database_instance.agent_state_db.name
}

# 2. Cloud Run Job for Scheduled Autonomy
resource "google_cloud_run_job" "scheduled_autonomy_agent" {
  name     = "scheduled-autonomy-agent"
  location = var.gcp_region

  template {
    spec {
      service_account = google_service_account.agent_executor.email

      containers {
        image = "gcr.io/${var.gcp_project}/aican-autonomy-agent:latest"

        env {
          name  = "AGENT_STATE_DB"
          value = google_sql_database.agent_state.name
        }

        env {
          name  = "GCP_REGION"
          value = var.gcp_region
        }
      }

      timeout = "3600s"
    }
  }

  execution_environment = "gen2"
}

# 3. Cloud Scheduler to trigger autonomy jobs
resource "google_cloud_scheduler_job" "autonomy_trigger" {
  name             = "aican-autonomy-trigger"
  description      = "Triggers periodic autonomous agent execution"
  schedule         = "0 2 * * *"  # 2 AM daily
  time_zone        = "UTC"
  attempt_deadline = "3600s"
  region           = var.gcp_region

  http_target {
    http_method = "POST"
    uri         = google_cloud_run_job.scheduled_autonomy_agent.uri
  }
}

# 4. Service Account for Agent Execution
resource "google_service_account" "agent_executor" {
  account_id   = "aican-autonomy-executor"
  display_name = "AiCan Autonomy Agent Executor"
}

variable "gcp_project" {
  type = string
}

variable "gcp_region" {
  type    = string
  default = "us-central1"
}

output "agent_db_connection_name" {
  value = google_sql_database_instance.agent_state_db.connection_name
}

output "scheduler_job_name" {
  value = google_cloud_scheduler_job.autonomy_trigger.name
}
