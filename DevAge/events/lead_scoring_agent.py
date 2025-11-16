"""
============================================================================
P-A Architecture: H61 Lead Scoring Agent - Production Implementation
Team: Monetization Layer (200 Sessions)
Goal: Intelligent lead scoring for revenue optimization
============================================================================

Based on industry best practices:
- Google Cloud: Persistent memory for learning
- AWS Bedrock: Supervisor-based task breakdown
- Salesforce Agentforce: Signal-based scoring with Atlas architecture
- Microsoft Azure: Multi-agent orchestration patterns
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

import psycopg2
from google.cloud.sql.connector import Connector

logger = logging.getLogger(__name__)


@dataclass
class LeadScore:
    """Lead score result data class"""
    user_id: str
    score: int
    category: str
    engagement_score: int
    usage_score: int
    conversion_score: int
    engagement_signals: Dict[str, Any]
    usage_signals: Dict[str, Any]
    conversion_signals: Optional[Dict[str, Any]]


class LeadScoringAgent:
    """
    H61 Lead Scoring Agent Implementation

    Analyzes user engagement and assigns lead scores for monetization
    prioritization using a multi-signal approach:

    1. Engagement Score (0-40):
       - Recency of last activity
       - Activity consistency

    2. Usage Score (0-40):
       - Event volume
       - Feature diversity

    3. Conversion Signals (0-20):
       - High-value action tracking
       - Purchase intent indicators
    """

    def __init__(self, db_connector: Connector, db_config: Dict[str, str]):
        """
        Initialize lead scoring agent.

        Args:
            db_connector: Google Cloud SQL connector instance
            db_config: Database configuration dict with keys:
                - instance_connection_name
                - user
                - password
                - database
        """
        self.connector = db_connector
        self.db_config = db_config
        logger.info("Lead scoring agent initialized")

    def execute(self, execution_id: str, lookback_days: int = 30) -> Dict[str, Any]:
        """
        Execute lead scoring workflow.

        Args:
            execution_id: UUID of the agent execution record
            lookback_days: Number of days to analyze (default: 30)

        Returns:
            Execution result dictionary with status and metrics
        """
        logger.info(f"Starting lead scoring execution: {execution_id}")

        try:
            with self.connector.connect(**self.db_config) as conn:
                cursor = conn.cursor()

                # Update execution status to running
                self._update_execution_status(cursor, execution_id, 'running')
                conn.commit()

                # 1. Fetch engaged users
                users = self._fetch_engaged_users(cursor, lookback_days)
                logger.info(f"Found {len(users)} engaged users")

                # 2. Score each user
                scored_leads: List[LeadScore] = []
                for user_data in users:
                    lead_score = self._score_user(cursor, user_data, lookback_days)
                    scored_leads.append(lead_score)

                # 3. Persist scores to database
                scores_persisted = self._persist_scores(
                    cursor,
                    scored_leads,
                    execution_id
                )

                # 4. Update execution with results
                result = {
                    'status': 'completed',
                    'users_analyzed': len(users),
                    'scores_generated': len(scored_leads),
                    'scores_persisted': scores_persisted,
                    'distribution': self._calculate_distribution(scored_leads),
                    'timestamp': datetime.utcnow().isoformat()
                }

                self._update_execution_result(
                    cursor,
                    execution_id,
                    'completed',
                    result
                )
                conn.commit()

                logger.info(f"Lead scoring completed: {result}")
                return result

        except Exception as e:
            logger.exception(f"Lead scoring execution failed: {e}")

            # Record failure
            try:
                with self.connector.connect(**self.db_config) as conn:
                    cursor = conn.cursor()
                    self._update_execution_result(
                        cursor,
                        execution_id,
                        'failed',
                        {'error': str(e)}
                    )
                    conn.commit()
            except Exception as db_error:
                logger.error(f"Failed to record error: {db_error}")

            raise

    def _fetch_engaged_users(
        self,
        cursor,
        lookback_days: int
    ) -> List[Tuple]:
        """
        Fetch users with recent engagement.

        Returns list of tuples: (user_id, event_count, last_seen)
        """
        cursor.execute("""
            SELECT
                user_id,
                COUNT(*) as event_count,
                MAX(event_timestamp) as last_seen,
                COUNT(DISTINCT feature_name) as feature_diversity
            FROM usage_events
            WHERE event_timestamp >= NOW() - INTERVAL '%s days'
            GROUP BY user_id
            HAVING COUNT(*) >= 5
            ORDER BY event_count DESC
        """, (lookback_days,))

        return cursor.fetchall()

    def _score_user(
        self,
        cursor,
        user_data: Tuple,
        lookback_days: int
    ) -> LeadScore:
        """
        Calculate composite lead score for a single user.

        Args:
            user_data: Tuple of (user_id, event_count, last_seen, feature_diversity)
            lookback_days: Analysis window

        Returns:
            LeadScore object with all scoring details
        """
        user_id, event_count, last_seen, feature_diversity = user_data

        # 1. Engagement Score (0-40)
        engagement_score, engagement_signals = self._calculate_engagement_score(
            last_seen,
            lookback_days
        )

        # 2. Usage Score (0-40)
        usage_score, usage_signals = self._calculate_usage_score(
            event_count,
            feature_diversity
        )

        # 3. Conversion Signals (0-20)
        conversion_score, conversion_signals = self._calculate_conversion_signals(
            cursor,
            user_id
        )

        # 4. Composite Score
        total_score = engagement_score + usage_score + conversion_score
        category = self._categorize_score(total_score)

        return LeadScore(
            user_id=user_id,
            score=total_score,
            category=category,
            engagement_score=engagement_score,
            usage_score=usage_score,
            conversion_score=conversion_score,
            engagement_signals=engagement_signals,
            usage_signals=usage_signals,
            conversion_signals=conversion_signals
        )

    def _calculate_engagement_score(
        self,
        last_seen: datetime,
        lookback_days: int
    ) -> Tuple[int, Dict[str, Any]]:
        """
        Calculate engagement score based on recency.

        Returns: (score, signals_dict)
        """
        days_since_last_seen = (datetime.now(last_seen.tzinfo) - last_seen).days

        # Recency-based scoring: more recent = higher score
        if days_since_last_seen <= 1:
            score = 40
        elif days_since_last_seen <= 3:
            score = 35
        elif days_since_last_seen <= 7:
            score = 28
        elif days_since_last_seen <= 14:
            score = 20
        elif days_since_last_seen <= 21:
            score = 10
        else:
            score = max(0, 40 - days_since_last_seen * 2)

        signals = {
            'days_since_last_seen': days_since_last_seen,
            'recency_tier': 'high' if score >= 30 else 'medium' if score >= 15 else 'low'
        }

        return score, signals

    def _calculate_usage_score(
        self,
        event_count: int,
        feature_diversity: int
    ) -> Tuple[int, Dict[str, Any]]:
        """
        Calculate usage score based on activity volume and diversity.

        Returns: (score, signals_dict)
        """
        # Volume component (0-25)
        volume_score = min(25, event_count * 0.5)

        # Diversity component (0-15)
        diversity_score = min(15, feature_diversity * 3)

        score = int(volume_score + diversity_score)

        signals = {
            'event_count': event_count,
            'feature_diversity': feature_diversity,
            'volume_score': int(volume_score),
            'diversity_score': int(diversity_score)
        }

        return score, signals

    def _calculate_conversion_signals(
        self,
        cursor,
        user_id: str
    ) -> Tuple[int, Optional[Dict[str, Any]]]:
        """
        Calculate conversion likelihood based on high-value actions.

        Returns: (score, signals_dict)
        """
        # Query for high-value conversion signals
        cursor.execute("""
            SELECT
                event_type,
                COUNT(*) as occurrence_count
            FROM usage_events
            WHERE user_id = %s
            AND event_type IN (
                'premium_feature_view',
                'pricing_page_view',
                'upgrade_modal_view',
                'payment_method_add',
                'trial_start'
            )
            AND event_timestamp >= NOW() - INTERVAL '7 days'
            GROUP BY event_type
        """, (user_id,))

        high_value_actions = cursor.fetchall()

        if not high_value_actions:
            return 0, None

        # Score based on signal strength
        score = 0
        signals = {}

        for event_type, count in high_value_actions:
            if event_type == 'payment_method_add':
                score += min(10, count * 10)  # Very strong signal
            elif event_type == 'trial_start':
                score += min(8, count * 8)
            elif event_type == 'pricing_page_view':
                score += min(5, count * 2)
            elif event_type == 'upgrade_modal_view':
                score += min(4, count * 2)
            else:
                score += min(3, count)

            signals[event_type] = count

        score = min(20, score)  # Cap at 20

        return score, signals

    def _categorize_score(self, score: int) -> str:
        """
        Categorize lead based on composite score.

        Thresholds based on Salesforce Agentforce best practices:
        - Hot: 70-100 (immediate focus)
        - Warm: 40-69 (nurture campaigns)
        - Cold: 0-39 (re-engagement)
        """
        if score >= 70:
            return 'hot'
        elif score >= 40:
            return 'warm'
        else:
            return 'cold'

    def _persist_scores(
        self,
        cursor,
        scored_leads: List[LeadScore],
        execution_id: str
    ) -> int:
        """
        Persist lead scores to database.

        Returns: Number of scores persisted
        """
        persisted = 0

        for lead in scored_leads:
            try:
                cursor.execute("""
                    INSERT INTO lead_scores (
                        user_id,
                        score,
                        score_category,
                        engagement_signals,
                        usage_signals,
                        conversion_signals,
                        execution_id,
                        scored_at,
                        valid_until
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), NOW() + INTERVAL '7 days')
                """, (
                    lead.user_id,
                    lead.score,
                    lead.category,
                    json.dumps(lead.engagement_signals),
                    json.dumps(lead.usage_signals),
                    json.dumps(lead.conversion_signals) if lead.conversion_signals else None,
                    execution_id
                ))
                persisted += 1

            except Exception as e:
                logger.error(f"Failed to persist score for {lead.user_id}: {e}")
                continue

        return persisted

    def _calculate_distribution(
        self,
        scored_leads: List[LeadScore]
    ) -> Dict[str, int]:
        """Calculate distribution of lead categories"""
        distribution = {'hot': 0, 'warm': 0, 'cold': 0}

        for lead in scored_leads:
            distribution[lead.category] += 1

        return distribution

    def _update_execution_status(
        self,
        cursor,
        execution_id: str,
        status: str
    ) -> None:
        """Update agent execution status"""
        cursor.execute("""
            UPDATE agent_executions
            SET status = %s, updated_at = NOW()
            WHERE execution_id = %s
        """, (status, execution_id))

    def _update_execution_result(
        self,
        cursor,
        execution_id: str,
        status: str,
        result: Dict[str, Any]
    ) -> None:
        """Update agent execution with final result"""
        cursor.execute("""
            UPDATE agent_executions
            SET
                status = %s,
                completed_at = NOW(),
                duration_seconds = EXTRACT(EPOCH FROM (NOW() - started_at)),
                result = %s,
                updated_at = NOW()
            WHERE execution_id = %s
        """, (status, json.dumps(result), execution_id))
