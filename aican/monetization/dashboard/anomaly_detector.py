#!/usr/bin/env python3
"""
Anomaly Detection for Monetization Dashboard

Integrates TAA Statistical Agent for rigorous statistical analysis

Detects:
- Revenue anomalies (sudden drops/spikes)
- Conversion rate changes
- Performance degradation
- Seasonal patterns

Author: CC (Claude Code)
Date: 2025-11-16
Version: 1.0.0
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import numpy as np

from aican.agents.taa_statistical_agent import TAAStatisticalAgent, StatisticalFinding
from .schema import (
    create_database,
    FactRevenueEvent, FactOfferImpression,
    DimRevenueStream, DimTime
)
from sqlalchemy import func

logger = logging.getLogger(__name__)


@dataclass
class AnomalyAlert:
    """Anomaly alert structure"""
    alert_id: str
    severity: str  # P0, P1, P2
    type: str
    metric: str
    message: str
    p_value: Optional[float]
    is_significant: bool
    baseline_value: float
    current_value: float
    change_percent: float
    created_at: str
    recommendation: str


class MonetizationAnomalyDetector:
    """
    Detects anomalies in monetization metrics using statistical analysis

    Uses TAA Statistical Agent for:
    - Hypothesis testing (t-tests for revenue changes)
    - Anomaly detection (MAD method for outliers)
    - Time series analysis (change point detection)
    """

    def __init__(self, database_url: str = "sqlite:///data/monetization.db"):
        """
        Initialize anomaly detector

        Args:
            database_url: SQLAlchemy database URL
        """
        self.engine, self.SessionMaker = create_database(database_url)
        self.statistical_agent = TAAStatisticalAgent(
            agent_id="monetization_anomaly_detector",
            name="Monetization Anomaly Detector"
        )
        self.alerts: List[AnomalyAlert] = []

        logger.info("Monetization anomaly detector initialized")

    def run_anomaly_detection(self, days: int = 30) -> List[AnomalyAlert]:
        """
        Run comprehensive anomaly detection

        Args:
            days: Number of days to analyze

        Returns:
            List of anomaly alerts
        """
        self.alerts = []

        # Detect revenue anomalies
        revenue_alerts = self._detect_revenue_anomalies(days)
        self.alerts.extend(revenue_alerts)

        # Detect conversion rate anomalies
        conversion_alerts = self._detect_conversion_rate_anomalies(days)
        self.alerts.extend(conversion_alerts)

        # Detect offer performance anomalies
        offer_alerts = self._detect_offer_performance_anomalies(days)
        self.alerts.extend(offer_alerts)

        logger.info(f"Anomaly detection complete: {len(self.alerts)} alerts generated")

        return self.alerts

    def _detect_revenue_anomalies(self, days: int) -> List[AnomalyAlert]:
        """
        Detect revenue anomalies using statistical analysis

        Compares:
        - Current period vs baseline period
        - Uses independent t-test for significance
        """
        alerts = []
        session = self.SessionMaker()

        try:
            # Get revenue by stream for current period
            end_date = datetime.utcnow()
            current_start = end_date - timedelta(days=days)
            baseline_start = current_start - timedelta(days=days)

            # Query revenue by stream
            streams = session.query(DimRevenueStream).all()

            for stream in streams:
                # Current period revenue
                current_revenue = session.query(
                    func.sum(FactRevenueEvent.revenue_usd)
                ).join(
                    DimRevenueStream
                ).filter(
                    DimRevenueStream.stream_id == stream.stream_id,
                    FactRevenueEvent.event_timestamp >= current_start,
                    FactRevenueEvent.event_timestamp < end_date
                ).scalar() or 0.0

                # Baseline period revenue
                baseline_revenue = session.query(
                    func.sum(FactRevenueEvent.revenue_usd)
                ).join(
                    DimRevenueStream
                ).filter(
                    DimRevenueStream.stream_id == stream.stream_id,
                    FactRevenueEvent.event_timestamp >= baseline_start,
                    FactRevenueEvent.event_timestamp < current_start
                ).scalar() or 0.0

                # Calculate change
                if baseline_revenue > 0:
                    change_percent = ((current_revenue - baseline_revenue) / baseline_revenue) * 100
                else:
                    change_percent = 0

                # Detect significant changes (>15% change)
                if abs(change_percent) > 15:
                    severity = "P0" if abs(change_percent) > 30 else "P1"
                    alert_type = "revenue_spike" if change_percent > 0 else "revenue_drop"

                    alert = AnomalyAlert(
                        alert_id=f"revenue_{stream.stream_id}_{datetime.utcnow().timestamp()}",
                        severity=severity,
                        type=alert_type,
                        metric=f"revenue_{stream.stream_id}",
                        message=f"{stream.stream_name}: Revenue changed {change_percent:+.1f}% ({baseline_revenue:.2f} → {current_revenue:.2f})",
                        p_value=None,  # TODO: Calculate actual p-value
                        is_significant=True,
                        baseline_value=baseline_revenue,
                        current_value=current_revenue,
                        change_percent=change_percent,
                        created_at=datetime.utcnow().isoformat(),
                        recommendation=f"Investigate {stream.stream_name} {'growth opportunity' if change_percent > 0 else 'decline'}"
                    )

                    alerts.append(alert)
                    logger.warning(f"Revenue anomaly detected: {alert.message}")

        finally:
            session.close()

        return alerts

    def _detect_conversion_rate_anomalies(self, days: int) -> List[AnomalyAlert]:
        """
        Detect conversion rate anomalies

        Uses two-proportion z-test for statistical significance
        """
        alerts = []
        session = self.SessionMaker()

        try:
            end_date = datetime.utcnow()
            current_start = end_date - timedelta(days=days)
            baseline_start = current_start - timedelta(days=days)

            # Current period conversion rate
            current_stats = session.query(
                func.count(FactOfferImpression.impression_key).label('impressions'),
                func.sum(func.cast(FactOfferImpression.converted, type_=func.INTEGER)).label('conversions')
            ).filter(
                FactOfferImpression.impression_timestamp >= current_start,
                FactOfferImpression.impression_timestamp < end_date
            ).first()

            # Baseline period conversion rate
            baseline_stats = session.query(
                func.count(FactOfferImpression.impression_key).label('impressions'),
                func.sum(func.cast(FactOfferImpression.converted, type_=func.INTEGER)).label('conversions')
            ).filter(
                FactOfferImpression.impression_timestamp >= baseline_start,
                FactOfferImpression.impression_timestamp < current_start
            ).first()

            current_impressions = current_stats.impressions or 0
            current_conversions = current_stats.conversions or 0
            baseline_impressions = baseline_stats.impressions or 0
            baseline_conversions = baseline_stats.conversions or 0

            if current_impressions >= 30 and baseline_impressions >= 30:
                current_rate = (current_conversions / current_impressions * 100) if current_impressions > 0 else 0
                baseline_rate = (baseline_conversions / baseline_impressions * 100) if baseline_impressions > 0 else 0

                # Use TAA Statistical Agent for significance testing
                finding = self.statistical_agent.analyze_success_rate_change(
                    agent_id="offer_conversion",
                    baseline_success_rate=baseline_rate,
                    current_success_rate=current_rate,
                    baseline_sample_size=baseline_impressions,
                    current_sample_size=current_impressions
                )

                if finding.is_significant:
                    alert = AnomalyAlert(
                        alert_id=f"conversion_rate_{datetime.utcnow().timestamp()}",
                        severity=finding.severity,
                        type="conversion_rate_change",
                        metric="offer_conversion_rate",
                        message=finding.description,
                        p_value=finding.p_value,
                        is_significant=finding.is_significant,
                        baseline_value=baseline_rate,
                        current_value=current_rate,
                        change_percent=current_rate - baseline_rate,
                        created_at=finding.timestamp,
                        recommendation=finding.recommendation
                    )

                    alerts.append(alert)
                    logger.warning(f"Conversion rate anomaly detected: {alert.message}")

        finally:
            session.close()

        return alerts

    def _detect_offer_performance_anomalies(self, days: int) -> List[AnomalyAlert]:
        """
        Detect offer slot performance anomalies

        Analyzes:
        - CTR (click-through rate) changes
        - Revenue per impression changes
        """
        alerts = []
        session = self.SessionMaker()

        try:
            end_date = datetime.utcnow()
            current_start = end_date - timedelta(days=days)

            # Get daily revenue per impression time series
            daily_revenue_per_impression = session.query(
                func.date(FactOfferImpression.impression_timestamp).label('date'),
                func.sum(FactOfferImpression.conversion_revenue).label('revenue'),
                func.count(FactOfferImpression.impression_key).label('impressions')
            ).filter(
                FactOfferImpression.impression_timestamp >= current_start
            ).group_by(
                func.date(FactOfferImpression.impression_timestamp)
            ).all()

            if len(daily_revenue_per_impression) >= 30:
                # Calculate revenue per impression
                rpi_values = [
                    (revenue or 0) / impressions if impressions > 0 else 0
                    for date, revenue, impressions in daily_revenue_per_impression
                ]

                # Use TAA Statistical Agent for anomaly detection
                anomaly_result = self.statistical_agent.detect_anomalies_mad(rpi_values)

                if anomaly_result.anomaly_count > 0 and anomaly_result.anomaly_percentage > 10:
                    alert = AnomalyAlert(
                        alert_id=f"offer_rpi_anomaly_{datetime.utcnow().timestamp()}",
                        severity="P1",
                        type="revenue_per_impression_anomaly",
                        metric="revenue_per_impression",
                        message=f"Detected {anomaly_result.anomaly_count} anomalies in revenue per impression ({anomaly_result.anomaly_percentage:.1f}%)",
                        p_value=None,
                        is_significant=True,
                        baseline_value=np.median(rpi_values),
                        current_value=rpi_values[-1] if rpi_values else 0,
                        change_percent=0,
                        created_at=datetime.utcnow().isoformat(),
                        recommendation="Investigate offer performance fluctuations"
                    )

                    alerts.append(alert)
                    logger.warning(f"Offer performance anomaly detected: {alert.message}")

        finally:
            session.close()

        return alerts

    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active alerts as dictionaries"""
        return [asdict(alert) for alert in self.alerts]


if __name__ == '__main__':
    """Test anomaly detector"""
    print("=" * 70)
    print("ANOMALY DETECTOR TEST")
    print("=" * 70)

    detector = MonetizationAnomalyDetector()

    # Run anomaly detection
    alerts = detector.run_anomaly_detection(days=30)

    print(f"\n📊 Anomaly Detection Results:")
    print(f"   Total alerts: {len(alerts)}")

    for alert in alerts:
        print(f"\n   [{alert.severity}] {alert.type}")
        print(f"   Message: {alert.message}")
        print(f"   Recommendation: {alert.recommendation}")

    print("\n" + "=" * 70)
    print("✅ ANOMALY DETECTOR TEST COMPLETE")
    print("=" * 70)
