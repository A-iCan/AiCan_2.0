# ============================================================================
# H62 Persistence Layer - Cloud Scheduler Configuration
# Authority: CC (Claude Code) executing GG directive
# Pattern: Cloud Scheduler → Pub/Sub → Cloud Run (decoupled)
# ============================================================================

# --- H61 LEAD SCORING AGENT SCHEDULER ---

resource "google_cloud_scheduler_job" "h61_lead_scoring" {
  name             = "h61-lead-scoring-${var.environment}"
  description      = "Trigger H61 Lead Scoring Agent daily at 2 AM UTC"
  schedule         = "0 2 * * *"  # 2 AM daily
  time_zone        = "UTC"
  attempt_deadline = "320s"
  region           = var.gcp_region

  pubsub_target {
    topic_name = google_pubsub_topic.agent_triggers.id
    data = base64encode(jsonencode({
      agent_id       = "h61-lead-scoring"
      agent_type     = "lead_scoring"
      hypothesis     = "H61"
      priority       = "P1"
      correlation_id = "scheduler-h61-${var.environment}"
    }))
  }

  retry_config {
    retry_count = 3
  }
}

# --- HOURLY AUTONOMY TRIGGER (600 Session Pool) ---

resource "google_cloud_scheduler_job" "hourly_autonomy_trigger" {
  name             = "aican-hourly-autonomy-${var.environment}"
  description      = "Trigger autonomous agent pool hourly"
  schedule         = "0 * * * *"  # Every hour
  time_zone        = "UTC"
  attempt_deadline = "320s"
  region           = var.gcp_region

  pubsub_target {
    topic_name = google_pubsub_topic.agent_triggers.id
    data = base64encode(jsonencode({
      agent_id       = "autonomy-orchestrator"
      agent_type     = "orchestrator"
      hypothesis     = "H62"
      priority       = "P0"
      correlation_id = "scheduler-orchestrator-${var.environment}"
    }))
  }

  retry_config {
    retry_count = 3
  }
}

# --- ANALYTICS AGGREGATOR SCHEDULER ---

resource "google_cloud_scheduler_job" "analytics_aggregator" {
  name             = "analytics-aggregator-${var.environment}"
  description      = "Aggregate agent analytics daily at 4 AM UTC"
  schedule         = "0 4 * * *"  # 4 AM daily
  time_zone        = "UTC"
  attempt_deadline = "600s"
  region           = var.gcp_region

  pubsub_target {
    topic_name = google_pubsub_topic.agent_triggers.id
    data = base64encode(jsonencode({
      agent_id       = "analytics-aggregator"
      agent_type     = "analytics"
      hypothesis     = "H62"
      priority       = "P2"
      correlation_id = "scheduler-analytics-${var.environment}"
    }))
  }

  retry_config {
    retry_count = 2
  }
}
