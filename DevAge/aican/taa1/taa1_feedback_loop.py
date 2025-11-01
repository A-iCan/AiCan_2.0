#!/usr/bin/env python3
"""
TAA1 Feedback Loop - Autonomous Improvement Recommendations
Processes scientist recommendations and executes improvement actions

Architecture:
- Read recommendations from message bus (posted by scientist_agent_optimized)
- Filter by type and priority
- Execute recommendations via appropriate agent/mechanism
- Track execution and outcomes
- Enable continuous autonomous system improvement

This completes the TAA1 autonomous improvement loop:
Scientific Notebook → Scientist Agent → Recommendations → Feedback Loop → Execution → Improvement
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - [TAA1_FEEDBACK] - %(levelname)s - %(message)s"
)

# Paths
BUS_PATH = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
RECOMMENDATIONS_LOG = Path("/Users/nguythe/DevAge/logs/taa1_recommendations.log")


class RecommendationStatus(Enum):
    """Recommendation processing status"""

    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"


class RecommendationProcessor:
    """Process and execute TAA1 recommendations"""

    def __init__(self):
        self.processed_recommendations = set()
        self.execution_count = 0
        self.success_count = 0
        self.failure_count = 0

    def read_bus_messages(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Read recommendation messages from bus"""
        messages = []
        try:
            if not BUS_PATH.exists():
                return messages

            with open(BUS_PATH, "r") as f:
                lines = f.readlines()
                for line in reversed(lines[-limit:]):
                    try:
                        msg = json.loads(line.strip())
                        if (
                            msg.get("type") == "RECOMMENDATION"
                            and msg.get("from") == "TAA_Scientist"
                        ):
                            messages.append(msg)
                    except json.JSONDecodeError:
                        continue

            return list(reversed(messages))

        except Exception as e:
            logger.error(f"Failed to read bus messages: {e}")
            return []

    def filter_recommendations(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter new recommendations that haven't been processed"""
        new_recommendations = []
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            correlation_id = msg.get("correlation_id", "")
            if correlation_id not in self.processed_recommendations:
                new_recommendations.append(msg)
                self.processed_recommendations.add(correlation_id)

        return new_recommendations

    def log_recommendation(self, recommendation: Dict[str, Any], status: str, notes: str = ""):
        """Log recommendation processing"""
        try:
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "correlation_id": recommendation.get("correlation_id"),
                "title": recommendation.get("recommendation", {}).get("title", "unknown"),
                "status": status,
                "notes": notes,
                "source": "TAA1_Scientist",
                "directive": recommendation.get("recommendation", {}).get("directive"),
            }

            with open(RECOMMENDATIONS_LOG, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

        except Exception as e:
            logger.warning(f"Failed to log recommendation: {e}")

    async def execute_system_health_review(self, recommendation: Dict[str, Any]) -> bool:
        """Execute system health review recommendation"""
        try:
            logger.info(f"Executing SYSTEM_HEALTH_REVIEW recommendation")

            rec_data = recommendation.get("recommendation", {})
            findings = rec_data.get("findings", [])
            recommendations = rec_data.get("recommendations", [])

            logger.info(f"  Found {len(findings)} issues:")
            for finding in findings[:3]:  # Show top 3
                logger.info(f"    - {finding.get('type')}: {finding.get('details')}")

            logger.info(f"  Generated {len(recommendations)} improvement actions:")
            for rec in recommendations[:3]:  # Show top 3
                logger.info(f"    - [{rec.get('priority')}] {rec.get('action')}")
                logger.info(f"      Directive: {rec.get('directive')}")

            # Post improvements to bus for other agents to execute
            self._post_improvement_directive(recommendation)

            self.log_recommendation(recommendation, "completed", "System health review executed")
            self.success_count += 1
            return True

        except Exception as e:
            logger.error(f"Failed to execute system health review: {e}")
            self.log_recommendation(recommendation, "failed", str(e))
            self.failure_count += 1
            return False

    async def execute_agent_optimization(self, recommendation: Dict[str, Any]) -> bool:
        """Execute agent optimization recommendation"""
        try:
            rec_data = recommendation.get("recommendation", {})
            agent_id = rec_data.get("agent_id", "unknown")
            analysis = rec_data.get("analysis", {})

            logger.info(f"Executing AGENT_OPTIMIZATION for {agent_id}")

            success_rate = analysis.get("success_rate", 100)
            activity_count = analysis.get("activity_count_24h", 0)

            logger.info(f"  Agent Status:")
            logger.info(f"    - Success Rate: {success_rate:.1f}%")
            logger.info(f"    - Activities (24h): {activity_count}")

            recommendations = analysis.get("recommendations", [])
            if recommendations:
                logger.info(f"  Improvement Actions:")
                for rec in recommendations:
                    logger.info(f"    - [{rec.get('priority')}] {rec.get('action')}")

                # Post optimization directive
                self._post_improvement_directive(recommendation)

            self.log_recommendation(recommendation, "completed", f"Optimization for {agent_id}")
            self.success_count += 1
            return True

        except Exception as e:
            logger.error(f"Failed to execute agent optimization: {e}")
            self.log_recommendation(recommendation, "failed", str(e))
            self.failure_count += 1
            return False

    def _post_improvement_directive(self, recommendation: Dict[str, Any]):
        """Post improvement directive to bus for agent execution"""
        try:
            directive = {
                "timestamp": datetime.now().isoformat(),
                "from": "TAA1_FeedbackLoop",
                "to": "ORCHESTRATOR",
                "type": "IMPROVEMENT_DIRECTIVE",
                "content": f"Execute improvements from TAA1 recommendation",
                "correlation_id": recommendation.get("correlation_id"),
                "source_recommendation": recommendation.get("correlation_id"),
                "actions": recommendation.get("recommendation", {}).get("recommendations", []),
            }

            with open(BUS_PATH, "a") as f:
                f.write(json.dumps(directive) + "\n")

            logger.info(f"  Posted improvement directive to orchestrator")

        except Exception as e:
            logger.warning(f"Failed to post directive: {e}")

    async def process_recommendations(
        self, recommendations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Process and execute recommendations"""
        results = {
            "total": len(recommendations),
            "executed": 0,
            "succeeded": 0,
            "failed": 0,
            "details": [],
        }

        for recommendation in recommendations:
            try:
                directive = recommendation.get("recommendation", {}).get("directive", "")
                self.execution_count += 1

                if directive == "SYSTEM_HEALTH_REVIEW":
                    success = await self.execute_system_health_review(recommendation)
                elif directive == "AGENT_OPTIMIZATION":
                    success = await self.execute_agent_optimization(recommendation)
                else:
                    logger.info(f"Unknown directive type: {directive}")
                    self.log_recommendation(recommendation, "rejected", "Unknown directive type")
                    success = False

                results["executed"] += 1
                results["details"].append({"directive": directive, "success": success})

                # Yield control
                await asyncio.sleep(0.1)

            except Exception as e:
                logger.error(f"Failed to process recommendation: {e}")
                results["details"].append({"error": str(e)})

        results["succeeded"] = self.success_count
        results["failed"] = self.failure_count
        return results

    async def run_feedback_loop(self, interval_seconds: int = 300):
        """Run TAA1 feedback loop daemon"""
        logger.info("=" * 70)
        logger.info("TAA1 FEEDBACK LOOP STARTING")
        logger.info("=" * 70)

        cycle_number = 0
        while True:
            try:
                cycle_number += 1
                logger.info(f"\nFEEDBACK CYCLE {cycle_number}")

                # Read recommendations
                messages = self.read_bus_messages(limit=200)
                new_recommendations = self.filter_recommendations(messages)

                if new_recommendations:
                    logger.info(f"Found {len(new_recommendations)} new recommendations")

                    # Process recommendations
                    results = await self.process_recommendations(new_recommendations)

                    logger.info(f"Cycle {cycle_number} Summary:")
                    logger.info(f"  Total: {results['total']}")
                    logger.info(f"  Executed: {results['executed']}")
                    logger.info(f"  Succeeded: {results['succeeded']}")
                    logger.info(f"  Failed: {results['failed']}")
                else:
                    logger.info("No new recommendations")

                logger.info(f"Next check in {interval_seconds}s...")
                await asyncio.sleep(interval_seconds)

            except KeyboardInterrupt:
                logger.info("Shutting down feedback loop...")
                break
            except Exception as e:
                logger.error(f"Error in feedback cycle {cycle_number}: {e}")
                await asyncio.sleep(60)

    def run_sync(self, interval_seconds: int = 300):
        """Synchronous runner for compatibility"""
        asyncio.run(self.run_feedback_loop(interval_seconds))


async def main():
    """Main entry point"""
    processor = RecommendationProcessor()
    await processor.run_feedback_loop(interval_seconds=300)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--daemon":
        # Run as daemon
        processor = RecommendationProcessor()
        processor.run_sync(interval_seconds=300)
    else:
        # Run single cycle for testing
        processor = RecommendationProcessor()
        recommendations = processor.read_bus_messages(limit=50)
        new_recs = processor.filter_recommendations(recommendations)
        print(f"Found {len(new_recs)} new recommendations")

        if new_recs:
            results = asyncio.run(processor.process_recommendations(new_recs))
            print(f"Results: {results}")
        else:
            print("No new recommendations to process")
