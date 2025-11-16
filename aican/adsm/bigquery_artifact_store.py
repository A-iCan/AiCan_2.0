#!/usr/bin/env python3
"""
aican/adsm/bigquery_artifact_store.py

H63 Phase E: BigQuery Artifact Store
Manages immutable storage of evaluation artifacts and promotion decisions.
"""

import json
import time
from typing import Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BigQueryArtifactStore:
    """Manages immutable artifact storage in BigQuery with retry logic and transaction semantics."""

    def __init__(self, project_id: str, dataset_id: str = "adsm"):
        """Initialize BigQuery artifact store.

        Args:
            project_id: GCP project ID
            dataset_id: BigQuery dataset name (default: "adsm")

        Raises:
            ImportError: If google-cloud-bigquery is not installed
            ValueError: If project_id is empty
        """
        if not project_id:
            raise ValueError("project_id cannot be empty")

        self.project_id = project_id
        self.dataset_id = dataset_id
        self.max_retries = 3
        self.retry_delay_base = 2  # seconds

        try:
            from google.cloud import bigquery
            self.client = bigquery.Client(project=project_id)
        except ImportError:
            raise ImportError(
                "google-cloud-bigquery not installed. "
                "Install with: pip install google-cloud-bigquery"
            )

    def create_artifact_table(self) -> bool:
        """Create BigQuery table for evaluation artifacts with schema validation."""
        table_id = f"{self.project_id}.{self.dataset_id}.evaluation_artifacts"
        schema = [
            {"name": "artifact_id", "type": "STRING", "mode": "REQUIRED"},
            {"name": "experiment_id", "type": "STRING", "mode": "REQUIRED"},
            {"name": "execution_count", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "primary_metric_name", "type": "STRING", "mode": "REQUIRED"},
            {"name": "primary_metric_p_value", "type": "FLOAT64", "mode": "REQUIRED"},
            {"name": "primary_metric_significant", "type": "BOOLEAN", "mode": "REQUIRED"},
            {"name": "guardrails_ok", "type": "BOOLEAN", "mode": "REQUIRED"},
            {"name": "promote_decision", "type": "BOOLEAN", "mode": "REQUIRED"},
            {"name": "artifact_json", "type": "JSON", "mode": "REQUIRED"},
            {"name": "created_at", "type": "TIMESTAMP", "mode": "REQUIRED"},
        ]

        try:
            from google.cloud import bigquery
            table = bigquery.Table(table_id, schema=schema)
            table = self.client.create_table(table, exists_ok=True)
            logger.info(f"Created artifact table: {table_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to create artifact table: {e}")
            raise

    def store_artifact(self, artifact_dict: Dict[str, Any]) -> bool:
        """Store evaluation artifact in BigQuery with retry logic and validation.

        Args:
            artifact_dict: Artifact dictionary to store

        Returns:
            True if successfully stored, raises exception otherwise

        Raises:
            ValueError: If artifact validation fails
            Exception: If BigQuery insertion fails after all retries
        """
        # Validate required fields
        required_fields = ["artifact_id", "experiment_id", "execution_count", "primary_metric", "conclusion"]
        for field in required_fields:
            if field not in artifact_dict:
                raise ValueError(f"Missing required field in artifact: {field}")

        # Validate JSON structure
        try:
            json.dumps(artifact_dict)
        except (TypeError, ValueError) as e:
            raise ValueError(f"Artifact is not JSON serializable: {e}")

        table_id = f"{self.project_id}.{self.dataset_id}.evaluation_artifacts"

        # Determine guardrails_ok
        guardrails = artifact_dict.get('guardrails', {})
        guardrails_ok = all(g.get('ok', False) for g in guardrails.values()) if guardrails else True

        # Prepare row for insertion
        row = {
            "artifact_id": artifact_dict.get("artifact_id"),
            "experiment_id": artifact_dict.get("experiment_id"),
            "execution_count": artifact_dict.get("execution_count"),
            "primary_metric_name": artifact_dict.get("primary_metric", {}).get("name"),
            "primary_metric_p_value": artifact_dict.get("primary_metric", {}).get("p_value"),
            "primary_metric_significant": artifact_dict.get("primary_metric", {}).get("significant"),
            "guardrails_ok": guardrails_ok,
            "promote_decision": artifact_dict.get("conclusion", {}).get("promote"),
            "artifact_json": json.dumps(artifact_dict),
            "created_at": datetime.utcnow().isoformat() + "Z",
        }

        # Attempt insertion with exponential backoff retry logic
        last_error = None
        for attempt in range(self.max_retries):
            try:
                errors = self.client.insert_rows_json(table_id, [row])

                if errors:
                    error_msg = f"BigQuery insert errors: {errors}"
                    logger.warning(f"Attempt {attempt + 1}/{self.max_retries}: {error_msg}")
                    last_error = Exception(error_msg)
                    if attempt < self.max_retries - 1:
                        wait_time = self.retry_delay_base * (2 ** attempt)
                        logger.info(f"Retrying in {wait_time} seconds...")
                        time.sleep(wait_time)
                    continue

                logger.info(f"Stored artifact {artifact_dict.get('artifact_id')} in BigQuery")
                return True

            except Exception as e:
                error_msg = f"BigQuery operation failed: {str(e)}"
                logger.warning(f"Attempt {attempt + 1}/{self.max_retries}: {error_msg}")
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay_base * (2 ** attempt)
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)

        # All retries exhausted
        error_msg = f"Failed to store artifact after {self.max_retries} attempts: {last_error}"
        logger.error(error_msg)
        raise Exception(error_msg)

    def retrieve_promotion_decision(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve latest promotion decision for experiment.

        Args:
            experiment_id: Experiment ID to retrieve decision for

        Returns:
            Promotion decision artifact if found, None otherwise

        Raises:
            ValueError: If experiment_id is invalid
            Exception: If BigQuery query fails
        """
        if not experiment_id:
            raise ValueError("experiment_id cannot be empty")

        query = f"""
        SELECT artifact_json FROM `{self.project_id}.{self.dataset_id}.evaluation_artifacts`
        WHERE experiment_id = @experiment_id
        ORDER BY created_at DESC
        LIMIT 1
        """

        try:
            from google.cloud import bigquery
            job_config = bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("experiment_id", "STRING", experiment_id)]
            )

            results = self.client.query(query, job_config=job_config).result()

            for row in results:
                artifact = json.loads(row['artifact_json'])
                logger.info(f"Retrieved promotion decision for {experiment_id}: promote={artifact.get('conclusion', {}).get('promote')}")
                return artifact

            logger.warning(f"No promotion decision found for {experiment_id}")
            return None
        except Exception as e:
            logger.error(f"Failed to retrieve promotion decision for {experiment_id}: {e}")
            raise
