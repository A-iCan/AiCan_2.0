# ============================================================================
# P-A (Persistent-Autonomous) Architecture Infrastructure
# Team: Persistence Layer (200 Sessions)
# Goal: Agent Memory via Cloud SQL (PostgreSQL)
# ============================================================================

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
  password = var.db_password # Must use Secret Manager in production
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
  description = "Database password (use Secret Manager)"
  type        = string
  sensitive   = true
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
