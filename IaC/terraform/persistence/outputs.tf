# ============================================================================
# H62 Persistence Layer - Outputs
# Authority: CC (Claude Code) executing GG directive
# ============================================================================

output "db_connection_name" {
  description = "Cloud SQL connection name for agent services"
  value       = google_sql_database_instance.agent_state.connection_name
}

output "db_instance_name" {
  description = "Cloud SQL instance name"
  value       = google_sql_database_instance.agent_state.name
}

output "db_private_ip" {
  description = "Private IP address of Cloud SQL instance"
  value       = google_sql_database_instance.agent_state.private_ip_address
}

output "pubsub_topic_id" {
  description = "Pub/Sub topic ID for agent triggers"
  value       = google_pubsub_topic.agent_triggers.id
}

output "pubsub_subscription_id" {
  description = "Pub/Sub subscription ID for agent triggers"
  value       = google_pubsub_subscription.agent_trigger_sub.id
}

output "agent_executor_email" {
  description = "Service account email for agent execution"
  value       = google_service_account.agent_executor.email
}

output "vpc_connector_id" {
  description = "VPC Serverless Connector ID for Cloud Run"
  value       = google_vpc_access_connector.serverless_connector.id
}

output "agent_results_bucket" {
  description = "GCS bucket for agent results"
  value       = google_storage_bucket.agent_results.name
}

output "agent_logs_bucket" {
  description = "GCS bucket for agent logs"
  value       = google_storage_bucket.agent_logs.name
}

output "h61_scheduler_job" {
  description = "H61 Lead Scoring scheduler job name"
  value       = google_cloud_scheduler_job.h61_lead_scoring.name
}

output "hourly_autonomy_scheduler_job" {
  description = "Hourly autonomy trigger scheduler job name"
  value       = google_cloud_scheduler_job.hourly_autonomy_trigger.name
}
