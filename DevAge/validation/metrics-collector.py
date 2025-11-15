"""
Real-time Metrics Collection for H59 and H60 Experiments

This module collects actual execution data (not mocks) and feeds it into
the scientific validation framework.

Anti-hallucination principle: Only count functional tests with real behavior,
not structure checks or imports.
"""

import json
import time
import uuid
import os
from datetime import datetime
from typing import Dict, Optional
from dataclasses import asdict


class MetricsCollector:
    """Collects real execution metrics for experiments"""

    def __init__(self, experiment_id: str, output_dir: str = "DevAge/validation/data"):
        self.experiment_id = experiment_id
        self.output_dir = output_dir
        self.metrics = []
        self.start_time = datetime.now()

    def collect_h59_offer_generation(
        self,
        sample_id: str,
        generation_time_ms: float,
        quality_rating: float,
        personalization_rating: float,
        token_cost: float,
        raw_response: Optional[Dict] = None
    ) -> Dict:
        """
        Collect H59 (Product Agent) offer generation metrics

        Args:
            sample_id: Unique identifier for this sample
            generation_time_ms: Actual time taken (milliseconds)
            quality_rating: Human rating 1-5
            personalization_rating: Human rating 1-5
            token_cost: Actual token cost in USD
            raw_response: Optional raw API response for audit trail

        Returns:
            Recorded metric entry
        """
        metric = {
            "experiment_id": self.experiment_id,
            "hypothesis": "H59",
            "sample_id": sample_id,
            "timestamp": datetime.now().isoformat(),
            "generation_time_ms": generation_time_ms,
            "quality_rating": quality_rating,
            "personalization_rating": personalization_rating,
            "token_cost_usd": token_cost,
            "data_type": "REAL_EXECUTION",  # Not mock
            "audit_trail": {
                "collector_version": "1.0",
                "raw_response_hash": hash(json.dumps(raw_response, sort_keys=True)) if raw_response else None,
                "collected_at": datetime.now().isoformat()
            }
        }
        self.metrics.append(metric)
        return metric

    def collect_h60_quote_generation(
        self,
        sample_id: str,
        quote_time_ms: float,
        margin_percentage: float,
        customer_acceptance: bool,
        token_cost: float,
        raw_quote: Optional[Dict] = None
    ) -> Dict:
        """
        Collect H60 (Sales & Pricing Agent) quote generation metrics

        Args:
            sample_id: Unique identifier for this sample
            quote_time_ms: Actual time taken (milliseconds)
            margin_percentage: Calculated gross margin %
            customer_acceptance: Whether customer accepted quote (true/false)
            token_cost: Actual token cost in USD
            raw_quote: Optional raw quote object for audit trail

        Returns:
            Recorded metric entry
        """
        metric = {
            "experiment_id": self.experiment_id,
            "hypothesis": "H60",
            "sample_id": sample_id,
            "timestamp": datetime.now().isoformat(),
            "quote_time_ms": quote_time_ms,
            "margin_percentage": margin_percentage,
            "customer_acceptance": customer_acceptance,
            "token_cost_usd": token_cost,
            "data_type": "REAL_EXECUTION",  # Not mock
            "audit_trail": {
                "collector_version": "1.0",
                "raw_quote_hash": hash(json.dumps(raw_quote, sort_keys=True)) if raw_quote else None,
                "collected_at": datetime.now().isoformat()
            }
        }
        self.metrics.append(metric)
        return metric

    def save_metrics(self, filepath: Optional[str] = None) -> str:
        """
        Save collected metrics to file

        Args:
            filepath: Optional custom filepath, defaults to timestamped file

        Returns:
            Path where metrics were saved
        """
        if filepath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"{self.output_dir}/metrics_{self.experiment_id}_{timestamp}.jsonl"

        # Ensure output directory exists
        os.makedirs(os.path.dirname(filepath) or self.output_dir, exist_ok=True)

        # Append-only (JSONL format for streaming)
        with open(filepath, 'a') as f:
            for metric in self.metrics:
                f.write(json.dumps(metric) + '\n')

        return filepath

    def get_summary(self) -> Dict:
        """Get summary statistics of collected metrics"""
        if not self.metrics:
            return {"status": "NO_DATA", "samples": 0}

        h59_metrics = [m for m in self.metrics if m["hypothesis"] == "H59"]
        h60_metrics = [m for m in self.metrics if m["hypothesis"] == "H60"]

        return {
            "total_samples": len(self.metrics),
            "h59_samples": len(h59_metrics),
            "h60_samples": len(h60_metrics),
            "experiment_id": self.experiment_id,
            "collection_duration": str(datetime.now() - self.start_time),
            "status": "IN_PROGRESS" if len(self.metrics) < 30 else "READY_FOR_ANALYSIS"
        }
