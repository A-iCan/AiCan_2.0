#!/usr/bin/env python3
"""
aican/adsm/bigquery_artifact_store.py

H63 Phase E: BigQuery Artifact Store
Manages immutable storage of evaluation artifacts and promotion decisions.
"""

import json
from typing import Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BigQueryArtifactStore:
    """Manages immutable artifact storage in BigQuery."""

    def __init__(self, project_id: str, dataset_id: str = "adsm"):
        """Initialize BigQuery artifact store."""
        self.project_id = project_id
        self.dataset_id = dataset_id
        
        try:
            from google.cloud import bigquery
            self.client = bigquery.Client(project=project_id)
        except ImportError:
            logger.warning("google-cloud-bigquery not installed. Using mock client.")
            self.client = None

    def create_artifact_table(self) -> bool:
        """Create BigQuery table for evaluation artifacts."""
        if not self.client:
            logger.info("Mock: Would create artifact table")
            return True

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
            return False

    def store_artifact(self, artifact_dict: Dict[str, Any]) -> bool:
        """Store evaluation artifact in BigQuery."""
        if not self.client:
            logger.info(f"Mock: Would store artifact {artifact_dict.get('artifact_id')}")
            return True

        table_id = f"{self.project_id}.{self.dataset_id}.evaluation_artifacts"

        try:
            # Determine guardrails_ok
            guardrails = artifact_dict.get('guardrails', {})
            guardrails_ok = all(g.get('ok', False) for g in guardrails.values())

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

            # Insert into BigQuery
            errors = self.client.insert_rows_json(table_id, [row])
            
            if errors:
                logger.error(f"BigQuery insert errors: {errors}")
                return False
            
            logger.info(f"Stored artifact {artifact_dict.get('artifact_id')} in BigQuery")
            return True
        except Exception as e:
            logger.error(f"Failed to store artifact: {e}")
            return False

    def retrieve_promotion_decision(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve latest promotion decision for experiment."""
        if not self.client:
            logger.info(f"Mock: Would retrieve decision for {experiment_id}")
            return {"promote": True, "artifact_id": "mock123"}

        query = f"""
        SELECT artifact_json FROM `{self.project_id}.{self.dataset_id}.evaluation_artifacts`
        WHERE experiment_id = @experiment_id
        ORDER BY created_at DESC
        LIMIT 1
        """

        try:
            job_config = bigquery.QueryJobConfig(
                query_parameters=[bigquery.ScalarQueryParameter("experiment_id", "STRING", experiment_id)]
            )
            
            results = self.client.query(query, job_config=job_config).result()
            
            for row in results:
                return json.loads(row['artifact_json'])
            
            logger.warning(f"No promotion decision found for {experiment_id}")
            return None
        except Exception as e:
            logger.error(f"Failed to retrieve promotion decision: {e}")
            return None
