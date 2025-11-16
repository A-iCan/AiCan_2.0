#!/usr/bin/env bash
#
# setup_mlops_bigquery.sh
#
# Creates BigQuery dataset and table for MLOps agent run tracing
#
# Based on:
# - Google Cloud Agent Engine tracing best practices
# - AWS Bedrock AgentCore observability patterns
# - Enterprise MLOps data plane requirements
#
# Usage:
#   ./scripts/setup_mlops_bigquery.sh
#
# Environment Variables:
#   GCP_PROJECT_ID: Google Cloud project ID (default: gen-lang-client-0749691400)
#   MLOPS_DATASET_ID: BigQuery dataset name (default: aican_mlops)
#   MLOPS_TABLE_ID: BigQuery table name (default: agent_runs)
#
# Authority: CC (Claude Code)
# SOP Version: v25.1
# Priority: P1

set -euo pipefail

# --- Configuration ---

PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0749691400}"
DATASET_ID="${MLOPS_DATASET_ID:-aican_mlops}"
TABLE_ID="${MLOPS_TABLE_ID:-agent_runs}"
TABLE_FULL_ID="${PROJECT_ID}:${DATASET_ID}.${TABLE_ID}"

# Color output for readability
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# --- Helper Functions ---

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_bq_cli() {
    if ! command -v bq &> /dev/null; then
        log_error "bq CLI not found. Please install Google Cloud SDK."
        log_info "Install: https://cloud.google.com/sdk/docs/install"
        exit 1
    fi
    log_success "bq CLI is installed"
}

check_gcloud_auth() {
    if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" &> /dev/null; then
        log_error "No active gcloud authentication found."
        log_info "Run: gcloud auth login"
        exit 1
    fi
    local active_account=$(gcloud auth list --filter=status:ACTIVE --format="value(account)")
    log_success "Authenticated as: $active_account"
}

# --- Main Execution ---

main() {
    log_info "Starting MLOps BigQuery Setup"
    echo ""
    log_info "Configuration:"
    log_info "  Project ID:  ${PROJECT_ID}"
    log_info "  Dataset ID:  ${DATASET_ID}"
    log_info "  Table ID:    ${TABLE_ID}"
    log_info "  Full Table:  ${TABLE_FULL_ID}"
    echo ""

    # Step 1: Check prerequisites
    log_info "Step 1/4: Checking prerequisites..."
    check_bq_cli
    check_gcloud_auth
    echo ""

    # Step 2: Create dataset
    log_info "Step 2/4: Creating BigQuery dataset..."
    if bq --project_id="${PROJECT_ID}" ls -d "${DATASET_ID}" &> /dev/null; then
        log_warning "Dataset ${DATASET_ID} already exists. Skipping creation."
    else
        bq --project_id="${PROJECT_ID}" mk \
            --dataset \
            --location=US \
            --description="MLOps data plane for autonomous agent tracing and cost monitoring" \
            "${DATASET_ID}"
        log_success "Created dataset: ${DATASET_ID}"
    fi
    echo ""

    # Step 3: Define schema
    log_info "Step 3/4: Defining agent_runs table schema..."

    # Create schema as JSON (aligned with AgentRunRecord in bigquery_logger.py)
    SCHEMA_JSON=$(cat <<'EOF'
[
  {"name": "task_id", "type": "STRING", "mode": "REQUIRED", "description": "Unique ID for the orchestration run (Idempotency Key)."},
  {"name": "task_type", "type": "STRING", "mode": "REQUIRED", "description": "High-level task executed (e.g., MLOPS_WEEKLY_REVIEW)."},
  {"name": "status", "type": "STRING", "mode": "REQUIRED", "description": "Final status: SUCCESS, ERROR, COST_GUARDRAIL_BREACHED."},
  {"name": "cost_guardrail_status", "type": "STRING", "mode": "REQUIRED", "description": "Status of the H61 cost check: COMPLIANT, BREACHED, NOT_CHECKED."},
  {"name": "cost_usd", "type": "FLOAT", "mode": "NULLABLE", "description": "Total estimated LLM cost for this run."},
  {"name": "duration_ms", "type": "INT64", "mode": "REQUIRED", "description": "Total wall-clock time of the run."},
  {"name": "agents_used", "type": "STRING", "mode": "REPEATED", "description": "List of agents/sub-agents invoked (e.g., H61Cost, ProductAgent)."},
  {"name": "models_used", "type": "STRING", "mode": "REPEATED", "description": "List of all LLM models used."},
  {"name": "trigger_source", "type": "STRING", "mode": "REQUIRED", "description": "Origin of the task: SCHEDULED_CRON, TEAM_BUS_ISSUE_525, etc."},
  {"name": "started_at_ms", "type": "INT64", "mode": "REQUIRED", "description": "Unix timestamp (ms) when orchestration began."},
  {"name": "finished_at_ms", "type": "INT64", "mode": "NULLABLE", "description": "Unix timestamp (ms) when orchestration ended."},
  {"name": "error_message", "type": "STRING", "mode": "NULLABLE", "description": "Structured error/exception message."},
  {"name": "payload_digest", "type": "STRING", "mode": "NULLABLE", "description": "Truncated input payload for audit context."},
  {"name": "trace_url", "type": "STRING", "mode": "NULLABLE", "description": "URL to the Cloud Trace view for this run."}
]
EOF
)

    # Write schema to temporary file
    SCHEMA_FILE=$(mktemp)
    echo "${SCHEMA_JSON}" > "${SCHEMA_FILE}"
    log_success "Schema definition created"
    echo ""

    # Step 4: Create table with time partitioning and clustering
    log_info "Step 4/4: Creating agent_runs table..."
    if bq --project_id="${PROJECT_ID}" show "${TABLE_FULL_ID}" &> /dev/null; then
        log_warning "Table ${TABLE_FULL_ID} already exists. Skipping creation."
    else
        # Create table with:
        # - Time partitioning on started_at_ms (cost optimization)
        # - Clustering on task_type, status (query optimization)
        bq --project_id="${PROJECT_ID}" mk \
            --table \
            --schema="${SCHEMA_FILE}" \
            --time_partitioning_field=started_at_ms \
            --time_partitioning_type=DAY \
            --clustering_fields=task_type,status \
            --description="Agent run tracing for MLOps observability and cost monitoring" \
            "${TABLE_FULL_ID}"
        log_success "Created table: ${TABLE_FULL_ID}"
    fi

    # Clean up
    rm -f "${SCHEMA_FILE}"
    echo ""

    # Step 5: Verify table structure
    log_info "Verifying table structure..."
    bq --project_id="${PROJECT_ID}" show --schema --format=prettyjson "${TABLE_FULL_ID}" | head -20
    echo ""

    # Final summary
    log_success "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log_success "MLOps BigQuery Setup Complete!"
    log_success "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    log_info "Next Steps:"
    echo ""
    echo "1. Test the setup with Python:"
    echo "   ${BLUE}cd /home/user/AiCan_2.0${NC}"
    echo "   ${BLUE}python3 -m aican.mlops.bigquery_logger${NC}"
    echo ""
    echo "2. Query recent agent runs:"
    echo "   ${BLUE}bq query --use_legacy_sql=false '${NC}"
    echo "   ${BLUE}  SELECT task_id, task_type, status, duration_ms, cost_usd${NC}"
    echo "   ${BLUE}  FROM \`${TABLE_FULL_ID}\`${NC}"
    echo "   ${BLUE}  ORDER BY started_at_ms DESC${NC}"
    echo "   ${BLUE}  LIMIT 10'${NC}"
    echo ""
    echo "3. Monitor costs (H61 guardrail):"
    echo "   ${BLUE}bq query --use_legacy_sql=false '${NC}"
    echo "   ${BLUE}  SELECT${NC}"
    echo "   ${BLUE}    DATE(TIMESTAMP_MILLIS(started_at_ms)) as date,${NC}"
    echo "   ${BLUE}    COUNT(*) as run_count,${NC}"
    echo "   ${BLUE}    SUM(cost_usd) as total_cost_usd${NC}"
    echo "   ${BLUE}  FROM \`${TABLE_FULL_ID}\`${NC}"
    echo "   ${BLUE}  GROUP BY date${NC}"
    echo "   ${BLUE}  ORDER BY date DESC${NC}"
    echo "   ${BLUE}  LIMIT 7'${NC}"
    echo ""
    log_info "Documentation: docs/mlops/BIGQUERY_TRACING.md (to be created)"
    echo ""
}

# Execute main function
main "$@"
