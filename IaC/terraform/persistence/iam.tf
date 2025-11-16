# ============================================================================
# H62 Persistence Layer - IAM Configuration
# Authority: CC (Claude Code) executing GG directive
# Pattern: Least privilege access with IAM authentication
# ============================================================================

# --- SERVICE ACCOUNT FOR AGENT EXECUTION ---

resource "google_service_account" "agent_executor" {
  account_id   = "aican-agent-executor-${var.environment}"
  display_name = "AiCan Autonomous Agent Executor (${var.environment})"
  description  = "Service account for persistent autonomous agents"
}

# --- CLOUD SQL IAM BINDINGS ---

resource "google_project_iam_member" "agent_cloudsql_client" {
  project = var.gcp_project
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

# Grant IAM database user access
resource "google_sql_user" "agent_iam_user" {
  name     = trimsuffix(google_service_account.agent_executor.email, ".gserviceaccount.com")
  instance = google_sql_database_instance.agent_state.name
  type     = "CLOUD_IAM_SERVICE_ACCOUNT"
}

# --- PUB/SUB IAM BINDINGS ---

resource "google_pubsub_topic_iam_member" "agent_publisher" {
  project = var.gcp_project
  topic   = google_pubsub_topic.agent_triggers.name
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

resource "google_pubsub_subscription_iam_member" "agent_subscriber" {
  project      = var.gcp_project
  subscription = google_pubsub_subscription.agent_trigger_sub.name
  role         = "roles/pubsub.subscriber"
  member       = "serviceAccount:${google_service_account.agent_executor.email}"
}

# --- CLOUD STORAGE IAM BINDINGS ---

resource "google_storage_bucket_iam_member" "agent_results_writer" {
  bucket = google_storage_bucket.agent_results.name
  role   = "roles/storage.objectCreator"
  member = "serviceAccount:${google_service_account.agent_executor.email}"
}

resource "google_storage_bucket_iam_member" "agent_logs_writer" {
  bucket = google_storage_bucket.agent_logs.name
  role   = "roles/storage.objectCreator"
  member = "serviceAccount:${google_service_account.agent_executor.email}"
}

# --- CLOUD RUN IAM BINDINGS ---

resource "google_project_iam_member" "agent_run_invoker" {
  project = var.gcp_project
  role    = "roles/run.invoker"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

# --- LOGGING IAM BINDINGS ---

resource "google_project_iam_member" "agent_log_writer" {
  project = var.gcp_project
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}

# --- MONITORING IAM BINDINGS ---

resource "google_project_iam_member" "agent_metric_writer" {
  project = var.gcp_project
  role    = "roles/monitoring.metricWriter"
  member  = "serviceAccount:${google_service_account.agent_executor.email}"
}
