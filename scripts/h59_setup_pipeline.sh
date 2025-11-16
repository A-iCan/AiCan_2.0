#!/bin/bash
# ==============================================================================
# H59 Product Agent - BigQuery Pipeline Setup
# ==============================================================================
# Purpose: Create BigQuery tables and monitoring infrastructure for H59 experiment
# Usage: ./scripts/h59_setup_pipeline.sh [PROJECT_ID]
# Requirements: gcloud CLI with BigQuery API enabled
# ==============================================================================

set -e

# Configuration
PROJECT_ID="${1:-aican-prod}"
DATASET_ID="experiments"
TABLE_ID="h59_metrics"
LOCATION="us-central1"

echo "🚀 H59 Product Agent - Pipeline Setup"
echo "================================================"
echo "Project: ${PROJECT_ID}"
echo "Dataset: ${DATASET_ID}"
echo "Table: ${TABLE_ID}"
echo "================================================"

# Check prerequisites
echo ""
echo "1️⃣ Checking prerequisites..."
if ! command -v gcloud &> /dev/null; then
    echo "❌ ERROR: gcloud CLI not found. Install from https://cloud.google.com/sdk/docs/install"
    exit 1
fi

echo "✅ gcloud CLI found"

# Set project
echo ""
echo "2️⃣ Setting GCP project..."
gcloud config set project "${PROJECT_ID}" || {
    echo "❌ ERROR: Failed to set project ${PROJECT_ID}"
    echo "   Make sure the project exists and you have access"
    exit 1
}

echo "✅ Project set to ${PROJECT_ID}"

# Create dataset if not exists
echo ""
echo "3️⃣ Creating dataset ${DATASET_ID}..."
bq ls "${PROJECT_ID}:${DATASET_ID}" &>/dev/null || {
    echo "   Dataset doesn't exist, creating..."
    bq mk \
        --dataset \
        --location="${LOCATION}" \
        --description="AiCan ADSM Experiment Metrics" \
        "${PROJECT_ID}:${DATASET_ID}" || {
        echo "❌ ERROR: Failed to create dataset"
        exit 1
    }
    echo "✅ Dataset created"
}

echo "✅ Dataset ${DATASET_ID} ready"

# Create H59 metrics table
echo ""
echo "4️⃣ Creating H59 metrics table..."
bq mk \
    --table \
    --description="H59 Product Agent Offer Generation Metrics" \
    --time_partitioning_field="timestamp" \
    --time_partitioning_type="DAY" \
    --time_partitioning_expiration="31536000" \
    "${PROJECT_ID}:${DATASET_ID}.${TABLE_ID}" \
    <(cat <<'EOF'
[
    {"name": "timestamp", "type": "TIMESTAMP", "mode": "REQUIRED", "description": "Metric collection timestamp"},
    {"name": "experiment_id", "type": "STRING", "mode": "REQUIRED", "description": "Experiment ID (H59-PRODUCT-OFFER-GENERATION)"},
    {"name": "variant_name", "type": "STRING", "mode": "REQUIRED", "description": "Variant name (gemini-pro-v1-offer, gemini-flash-v1-offer)"},
    {"name": "lead_id", "type": "STRING", "mode": "REQUIRED", "description": "Unique lead identifier"},
    {"name": "offer_tier", "type": "STRING", "mode": "NULLABLE", "description": "Recommended tier (lite, pro, ultimate)"},
    {"name": "generation_latency_ms", "type": "INTEGER", "mode": "REQUIRED", "description": "Time to generate offer in milliseconds"},
    {"name": "token_cost_usd", "type": "FLOAT", "mode": "REQUIRED", "description": "AI cost in USD"},
    {"name": "offer_quality_score", "type": "FLOAT", "mode": "NULLABLE", "description": "Human-evaluated quality score 0-1"},
    {"name": "conversion_result", "type": "BOOLEAN", "mode": "NULLABLE", "description": "Did the lead convert to customer?"},
    {"name": "conversion_value_usd", "type": "FLOAT", "mode": "NULLABLE", "description": "Deal value if converted"},
    {"name": "time_to_close_days", "type": "INTEGER", "mode": "NULLABLE", "description": "Days from offer to close"},
    {"name": "model_used", "type": "STRING", "mode": "REQUIRED", "description": "AI model used (gemini-pro, gemini-1.5-flash)"},
    {"name": "cache_hit", "type": "BOOLEAN", "mode": "REQUIRED", "description": "Was prompt cache used?"},
    {"name": "tokens_input", "type": "INTEGER", "mode": "REQUIRED", "description": "Input tokens consumed"},
    {"name": "tokens_output", "type": "INTEGER", "mode": "REQUIRED", "description": "Output tokens generated"},
    {"name": "lead_qualification", "type": "STRING", "mode": "NULLABLE", "description": "Lead score tier (hot, warm, cold)"},
    {"name": "lead_score", "type": "INTEGER", "mode": "NULLABLE", "description": "BANT lead score 0-100"},
    {"name": "pii_redacted", "type": "BOOLEAN", "mode": "REQUIRED", "description": "PII redaction flag for compliance"}
]
EOF
) || {
    echo "⚠️  Table may already exist, checking..."
    bq show "${PROJECT_ID}:${DATASET_ID}.${TABLE_ID}" &>/dev/null && {
        echo "✅ Table already exists"
    } || {
        echo "❌ ERROR: Failed to create table"
        exit 1
    }
}

echo "✅ H59 metrics table ready"

# Create summary view for dashboards
echo ""
echo "5️⃣ Creating summary view for monitoring..."
bq query \
    --project_id="${PROJECT_ID}" \
    --use_legacy_sql=false \
    --replace \
    --destination_table="${PROJECT_ID}:${DATASET_ID}.h59_summary_view" \
<<'EOF'
CREATE OR REPLACE VIEW `experiments.h59_summary_view` AS
SELECT
    DATE(timestamp) as date,
    variant_name,
    COUNT(*) as total_offers,
    AVG(generation_latency_ms) as avg_latency_ms,
    MAX(generation_latency_ms) as p95_latency_ms,
    AVG(token_cost_usd) as avg_cost_usd,
    SUM(token_cost_usd) as total_cost_usd,
    AVG(offer_quality_score) as avg_quality_score,
    COUNTIF(conversion_result = TRUE) as conversions,
    SAFE_DIVIDE(COUNTIF(conversion_result = TRUE), COUNT(*)) as conversion_rate,
    SUM(conversion_value_usd) as total_revenue_usd,
    COUNTIF(cache_hit = TRUE) as cache_hits,
    SAFE_DIVIDE(COUNTIF(cache_hit = TRUE), COUNT(*)) as cache_hit_rate,
    AVG(lead_score) as avg_lead_score
FROM `experiments.h59_metrics`
GROUP BY date, variant_name
ORDER BY date DESC, variant_name;
EOF

echo "✅ Summary view created"

# Create alert monitoring query
echo ""
echo "6️⃣ Creating alert monitoring query..."
cat > /tmp/h59_alert_query.sql <<'EOF'
-- H59 Alert Monitoring Query
-- Run this query to check for guardrail violations and performance issues

WITH recent_metrics AS (
    SELECT *
    FROM `experiments.h59_metrics`
    WHERE timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR)
)

SELECT
    'Guardrail Violations' as alert_type,
    COUNT(*) as count,
    ARRAY_AGG(
        STRUCT(
            lead_id,
            generation_latency_ms,
            token_cost_usd,
            model_used
        )
        LIMIT 10
    ) as examples
FROM recent_metrics
WHERE
    generation_latency_ms > 10000  -- >10s latency
    OR token_cost_usd > 0.50       -- >$0.50 cost
HAVING count > 0

UNION ALL

SELECT
    'Low Conversion Rate' as alert_type,
    COUNT(*) as total_offers,
    ARRAY_AGG(
        STRUCT(
            variant_name,
            SAFE_DIVIDE(
                COUNTIF(conversion_result = TRUE),
                COUNT(*)
            ) as conversion_rate
        )
    ) as variant_rates
FROM recent_metrics
GROUP BY variant_name
HAVING SAFE_DIVIDE(COUNTIF(conversion_result = TRUE), COUNT(*)) < 0.20  -- <20% conversion

UNION ALL

SELECT
    'High Cost' as alert_type,
    COUNT(*) as count,
    [STRUCT(
        SUM(token_cost_usd) as total_cost_usd,
        AVG(token_cost_usd) as avg_cost_usd
    )] as cost_details
FROM recent_metrics
HAVING SUM(token_cost_usd) > 10.0;  -- >$10/hour spend
EOF

echo "✅ Alert query saved to /tmp/h59_alert_query.sql"

# Print success summary
echo ""
echo "================================================"
echo "✅ H59 Pipeline Setup Complete!"
echo "================================================"
echo ""
echo "📊 Resources Created:"
echo "   • Dataset: ${PROJECT_ID}:${DATASET_ID}"
echo "   • Table: ${TABLE_ID} (partitioned by day, 365-day retention)"
echo "   • View: h59_summary_view (for dashboards)"
echo "   • Alert Query: /tmp/h59_alert_query.sql"
echo ""
echo "📝 Next Steps:"
echo "   1. Configure streaming export in product_agent_h59.py"
echo "   2. Set up Cloud Monitoring dashboards"
echo "   3. Configure PagerDuty/Slack alerts"
echo "   4. Run validation test: python3 -m pytest tests/test_product_agent_h59.py"
echo ""
echo "📈 View Metrics:"
echo "   bq query --use_legacy_sql=false 'SELECT * FROM \`${PROJECT_ID}.${DATASET_ID}.h59_summary_view\` LIMIT 10'"
echo ""
echo "🚨 Run Alert Check:"
echo "   bq query --use_legacy_sql=false < /tmp/h59_alert_query.sql"
echo ""
echo "================================================"
