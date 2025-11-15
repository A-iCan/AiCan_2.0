# ============================================================================
# H62 Persistence Layer - Core Infrastructure
# Authority: CC (Claude Code) executing GG directive
# Architecture: Salesforce Agentforce-inspired persistent state layer
# ============================================================================

# --- 1. VPC NETWORK FOR PRIVATE CONNECTIVITY ---

resource "google_compute_network" "agent_vpc" {
  name                    = "aican-agent-vpc-${var.environment}"
  auto_create_subnetworks = false
}

resource "google_compute_global_address" "private_ip_range" {
  name          = "aican-private-ip-${var.environment}"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 16
  network       = google_compute_network.agent_vpc.id
}

resource "google_service_networking_connection" "private_vpc_connection" {
  network                 = google_compute_network.agent_vpc.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_ip_range.name]
}

# VPC Serverless Connector for Cloud Run → Cloud SQL
resource "google_vpc_access_connector" "serverless_connector" {
  name          = "aican-connector-${var.environment}"
  region        = var.gcp_region
  network       = google_compute_network.agent_vpc.name
  ip_cidr_range = var.vpc_connector_cidr
}

# --- 2. CLOUD SQL - PERSISTENT STATE STORAGE ---

resource "google_sql_database_instance" "agent_state" {
  name             = "aican-agent-state-${var.environment}"
  database_version = "POSTGRES_15"
  region           = var.gcp_region

  settings {
    tier              = var.db_tier
    availability_type = var.environment == "prod" ? "REGIONAL" : "ZONAL"
    disk_size         = 10  # GB - will auto-increase
    disk_type         = "PD_SSD"

    # Backup Configuration (Production-grade)
    backup_configuration {
      enabled                        = true
      start_time                     = "03:00"
      point_in_time_recovery_enabled = var.environment == "prod"
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 7
      }
    }

    # Network Configuration
    ip_configuration {
      ipv4_enabled    = false  # Private IP only
      private_network = google_compute_network.agent_vpc.id
      require_ssl     = true
    }

    # IAM Authentication (Best Practice)
    database_flags {
      name  = "cloudsql.iam_authentication"
      value = "on"
    }

    database_flags {
      name  = "max_connections"
      value = var.max_connections
    }

    # Maintenance Window
    maintenance_window {
      day          = 7  # Sunday
      hour         = 3  # 3 AM
      update_track = "stable"
    }
  }

  deletion_protection = var.enable_deletion_protection

  depends_on = [google_service_networking_connection.private_vpc_connection]
}

resource "google_sql_database" "agent_state_db" {
  name     = "agent_state"
  instance = google_sql_database_instance.agent_state.name
}

# --- 3. PUB/SUB - EVENT-DRIVEN AUTONOMY ---

resource "google_pubsub_topic" "agent_triggers" {
  name = "aican-agent-triggers-${var.environment}"

  message_retention_duration = "86400s"  # 24 hours

  schema_settings {
    schema   = google_pubsub_schema.agent_trigger_schema.id
    encoding = "JSON"
  }
}

resource "google_pubsub_schema" "agent_trigger_schema" {
  name       = "agent-trigger-schema-${var.environment}"
  type       = "AVRO"
  definition = jsonencode({
    type = "record"
    name = "AgentTrigger"
    fields = [
      {
        name = "agent_id"
        type = "string"
      },
      {
        name = "agent_type"
        type = "string"
      },
      {
        name = "hypothesis"
        type = "string"
      },
      {
        name = "priority"
        type = "string"
      },
      {
        name = "correlation_id"
        type = "string"
      }
    ]
  })
}

resource "google_pubsub_topic" "agent_deadletter" {
  name = "aican-agent-deadletter-${var.environment}"
}

resource "google_pubsub_subscription" "agent_trigger_sub" {
  name  = "aican-agent-trigger-sub-${var.environment}"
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

  expiration_policy {
    ttl = ""  # Never expire
  }
}

# --- 4. CLOUD STORAGE - ARTIFACT PERSISTENCE ---

resource "google_storage_bucket" "agent_results" {
  name          = "aican-agent-results-${var.environment}"
  location      = var.gcp_region
  storage_class = "STANDARD"

  uniform_bucket_level_access = true

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      age = 90  # Days
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_storage_bucket" "agent_logs" {
  name          = "aican-agent-logs-${var.environment}"
  location      = var.gcp_region
  storage_class = "STANDARD"

  uniform_bucket_level_access = true

  lifecycle_rule {
    condition {
      age = 30  # Days
    }
    action {
      type = "Delete"
    }
  }
}
