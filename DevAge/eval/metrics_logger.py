"""
BigQuery Metrics Logger for H58 Experiment

This module provides real-time metrics logging to BigQuery for the H58 AI Code Review experiment.
Instruments the CodeReviewAgent to capture all required ADSM metrics.
"""

import os
import time
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict

from google.cloud import bigquery


@dataclass
class ReviewMetric:
    """Data class for H58 review metrics."""
    timestamp: str
    review_id: str
    variant: str
    latency_ms: int
    tokens_used: int
    cost_usd: float
    review_accepted: bool


class BigQueryMetricsLogger:
    """Logs H58 review metrics to BigQuery for ADSM evaluation."""

    PROJECT_ID = "gen-lang-client-0749691400"
    DATASET_ID = "aican_metrics"
    TABLE_ID = "h58_metrics"

    def __init__(self):
        """Initialize BigQuery client."""
        self.client = bigquery.Client(project=self.PROJECT_ID)
        self.table_ref = f"{self.PROJECT_ID}.{self.DATASET_ID}.{self.TABLE_ID}"
        self._verify_table_exists()

    def _verify_table_exists(self) -> bool:
        """Verify H58 metrics table exists in BigQuery."""
        try:
            self.client.get_table(self.table_ref)
            return True
        except Exception as e:
            raise RuntimeError(
                f"H58 metrics table not found at {self.table_ref}. "
                f"Ensure BigQuery infrastructure is provisioned. Error: {e}"
            )

    def log_review(self,
                   variant: str,
                   latency_ms: int,
                   tokens_used: int,
                   cost_usd: float,
                   review_accepted: bool) -> str:
        """
        Log a code review metric to BigQuery.

        Args:
            variant: Experiment variant (e.g., 'gemini-pro-v1')
            latency_ms: Time to complete review in milliseconds
            tokens_used: Number of tokens consumed from model
            cost_usd: Estimated cost in USD
            review_accepted: Whether review met quality standards

        Returns:
            review_id: Unique identifier for this review metric
        """
        review_id = str(uuid.uuid4())

        metric = ReviewMetric(
            timestamp=datetime.utcnow().isoformat() + "Z",
            review_id=review_id,
            variant=variant,
            latency_ms=latency_ms,
            tokens_used=tokens_used,
            cost_usd=cost_usd,
            review_accepted=review_accepted
        )

        # Convert to dict and insert into BigQuery
        rows = [asdict(metric)]
        errors = self.client.insert_rows_json(self.table_ref, rows)

        if errors:
            raise RuntimeError(
                f"Error logging metric to BigQuery: {errors}"
            )

        return review_id

    def get_recent_metrics(self, limit: int = 50) -> list:
        """Retrieve recent review metrics for evaluation."""
        query = f"""
        SELECT
            timestamp,
            review_id,
            variant,
            latency_ms,
            tokens_used,
            cost_usd,
            review_accepted
        FROM `{self.table_ref}`
        ORDER BY timestamp DESC
        LIMIT {limit}
        """

        results = self.client.query(query).result()
        return [dict(row) for row in results]


def create_metrics_logger() -> BigQueryMetricsLogger:
    """Factory function to create BigQuery metrics logger."""
    return BigQueryMetricsLogger()
