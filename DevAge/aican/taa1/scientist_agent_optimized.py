#!/usr/bin/env python3
"""
Scientist Agent - Optimized Version
TAA1 Scientist for autonomous code quality analysis and improvement recommendations

Key Optimizations:
- Uses Scientific Notebook API for data access (no CPU-heavy parsing)
- Async/await pattern for I/O efficiency
- Batched analysis operations
- Minimal polling overhead with adaptive intervals
- Writes recommendations to bus for other agents to execute

Architecture:
- Poll Scientific Notebook every 5 minutes (adaptive)
- Analyze top agents' activities from past 24 hours
- Generate improvement recommendations
- Post recommendations to message bus for other agents
- Sleep between cycles to minimize CPU usage
"""

import asyncio
import json
import logging
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from taa1.scientific_notebook_api import AgentStats, ScientificNotebookAPI

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - [SCIENTIST] - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Bus integration
BUS_PATH = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")


class ScientistAgentOptimized:
    """Optimized Scientist Agent for TAA1"""

    def __init__(self, name: str = "TAA_Scientist"):
        self.name = name
        self.api = ScientificNotebookAPI()
        self.last_analysis = None
        self.analysis_count = 0
        self.cycles_run = 0

    def post_recommendation_to_bus(self, recommendation: Dict[str, Any]) -> bool:
        """Post analysis recommendation to message bus"""
        try:
            message = {
                "timestamp": datetime.now().isoformat(),
                "from": self.name,
                "type": "RECOMMENDATION",
                "content": recommendation.get("summary", ""),
                "recommendation": recommendation,
                "correlation_id": f"scientist_{int(time.time() * 1000)}",
                "directive": recommendation.get("directive", ""),
            }

            with open(BUS_PATH, "a") as f:
                f.write(json.dumps(message) + "\n")

            logger.info(f"Posted recommendation: {recommendation.get('title', 'unknown')}")
            return True

        except Exception as e:
            logger.error(f"Failed to post recommendation: {e}")
            return False

    def analyze_agent_activities(self, agent_id: str, hours: int = 24) -> Optional[Dict[str, Any]]:
        """
        Analyze activities for a specific agent

        Returns improvement recommendations based on activity patterns
        """
        try:
            # Get agent stats
            stats = self.api.get_agent_stats(agent_id)
            if not stats:
                return None

            # Get recent activities
            activities = self.api.get_activities(
                agent_id=agent_id,
                start_time=(datetime.now() - timedelta(hours=hours)).isoformat(),
                limit=100,
            )

            if not activities:
                return None

            # Analyze patterns
            analysis = {
                "agent_id": agent_id,
                "analysis_timestamp": datetime.now().isoformat(),
                "activity_count_24h": len(activities),
                "total_activities": stats.total_activities,
                "success_rate": stats.success_rate or 0,
                "findings": [],
                "recommendations": [],
            }

            # Check success rate
            if stats.success_rate and stats.success_rate < 95:
                analysis["findings"].append(
                    {
                        "type": "LOW_SUCCESS_RATE",
                        "severity": "HIGH",
                        "details": f"Success rate {stats.success_rate:.1f}% below 95% target",
                        "metric": stats.success_rate,
                    }
                )

                analysis["recommendations"].append(
                    {
                        "priority": "HIGH",
                        "action": "REVIEW_ERROR_LOGS",
                        "directive": f"Review {agent_id} error handling and implement retry logic",
                        "expected_improvement": "Increase success rate to >98%",
                    }
                )

            # Check activity volume consistency
            activities_per_hour = len(activities) / hours
            if activities_per_hour > 0:
                analysis["findings"].append(
                    {
                        "type": "ACTIVITY_VOLUME",
                        "severity": "INFO",
                        "details": f"Average {activities_per_hour:.1f} activities/hour",
                        "metric": activities_per_hour,
                    }
                )

            # Check for action type diversity
            action_types = {}
            for activity in activities:
                action_types[activity.action_type] = action_types.get(activity.action_type, 0) + 1

            if len(action_types) == 1:
                analysis["findings"].append(
                    {
                        "type": "LOW_ACTION_DIVERSITY",
                        "severity": "LOW",
                        "details": f"Only {list(action_types.keys())[0]} action type observed",
                        "metric": len(action_types),
                    }
                )

            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze {agent_id}: {e}")
            return None

    def analyze_system_health(self) -> Dict[str, Any]:
        """Analyze overall system health from consolidated data"""
        try:
            health = self.api.get_system_health_metrics()

            analysis = {
                "analysis_timestamp": datetime.now().isoformat(),
                "health_metrics": health,
                "system_status": "HEALTHY" if health.get("success_rate", 0) > 95 else "DEGRADED",
                "findings": [],
                "recommendations": [],
            }

            # Analyze global metrics
            if health.get("success_rate", 0) < 95:
                analysis["findings"].append(
                    {
                        "type": "SYSTEM_SUCCESS_RATE_LOW",
                        "severity": "HIGH",
                        "metric": health.get("success_rate", 0),
                    }
                )

                analysis["recommendations"].append(
                    {
                        "priority": "HIGH",
                        "action": "SYSTEM_HEALTH_REVIEW",
                        "directive": "Review system error logs and identify common failure modes",
                        "expected_improvement": "Increase system success rate to >98%",
                    }
                )

            # Check agent diversity
            if health.get("active_agents", 0) < 5:
                analysis["findings"].append(
                    {
                        "type": "LOW_AGENT_COUNT",
                        "severity": "MEDIUM",
                        "metric": health.get("active_agents", 0),
                    }
                )

            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze system health: {e}")
            return {}

    async def run_analysis_cycle(self):
        """Run one complete analysis cycle"""
        try:
            logger.info("=" * 70)
            logger.info(f"ANALYSIS CYCLE {self.cycles_run + 1} STARTING")
            logger.info("=" * 70)

            # Get all agents
            agents = self.api.get_all_agents()
            logger.info(f"Found {len(agents)} active agents")

            # Analyze system health
            logger.info("\n1. Analyzing System Health...")
            system_analysis = self.analyze_system_health()
            if system_analysis["recommendations"]:
                self.post_recommendation_to_bus(
                    {
                        "title": "System Health Analysis",
                        "summary": f"System status: {system_analysis.get('system_status')}. {len(system_analysis.get('recommendations', []))} recommendations.",
                        "directive": "SYSTEM_HEALTH_REVIEW",
                        "findings": system_analysis.get("findings", []),
                        "recommendations": system_analysis.get("recommendations", []),
                    }
                )
                self.analysis_count += 1

            # Analyze top agents
            logger.info("\n2. Analyzing Top Agents...")
            top_agents = self.api.get_top_agents(5)
            for agent_id, activity_count in top_agents:
                logger.info(f"   Analyzing {agent_id} ({activity_count} activities)...")
                analysis = self.analyze_agent_activities(agent_id, hours=24)

                if analysis and analysis.get("recommendations"):
                    self.post_recommendation_to_bus(
                        {
                            "title": f"Analysis: {agent_id}",
                            "summary": f"{agent_id}: {len(analysis.get('recommendations', []))} recommendations",
                            "directive": "AGENT_OPTIMIZATION",
                            "analysis": analysis,
                        }
                    )
                    self.analysis_count += 1

                # Minimize CPU: yield control
                await asyncio.sleep(0.1)

            logger.info(
                f"\n✅ Cycle Complete - Generated {self.analysis_count} total recommendations"
            )
            logger.info("=" * 70 + "\n")

            self.cycles_run += 1
            self.last_analysis = datetime.now()

        except Exception as e:
            logger.error(f"Analysis cycle failed: {e}")

    async def run_daemon(self, interval_seconds: int = 300):
        """Run scientist agent as daemon with adaptive polling"""
        logger.info(f"Starting {self.name} daemon (interval: {interval_seconds}s)")

        cycle_number = 0
        while True:
            try:
                cycle_number += 1
                await self.run_analysis_cycle()

                # Sleep with adaptive interval
                logger.info(f"Next analysis in {interval_seconds}s...")
                await asyncio.sleep(interval_seconds)

            except KeyboardInterrupt:
                logger.info("Shutting down scientist agent...")
                break
            except Exception as e:
                logger.error(f"Error in daemon cycle {cycle_number}: {e}")
                await asyncio.sleep(60)  # Sleep on error

    def run_sync(self, interval_seconds: int = 300):
        """Synchronous runner for compatibility"""
        asyncio.run(self.run_daemon(interval_seconds))


async def main():
    """Main entry point"""
    scientist = ScientistAgentOptimized()

    # Run daemon
    await scientist.run_daemon(interval_seconds=300)  # 5 minutes between cycles


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--daemon":
        # Run as daemon
        scientist = ScientistAgentOptimized()
        scientist.run_sync(interval_seconds=300)
    else:
        # Run single cycle for testing
        scientist = ScientistAgentOptimized()
        asyncio.run(scientist.run_analysis_cycle())
