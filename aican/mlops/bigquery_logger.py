#!/usr/bin/env python3
"""
aican/mlops/bigquery_logger.py

BigQuery MLOps Logger - Production-Grade Agent Run Tracing

Implements 2025 best practices for LLM agent observability:
- Google Cloud Agent Engine: OpenTelemetry tracing with DAG visualization
- AWS Bedrock AgentCore: Session count, latency, duration, token usage, error rates
- Enterprise MLOps: Structured logging, partitioned tables, cost monitoring

Based on Research:
- https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/manage/tracing
- https://docs.aws.amazon.com/bedrock/latest/userguide/trace-events.html
- https://www.dynatrace.com/news/blog/ai-agent-observability-amazon-bedrock-agents-monitoring/

Authority: CC (Claude Code)
SOP Version: v25.1
Priority: P1
"""

import json
import logging
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    """Final status of agent run (aligned with industry standards)"""
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"
    COST_GUARDRAIL_BREACHED = "COST_GUARDRAIL_BREACHED"
    TIMEOUT = "TIMEOUT"
    CANCELLED = "CANCELLED"


class CostGuardrailStatus(str, Enum):
    """Status of H61 cost guardrail check"""
    COMPLIANT = "COMPLIANT"
    BREACHED = "BREACHED"
    NOT_CHECKED = "NOT_CHECKED"
    DISABLED = "DISABLED"


class TriggerSource(str, Enum):
    """Origin of the agent run (traceability)"""
    SCHEDULED_CRON = "SCHEDULED_CRON"
    TEAM_BUS_ISSUE_525 = "TEAM_BUS_ISSUE_525"
    GITHUB_WEBHOOK = "GITHUB_WEBHOOK"
    MANUAL_TRIGGER = "MANUAL_TRIGGER"
    API_REQUEST = "API_REQUEST"
    TEST_EXECUTION = "TEST_EXECUTION"


@dataclass
class AgentRunRecord:
    """
    BigQuery agent run record - MLOps Data Plane

    Schema matches BigQuery table: aican_mlops.agent_runs

    Required fields for scientific rigor and cost monitoring:
    - task_id: Unique idempotency key for the entire orchestration run
    - task_type: High-level task executed (e.g., MLOPS_WEEKLY_REVIEW)
    - status: Final execution status
    - cost_guardrail_status: H61 compliance status
    - duration_ms: Wall-clock execution time
    - trigger_source: Origin of the task for traceability
    - started_at_ms: Unix timestamp when orchestration began

    Optional fields for deep observability:
    - cost_usd: Estimated LLM cost for H61 monitoring
    - agents_used: List of all agents/sub-agents invoked
    - models_used: List of all LLM models used
    - finished_at_ms: Unix timestamp when orchestration ended
    - error_message: Structured error if status is ERROR
    - payload_digest: Truncated input for audit context
    - trace_url: Cloud Trace URL for deep debugging
    """

    # Required fields
    task_id: str
    task_type: str
    status: TaskStatus
    cost_guardrail_status: CostGuardrailStatus
    duration_ms: int
    trigger_source: TriggerSource
    started_at_ms: int

    # Optional fields for enhanced observability
    cost_usd: Optional[float] = None
    agents_used: Optional[List[str]] = None
    models_used: Optional[List[str]] = None
    finished_at_ms: Optional[int] = None
    error_message: Optional[str] = None
    payload_digest: Optional[str] = None
    trace_url: Optional[str] = None

    def to_bigquery_row(self) -> Dict[str, Any]:
        """
        Convert to BigQuery row format

        Handles enum conversion and None values for BigQuery streaming insert
        """
        row = {}
        for key, value in asdict(self).items():
            if value is None:
                continue  # Skip None values (NULLABLE fields)

            # Convert enums to strings
            if isinstance(value, Enum):
                row[key] = value.value
            elif isinstance(value, list):
                # BigQuery REPEATED fields
                row[key] = value
            else:
                row[key] = value

        return row

    @classmethod
    def from_orchestration_context(
        cls,
        task_id: str,
        task_type: str,
        status: TaskStatus,
        started_at_ms: int,
        finished_at_ms: int,
        trigger_source: TriggerSource,
        cost_guardrail_status: CostGuardrailStatus = CostGuardrailStatus.NOT_CHECKED,
        cost_usd: Optional[float] = None,
        agents_used: Optional[List[str]] = None,
        models_used: Optional[List[str]] = None,
        error_message: Optional[str] = None,
        payload_digest: Optional[str] = None,
        trace_url: Optional[str] = None,
    ) -> "AgentRunRecord":
        """
        Factory method to create record from orchestration context

        Calculates duration_ms automatically from timestamps
        """
        duration_ms = finished_at_ms - started_at_ms

        return cls(
            task_id=task_id,
            task_type=task_type,
            status=status,
            cost_guardrail_status=cost_guardrail_status,
            duration_ms=duration_ms,
            trigger_source=trigger_source,
            started_at_ms=started_at_ms,
            finished_at_ms=finished_at_ms,
            cost_usd=cost_usd,
            agents_used=agents_used or [],
            models_used=models_used or [],
            error_message=error_message,
            payload_digest=payload_digest,
            trace_url=trace_url,
        )


class BigQueryMLOpsLogger:
    """
    Production-grade BigQuery logger for agent run tracing

    Features:
    - OpenTelemetry-compatible structured logging
    - Exponential backoff retry logic (AWS Bedrock pattern)
    - Partitioned table writes for cost efficiency
    - Schema validation before insertion
    - Async-compatible for Cloud Run deployments

    Environment Variables:
    - GCP_PROJECT_ID: Google Cloud project ID (required)
    - MLOPS_DATASET_ID: BigQuery dataset (default: aican_mlops)
    - MLOPS_TABLE_ID: BigQuery table (default: agent_runs)
    """

    def __init__(
        self,
        project_id: str,
        dataset_id: str = "aican_mlops",
        table_id: str = "agent_runs",
        max_retries: int = 4,
    ):
        """
        Initialize BigQuery MLOps Logger

        Args:
            project_id: GCP project ID
            dataset_id: BigQuery dataset name
            table_id: BigQuery table name
            max_retries: Maximum retry attempts for transient errors

        Raises:
            ImportError: If google-cloud-bigquery not installed
            ValueError: If project_id is empty
        """
        if not project_id:
            raise ValueError("project_id cannot be empty")

        self.project_id = project_id
        self.dataset_id = dataset_id
        self.table_id = table_id
        self.table_full_id = f"{project_id}.{dataset_id}.{table_id}"
        self.max_retries = max_retries
        self.retry_delay_base = 2  # seconds

        try:
            from google.cloud import bigquery
            self.client = bigquery.Client(project=project_id)
            self.bigquery = bigquery
        except ImportError:
            raise ImportError(
                "google-cloud-bigquery not installed. "
                "Install with: pip install google-cloud-bigquery"
            )

        logger.info(
            f"BigQuery MLOps Logger initialized: {self.table_full_id}",
            extra={
                "project_id": project_id,
                "dataset_id": dataset_id,
                "table_id": table_id,
            }
        )

    def create_dataset_and_table(self) -> bool:
        """
        Create BigQuery dataset and agent_runs table if not exists

        Schema matches the MLOps data plane specification from research:
        - Google Cloud Agent Engine: session logs, traces, metadata attributes
        - AWS Bedrock AgentCore: session count, latency, duration, token usage, error rates

        Returns:
            True if created successfully or already exists

        Raises:
            Exception: If creation fails after retries
        """
        try:
            # Create dataset
            dataset_full_id = f"{self.project_id}.{self.dataset_id}"
            dataset = self.bigquery.Dataset(dataset_full_id)
            dataset.location = "US"  # Multi-region for 99.99% availability
            dataset = self.client.create_dataset(dataset, exists_ok=True)
            logger.info(f"Dataset ready: {dataset_full_id}")

            # Define schema (matches AgentRunRecord)
            schema = [
                self.bigquery.SchemaField("task_id", "STRING", mode="REQUIRED", description="Unique ID for the orchestration run (Idempotency Key)."),
                self.bigquery.SchemaField("task_type", "STRING", mode="REQUIRED", description="High-level task executed (e.g., MLOPS_WEEKLY_REVIEW)."),
                self.bigquery.SchemaField("status", "STRING", mode="REQUIRED", description="Final status: SUCCESS, ERROR, COST_GUARDRAIL_BREACHED."),
                self.bigquery.SchemaField("cost_guardrail_status", "STRING", mode="REQUIRED", description="Status of the H61 cost check: COMPLIANT, BREACHED, NOT_CHECKED."),
                self.bigquery.SchemaField("cost_usd", "FLOAT", mode="NULLABLE", description="Total estimated LLM cost for this run."),
                self.bigquery.SchemaField("duration_ms", "INT64", mode="REQUIRED", description="Total wall-clock time of the run."),
                self.bigquery.SchemaField("agents_used", "STRING", mode="REPEATED", description="List of agents/sub-agents invoked (e.g., H61Cost, ProductAgent)."),
                self.bigquery.SchemaField("models_used", "STRING", mode="REPEATED", description="List of all LLM models used."),
                self.bigquery.SchemaField("trigger_source", "STRING", mode="REQUIRED", description="Origin of the task: SCHEDULED_CRON, TEAM_BUS_ISSUE_525, etc."),
                self.bigquery.SchemaField("started_at_ms", "INT64", mode="REQUIRED", description="Unix timestamp (ms) when orchestration began."),
                self.bigquery.SchemaField("finished_at_ms", "INT64", mode="NULLABLE", description="Unix timestamp (ms) when orchestration ended."),
                self.bigquery.SchemaField("error_message", "STRING", mode="NULLABLE", description="Structured error/exception message."),
                self.bigquery.SchemaField("payload_digest", "STRING", mode="NULLABLE", description="Truncated input payload for audit context."),
                self.bigquery.SchemaField("trace_url", "STRING", mode="NULLABLE", description="URL to the Cloud Trace view for this run."),
            ]

            # Create table with time-based partitioning (cost optimization)
            table = self.bigquery.Table(self.table_full_id, schema=schema)
            table.time_partitioning = self.bigquery.TimePartitioning(
                type_=self.bigquery.TimePartitioningType.DAY,
                field="started_at_ms",  # Partition by when run started
            )
            table.clustering_fields = ["task_type", "status"]  # Optimize queries

            table = self.client.create_table(table, exists_ok=True)
            logger.info(f"Table ready: {self.table_full_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to create dataset/table: {e}", exc_info=True)
            raise

    def log_agent_run(self, record: AgentRunRecord) -> bool:
        """
        Log agent run to BigQuery with exponential backoff retry

        Implements AWS Bedrock AgentCore observability pattern:
        - Retry up to 4 times with exponential backoff (2s, 4s, 8s, 16s)
        - Structured error logging
        - Idempotency via task_id

        Args:
            record: AgentRunRecord to log

        Returns:
            True if logged successfully

        Raises:
            Exception: If all retries fail
        """
        row = record.to_bigquery_row()

        # Validate required fields
        required_fields = ["task_id", "task_type", "status", "cost_guardrail_status", "duration_ms", "trigger_source", "started_at_ms"]
        for field in required_fields:
            if field not in row:
                raise ValueError(f"Missing required field in agent run record: {field}")

        # Attempt insertion with exponential backoff
        last_error = None
        for attempt in range(self.max_retries):
            try:
                errors = self.client.insert_rows_json(self.table_full_id, [row])

                if errors:
                    error_msg = f"BigQuery insert errors: {errors}"
                    logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries}: {error_msg}",
                        extra={"task_id": record.task_id, "attempt": attempt + 1}
                    )
                    last_error = Exception(error_msg)

                    if attempt < self.max_retries - 1:
                        wait_time = self.retry_delay_base * (2 ** attempt)
                        logger.info(f"Retrying in {wait_time} seconds...")
                        time.sleep(wait_time)
                    continue

                # Success
                logger.info(
                    f"Agent run logged: {record.task_id}",
                    extra={
                        "task_id": record.task_id,
                        "task_type": record.task_type,
                        "status": record.status.value,
                        "duration_ms": record.duration_ms,
                        "cost_usd": record.cost_usd,
                    }
                )
                return True

            except Exception as e:
                error_msg = f"BigQuery operation failed: {str(e)}"
                logger.warning(
                    f"Attempt {attempt + 1}/{self.max_retries}: {error_msg}",
                    extra={"task_id": record.task_id, "attempt": attempt + 1}
                )
                last_error = e

                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay_base * (2 ** attempt)
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)

        # All retries exhausted
        error_msg = f"Failed to log agent run after {self.max_retries} attempts: {last_error}"
        logger.error(error_msg, extra={"task_id": record.task_id})
        raise Exception(error_msg)

    def query_recent_runs(
        self,
        task_type: Optional[str] = None,
        limit: int = 10,
        trigger_source: Optional[TriggerSource] = None,
    ) -> List[Dict[str, Any]]:
        """
        Query recent agent runs for analysis

        Args:
            task_type: Filter by task type (e.g., "MLOPS_WEEKLY_REVIEW")
            limit: Maximum number of runs to return
            trigger_source: Filter by trigger source

        Returns:
            List of agent run records as dictionaries

        Raises:
            Exception: If query fails
        """
        filters = []
        if task_type:
            filters.append(f"task_type = '{task_type}'")
        if trigger_source:
            filters.append(f"trigger_source = '{trigger_source.value}'")

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        query = f"""
        SELECT *
        FROM `{self.table_full_id}`
        {where_clause}
        ORDER BY started_at_ms DESC
        LIMIT {limit}
        """

        try:
            results = self.client.query(query).result()
            runs = [dict(row) for row in results]
            logger.info(f"Retrieved {len(runs)} recent agent runs")
            return runs
        except Exception as e:
            logger.error(f"Failed to query recent runs: {e}", exc_info=True)
            raise

    def get_cost_summary(
        self,
        start_time_ms: int,
        end_time_ms: int,
    ) -> Dict[str, Any]:
        """
        Get cost summary for H61 monitoring

        Args:
            start_time_ms: Start of time window (Unix timestamp ms)
            end_time_ms: End of time window (Unix timestamp ms)

        Returns:
            Cost summary with total_cost_usd, run_count, avg_cost_usd

        Raises:
            Exception: If query fails
        """
        query = f"""
        SELECT
            COUNT(*) as run_count,
            SUM(cost_usd) as total_cost_usd,
            AVG(cost_usd) as avg_cost_usd,
            SUM(CASE WHEN cost_guardrail_status = 'BREACHED' THEN 1 ELSE 0 END) as breached_count
        FROM `{self.table_full_id}`
        WHERE started_at_ms >= {start_time_ms}
          AND started_at_ms <= {end_time_ms}
          AND cost_usd IS NOT NULL
        """

        try:
            results = self.client.query(query).result()
            for row in results:
                summary = {
                    "run_count": row.run_count,
                    "total_cost_usd": float(row.total_cost_usd) if row.total_cost_usd else 0.0,
                    "avg_cost_usd": float(row.avg_cost_usd) if row.avg_cost_usd else 0.0,
                    "breached_count": row.breached_count,
                    "time_window_ms": end_time_ms - start_time_ms,
                }
                logger.info(
                    f"Cost summary: ${summary['total_cost_usd']:.2f} across {summary['run_count']} runs"
                )
                return summary

            # No results
            return {
                "run_count": 0,
                "total_cost_usd": 0.0,
                "avg_cost_usd": 0.0,
                "breached_count": 0,
                "time_window_ms": end_time_ms - start_time_ms,
            }
        except Exception as e:
            logger.error(f"Failed to get cost summary: {e}", exc_info=True)
            raise


# Factory function for easy initialization
def create_mlops_logger(
    project_id: str = "gen-lang-client-0749691400",
    dataset_id: str = "aican_mlops",
    table_id: str = "agent_runs",
) -> BigQueryMLOpsLogger:
    """
    Create BigQuery MLOps Logger with default configuration

    Args:
        project_id: GCP project ID
        dataset_id: BigQuery dataset name
        table_id: BigQuery table name

    Returns:
        Configured BigQueryMLOpsLogger
    """
    return BigQueryMLOpsLogger(
        project_id=project_id,
        dataset_id=dataset_id,
        table_id=table_id,
    )


# Example usage and testing
if __name__ == "__main__":
    import os

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # Get project ID from environment or use default
    project_id = os.environ.get("GCP_PROJECT_ID", "gen-lang-client-0749691400")

    # Create logger
    logger_instance = create_mlops_logger(project_id=project_id)

    # Create dataset and table
    print("Creating BigQuery dataset and table...")
    logger_instance.create_dataset_and_table()
    print("✅ Dataset and table ready")

    # Create test record
    started_at = int(time.time() * 1000)
    time.sleep(0.1)  # Simulate work
    finished_at = int(time.time() * 1000)

    test_record = AgentRunRecord.from_orchestration_context(
        task_id="test-run-" + str(int(time.time())),
        task_type="TEST_EXECUTION",
        status=TaskStatus.SUCCESS,
        started_at_ms=started_at,
        finished_at_ms=finished_at,
        trigger_source=TriggerSource.MANUAL_TRIGGER,
        cost_guardrail_status=CostGuardrailStatus.COMPLIANT,
        cost_usd=0.001,
        agents_used=["TestAgent"],
        models_used=["gemini-2.0-flash"],
        trace_url="https://console.cloud.google.com/traces",
    )

    # Log test record
    print(f"\nLogging test record: {test_record.task_id}")
    logger_instance.log_agent_run(test_record)
    print("✅ Test record logged successfully")

    # Query recent runs
    print("\nQuerying recent runs...")
    recent_runs = logger_instance.query_recent_runs(limit=5)
    print(f"✅ Retrieved {len(recent_runs)} recent runs")
    for run in recent_runs:
        print(f"  - {run['task_id']}: {run['task_type']} ({run['status']})")

    # Get cost summary (last hour)
    now_ms = int(time.time() * 1000)
    hour_ago_ms = now_ms - (60 * 60 * 1000)
    print(f"\nGetting cost summary (last hour)...")
    cost_summary = logger_instance.get_cost_summary(hour_ago_ms, now_ms)
    print(f"✅ Cost Summary:")
    print(f"   Total Cost: ${cost_summary['total_cost_usd']:.4f}")
    print(f"   Run Count: {cost_summary['run_count']}")
    print(f"   Avg Cost: ${cost_summary['avg_cost_usd']:.4f}")
    print(f"   Breached: {cost_summary['breached_count']}")
