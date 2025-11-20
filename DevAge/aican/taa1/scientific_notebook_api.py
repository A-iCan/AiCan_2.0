#!/usr/bin/env python3
"""
TAA1 Scientific Notebook API
Provides read-only access to consolidated activity logs for autonomous analysis

Purpose:
- Enable TAA1 agents to read system activity data
- Support autonomous improvement recommendations
- Provide query interface for analysis and metrics
- Enable feedback loop from TAA1 back to system

TAA1 Agents (can use this API):
- Scientist Agent: Code quality analysis and improvement recommendations
- Statistician Agent: System metrics and trend analysis
- Code Agent: Code pattern and architecture analysis
"""

import sqlite3
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


@dataclass
class Activity:
    """Single activity entry from Scientific Notebook"""
    timestamp: str
    agent_id: str
    agent_name: Optional[str]
    action_type: str
    action_detail: Optional[str]
    status: Optional[str]
    result: Optional[str]
    correlation_id: Optional[str]


@dataclass
class Metric:
    """Metric entry from Scientific Notebook"""
    timestamp: str
    metric_name: str
    metric_value: float
    agent_id: Optional[str]


@dataclass
class AgentStats:
    """Statistics for a single agent"""
    agent_id: str
    total_activities: int
    activity_types: Dict[str, int]
    first_activity: Optional[str]
    last_activity: Optional[str]
    success_rate: Optional[float]


class ScientificNotebookAPI:
    """Read-only API for TAA1 access to consolidated notebook"""

    DB_PATH = Path('/Users/nguythe/DevAge/scientific_notebook.db')

    def __init__(self):
        """Initialize API client"""
        self.db_path = self.DB_PATH
        self.conn = None
        self.cursor = None

    def connect(self) -> bool:
        """Connect to Scientific Notebook database"""
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
            self.cursor = self.conn.cursor()
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Scientific Notebook: {e}")
            return False

    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None

    def get_activities(self, agent_id: Optional[str] = None,
                       start_time: Optional[str] = None,
                       end_time: Optional[str] = None,
                       action_type: Optional[str] = None,
                       limit: int = 1000) -> List[Activity]:
        """
        Query activities from Scientific Notebook

        Args:
            agent_id: Filter by specific agent
            start_time: Filter by start timestamp (ISO format)
            end_time: Filter by end timestamp (ISO format)
            action_type: Filter by action type
            limit: Maximum number of results

        Returns:
            List of Activity objects
        """
        try:
            if not self.connect():
                return []

            query = "SELECT * FROM activities WHERE 1=1"
            params = []

            if agent_id:
                query += " AND agent_id = ?"
                params.append(agent_id)

            if start_time:
                query += " AND timestamp >= ?"
                params.append(start_time)

            if end_time:
                query += " AND timestamp <= ?"
                params.append(end_time)

            if action_type:
                query += " AND action_type = ?"
                params.append(action_type)

            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)

            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()

            activities = [
                Activity(
                    timestamp=row['timestamp'],
                    agent_id=row['agent_id'],
                    agent_name=row['agent_name'],
                    action_type=row['action_type'],
                    action_detail=row['action_detail'],
                    status=row['status'],
                    result=row['result'],
                    correlation_id=row['correlation_id']
                )
                for row in rows
            ]

            return activities

        except Exception as e:
            logger.error(f"Failed to query activities: {e}")
            return []
        finally:
            self.disconnect()

    def get_agent_activities(self, agent_id: str, hours: int = 24) -> List[Activity]:
        """Get recent activities for a specific agent"""
        start_time = (datetime.now() - timedelta(hours=hours)).isoformat()
        return self.get_activities(agent_id=agent_id, start_time=start_time, limit=500)

    def get_agent_stats(self, agent_id: str) -> Optional[AgentStats]:
        """Get statistics for a specific agent"""
        try:
            if not self.connect():
                return None

            # Count total activities
            self.cursor.execute(
                "SELECT COUNT(*) as count FROM activities WHERE agent_id = ?",
                (agent_id,)
            )
            total = self.cursor.fetchone()['count']

            if total == 0:
                return None

            # Count by action type
            self.cursor.execute(
                "SELECT action_type, COUNT(*) as count FROM activities WHERE agent_id = ? GROUP BY action_type",
                (agent_id,)
            )
            action_types = {row['action_type']: row['count'] for row in self.cursor.fetchall()}

            # Get first and last activity
            self.cursor.execute(
                "SELECT MIN(timestamp) as first, MAX(timestamp) as last FROM activities WHERE agent_id = ?",
                (agent_id,)
            )
            row = self.cursor.fetchone()
            first_activity = row['first']
            last_activity = row['last']

            # Calculate success rate
            self.cursor.execute(
                "SELECT COUNT(*) as success FROM activities WHERE agent_id = ? AND status IN ('success', 'communicated')",
                (agent_id,)
            )
            success_count = self.cursor.fetchone()['success']
            success_rate = (success_count / total * 100) if total > 0 else None

            return AgentStats(
                agent_id=agent_id,
                total_activities=total,
                activity_types=action_types,
                first_activity=first_activity,
                last_activity=last_activity,
                success_rate=success_rate
            )

        except Exception as e:
            logger.error(f"Failed to get agent stats: {e}")
            return None
        finally:
            self.disconnect()

    def get_all_agents(self) -> List[str]:
        """Get list of all agents in notebook"""
        try:
            if not self.connect():
                return []

            self.cursor.execute(
                "SELECT DISTINCT agent_id FROM activities ORDER BY agent_id"
            )
            agents = [row[0] for row in self.cursor.fetchall()]
            return agents

        except Exception as e:
            logger.error(f"Failed to get agent list: {e}")
            return []
        finally:
            self.disconnect()

    def get_top_agents(self, limit: int = 10) -> List[Tuple[str, int]]:
        """Get most active agents by activity count"""
        try:
            if not self.connect():
                return []

            self.cursor.execute(
                "SELECT agent_id, COUNT(*) as count FROM activities GROUP BY agent_id ORDER BY count DESC LIMIT ?",
                (limit,)
            )
            return [(row[0], row[1]) for row in self.cursor.fetchall()]

        except Exception as e:
            logger.error(f"Failed to get top agents: {e}")
            return []
        finally:
            self.disconnect()

    def get_system_health_metrics(self) -> Dict[str, Any]:
        """
        Get overall system health metrics from activity log

        Returns:
            Dictionary with health metrics:
            - total_activities: Total activity count
            - active_agents: Number of unique agents
            - date_range: Start and end timestamps
            - activities_per_agent: Average activities per agent
            - success_rate: Overall success rate
        """
        try:
            if not self.connect():
                return {}

            # Total activities
            self.cursor.execute("SELECT COUNT(*) as count FROM activities")
            total_activities = self.cursor.fetchone()['count']

            # Active agents
            self.cursor.execute("SELECT COUNT(DISTINCT agent_id) as count FROM activities")
            active_agents = self.cursor.fetchone()['count']

            # Date range
            self.cursor.execute(
                "SELECT MIN(timestamp) as start, MAX(timestamp) as end FROM activities"
            )
            row = self.cursor.fetchone()
            start_time = row['start']
            end_time = row['end']

            # Success rate
            self.cursor.execute(
                "SELECT COUNT(*) as success FROM activities WHERE status IN ('success', 'communicated')"
            )
            success_count = self.cursor.fetchone()['success']
            success_rate = (success_count / total_activities * 100) if total_activities > 0 else 0

            metrics = {
                'total_activities': total_activities,
                'active_agents': active_agents,
                'date_range': {
                    'start': start_time,
                    'end': end_time
                },
                'activities_per_agent': total_activities / active_agents if active_agents > 0 else 0,
                'success_rate': success_rate,
                'timestamp': datetime.now().isoformat()
            }

            return metrics

        except Exception as e:
            logger.error(f"Failed to get system health metrics: {e}")
            return {}
        finally:
            self.disconnect()

    def get_correlation_chain(self, correlation_id: str) -> List[Activity]:
        """Get all activities in a correlation chain"""
        try:
            if not self.connect():
                return []

            self.cursor.execute(
                "SELECT * FROM activities WHERE correlation_id = ? ORDER BY timestamp",
                (correlation_id,)
            )
            rows = self.cursor.fetchall()

            activities = [
                Activity(
                    timestamp=row['timestamp'],
                    agent_id=row['agent_id'],
                    agent_name=row['agent_name'],
                    action_type=row['action_type'],
                    action_detail=row['action_detail'],
                    status=row['status'],
                    result=row['result'],
                    correlation_id=row['correlation_id']
                )
                for row in rows
            ]

            return activities

        except Exception as e:
            logger.error(f"Failed to get correlation chain: {e}")
            return []
        finally:
            self.disconnect()

    def export_for_analysis(self, agent_id: str, hours: int = 24) -> Dict[str, Any]:
        """
        Export agent activities in format suitable for TAA1 analysis

        Args:
            agent_id: Agent to analyze
            hours: Number of recent hours to include

        Returns:
            Dictionary with analysis-ready data
        """
        try:
            # Get stats
            stats = self.get_agent_stats(agent_id)
            if not stats:
                return {'error': f'No data for agent {agent_id}'}

            # Get recent activities
            activities = self.get_agent_activities(agent_id, hours=hours)

            # Group by action type
            by_action_type = {}
            for activity in activities:
                if activity.action_type not in by_action_type:
                    by_action_type[activity.action_type] = []
                by_action_type[activity.action_type].append(asdict(activity))

            return {
                'agent_id': agent_id,
                'analysis_timestamp': datetime.now().isoformat(),
                'time_window_hours': hours,
                'stats': asdict(stats),
                'activities_count': len(activities),
                'by_action_type': {
                    action: len(items)
                    for action, items in by_action_type.items()
                },
                'recent_activities': [asdict(a) for a in activities[:100]],
                'action_type_samples': {
                    action: items[:5]
                    for action, items in by_action_type.items()
                }
            }

        except Exception as e:
            logger.error(f"Failed to export for analysis: {e}")
            return {'error': str(e)}


def get_notebook_api() -> ScientificNotebookAPI:
    """Factory function to get API instance"""
    return ScientificNotebookAPI()


if __name__ == '__main__':
    """Demo/test the API"""
    api = ScientificNotebookAPI()

    print("\n" + "=" * 70)
    print("SCIENTIFIC NOTEBOOK API - DEMO")
    print("=" * 70)

    # Get system health
    print("\n1. System Health Metrics:")
    health = api.get_system_health_metrics()
    for key, value in health.items():
        print(f"   {key}: {value}")

    # Get top agents
    print("\n2. Top 5 Most Active Agents:")
    top_agents = api.get_top_agents(5)
    for agent_id, count in top_agents:
        print(f"   {agent_id}: {count} activities")

    # Get stats for top agent
    if top_agents:
        top_agent = top_agents[0][0]
        print(f"\n3. Stats for {top_agent}:")
        stats = api.get_agent_stats(top_agent)
        if stats:
            print(f"   Total Activities: {stats.total_activities}")
            print(f"   Success Rate: {stats.success_rate:.1f}%")
            print(f"   First Activity: {stats.first_activity}")
            print(f"   Last Activity: {stats.last_activity}")
            print(f"   Activity Types: {stats.activity_types}")

        # Get export for analysis
        print(f"\n4. Export for TAA1 Analysis:")
        export = api.export_for_analysis(top_agent, hours=24)
        if 'error' not in export:
            print(f"   Analysis Timestamp: {export['analysis_timestamp']}")
            print(f"   Total Activities (24h): {export['activities_count']}")
            print(f"   Action Types: {export['by_action_type']}")
        else:
            print(f"   Error: {export['error']}")

    print("\n" + "=" * 70)
    print("API READY FOR TAA1 USE")
    print("=" * 70)
