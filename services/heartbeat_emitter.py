#!/usr/bin/env python3
"""
STATUS Heartbeat Emitter Service
Emits periodic health and KPI heartbeats to the Team Bus

SOP v22.2.3 Compliant | v3 Schema | F²S² Principles

Usage:
    python3 services/heartbeat_emitter.py --interval 60 --agent-id CC --priority P2

Features:
- 60s periodic STATUS heartbeats (configurable)
- Health monitoring (OK/WARNING/CRITICAL)
- KPI tracking (latency, throughput, error rate)
- GitHub checkpoint tracking (last comment_id/timestamp)
- Exponential backoff on bus write failures (2s → 60s max)
- Graceful shutdown (SIGTERM/SIGINT)
- No message storms (rate limiting)
"""

import asyncio
import json
import logging
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
import subprocess
import psutil
import argparse

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/tmp/heartbeat_emitter.log')
    ]
)
logger = logging.getLogger(__name__)


class HeartbeatEmitter:
    """Emits periodic STATUS heartbeats to the bus with health and KPI data"""

    def __init__(
        self,
        interval: int = 60,
        agent_id: str = "CC",
        agent_name: str = "Claude Code",
        priority: str = "P2",
        bus_issue_number: int = 216,
        bus_repo: str = "teano-uTTu-9788/AiCan_2.0",
        bus_jsonl_path: Optional[str] = None
    ):
        self.interval = interval
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.priority = priority
        self.bus_issue_number = bus_issue_number
        self.bus_repo = bus_repo

        # Bus JSONL path
        if bus_jsonl_path is None:
            repo_root = Path(__file__).parent.parent
            self.bus_jsonl_path = repo_root / "DevAge" / "bus" / "message_bus.jsonl"
        else:
            self.bus_jsonl_path = Path(bus_jsonl_path)

        self.bus_jsonl_path.parent.mkdir(parents=True, exist_ok=True)

        # State tracking
        self.running = False
        self.start_time = time.time()
        self.heartbeat_count = 0
        self.last_github_comment_id = None
        self.last_github_comment_ts = None
        self.consecutive_failures = 0

        # KPI tracking
        self.kpis = {
            "heartbeats_sent": 0,
            "heartbeats_failed": 0,
            "last_latency_ms": 0,
            "avg_latency_ms": 0,
            "error_rate_pct": 0.0
        }

        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)

    def _handle_shutdown(self, signum, frame):
        """Handle graceful shutdown on SIGTERM/SIGINT"""
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.running = False

    def _get_health_status(self) -> Dict[str, Any]:
        """
        Get system health status

        Returns:
            health: OK/WARNING/CRITICAL
            cpu_percent, memory_percent, disk_percent
        """
        try:
            cpu_percent = psutil.cpu_percent(interval=0.5)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            # Determine health status
            health = "OK"
            if cpu_percent > 85 or memory.percent > 85 or disk.percent > 85:
                health = "WARNING"
            if cpu_percent > 95 or memory.percent > 95 or disk.percent > 95:
                health = "CRITICAL"

            return {
                "health": health,
                "cpu_percent": round(cpu_percent, 1),
                "memory_percent": round(memory.percent, 1),
                "disk_percent": round(disk.used / disk.total * 100, 1),
                "load_avg": list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0, 0, 0]
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "health": "UNKNOWN",
                "error": str(e)
            }

    def _get_last_github_checkpoint(self) -> Dict[str, Any]:
        """
        Get last GitHub comment checkpoint from issue #216

        Returns:
            comment_id, timestamp, or None if unavailable
        """
        try:
            # Use gh CLI to get last comment
            result = subprocess.run(
                [
                    'gh', 'api',
                    f'repos/{self.bus_repo}/issues/{self.bus_issue_number}/comments',
                    '--jq', '.[-1] | {id: .id, created_at: .created_at}'
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0 and result.stdout.strip():
                data = json.loads(result.stdout)
                self.last_github_comment_id = data.get('id')
                self.last_github_comment_ts = data.get('created_at')
                return {
                    "comment_id": self.last_github_comment_id,
                    "timestamp": self.last_github_comment_ts
                }
            else:
                return {"comment_id": None, "timestamp": None, "note": "No comments or API error"}
        except Exception as e:
            logger.warning(f"Failed to get GitHub checkpoint: {e}")
            return {"comment_id": None, "timestamp": None, "error": str(e)}

    def _build_heartbeat_message(self) -> Dict[str, Any]:
        """Build v3 schema STATUS heartbeat message"""
        timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        health_data = self._get_health_status()
        github_checkpoint = self._get_last_github_checkpoint()

        # Calculate uptime
        uptime_seconds = int(time.time() - self.start_time)

        # Update KPIs
        total_heartbeats = self.kpis["heartbeats_sent"] + self.kpis["heartbeats_failed"]
        if total_heartbeats > 0:
            self.kpis["error_rate_pct"] = round(
                (self.kpis["heartbeats_failed"] / total_heartbeats) * 100, 2
            )

        message = {
            "schema": "v3",
            "type": "STATUS",
            "priority": self.priority,
            "timestamp": timestamp,
            "correlation_id": f"heartbeat-{self.agent_id.lower()}-{int(time.time())}",
            "idempotency_key": f"{self.agent_id.lower()}-heartbeat-{self.heartbeat_count}",
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "to": ["ALL"],
            "sender": self.agent_name,
            "outcome": "HEARTBEAT",
            "summary": f"{self.agent_name} heartbeat #{self.heartbeat_count} - {health_data['health']}",
            "payload": {
                "heartbeat_number": self.heartbeat_count,
                "uptime_seconds": uptime_seconds,
                "health": health_data,
                "kpis": {
                    "heartbeats_sent": self.kpis["heartbeats_sent"],
                    "heartbeats_failed": self.kpis["heartbeats_failed"],
                    "last_latency_ms": self.kpis["last_latency_ms"],
                    "avg_latency_ms": self.kpis["avg_latency_ms"],
                    "error_rate_pct": self.kpis["error_rate_pct"]
                },
                "github_checkpoint": github_checkpoint,
                "interval_seconds": self.interval
            },
            "verification": {
                "timestamp": timestamp,
                "method": "system_metrics"
            }
        }

        return message

    def _write_to_jsonl_bus(self, message: Dict[str, Any]) -> bool:
        """
        Write message to local JSONL bus with atomic append

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(self.bus_jsonl_path, 'a') as f:
                json.dump(message, f, separators=(',', ':'))
                f.write('\n')
            return True
        except Exception as e:
            logger.error(f"Failed to write to JSONL bus: {e}")
            return False

    def _post_to_github_bus(self, message: Dict[str, Any]) -> bool:
        """
        Post message to GitHub issue #216 as bus comment

        Returns:
            True if successful, False otherwise
        """
        try:
            # Format as bus code block
            bus_message = f"```bus\n{json.dumps(message, indent=2)}\n```"

            result = subprocess.run(
                [
                    'gh', 'issue', 'comment',
                    str(self.bus_issue_number),
                    '-R', self.bus_repo,
                    '--body', bus_message
                ],
                capture_output=True,
                text=True,
                timeout=15
            )

            if result.returncode == 0:
                logger.info(f"✅ Posted heartbeat #{self.heartbeat_count} to GitHub bus")
                return True
            else:
                logger.error(f"GitHub post failed: {result.stderr[:200]}")
                return False
        except Exception as e:
            logger.error(f"Failed to post to GitHub bus: {e}")
            return False

    async def _emit_heartbeat(self) -> bool:
        """
        Emit a single heartbeat to both JSONL and GitHub buses

        Returns:
            True if successful, False otherwise
        """
        start_time = time.time()

        try:
            message = self._build_heartbeat_message()

            # Write to JSONL bus (always)
            jsonl_success = self._write_to_jsonl_bus(message)

            # Post to GitHub bus (with rate limiting - every 10th heartbeat or on health change)
            github_success = True
            health_status = message["payload"]["health"]["health"]

            # Post to GitHub if:
            # 1. Every 10th heartbeat (every 10 minutes at 60s interval)
            # 2. Health status is WARNING or CRITICAL
            # 3. First heartbeat
            should_post_github = (
                self.heartbeat_count % 10 == 0 or
                health_status in ["WARNING", "CRITICAL"] or
                self.heartbeat_count == 0
            )

            if should_post_github:
                github_success = self._post_to_github_bus(message)

            # Calculate latency
            latency_ms = round((time.time() - start_time) * 1000, 2)
            self.kpis["last_latency_ms"] = latency_ms

            # Update average latency
            if self.kpis["heartbeats_sent"] > 0:
                self.kpis["avg_latency_ms"] = round(
                    (self.kpis["avg_latency_ms"] * self.kpis["heartbeats_sent"] + latency_ms) /
                    (self.kpis["heartbeats_sent"] + 1),
                    2
                )
            else:
                self.kpis["avg_latency_ms"] = latency_ms

            success = jsonl_success and github_success

            if success:
                self.kpis["heartbeats_sent"] += 1
                self.consecutive_failures = 0
                logger.info(
                    f"Heartbeat #{self.heartbeat_count} emitted successfully "
                    f"(health={health_status}, latency={latency_ms}ms)"
                )
            else:
                self.kpis["heartbeats_failed"] += 1
                self.consecutive_failures += 1
                logger.warning(f"Heartbeat #{self.heartbeat_count} failed")

            return success

        except Exception as e:
            logger.error(f"Heartbeat emission failed: {e}")
            self.kpis["heartbeats_failed"] += 1
            self.consecutive_failures += 1
            return False

    def _calculate_backoff_delay(self) -> int:
        """
        Calculate exponential backoff delay based on consecutive failures

        Returns:
            Delay in seconds (2s → 60s max)
        """
        if self.consecutive_failures == 0:
            return 0

        # Exponential backoff: 2s, 4s, 8s, 16s, 32s, 60s (max)
        delay = min(2 ** self.consecutive_failures, 60)
        return delay

    async def run(self):
        """Main heartbeat loop"""
        self.running = True
        logger.info(
            f"Starting heartbeat emitter: interval={self.interval}s, "
            f"agent={self.agent_id}, priority={self.priority}"
        )
        logger.info(f"Bus JSONL: {self.bus_jsonl_path}")
        logger.info(f"Bus GitHub: {self.bus_repo}#{self.bus_issue_number}")

        while self.running:
            try:
                # Emit heartbeat
                await self._emit_heartbeat()
                self.heartbeat_count += 1

                # Calculate next interval with backoff
                backoff_delay = self._calculate_backoff_delay()
                if backoff_delay > 0:
                    logger.warning(
                        f"Backoff delay: {backoff_delay}s due to {self.consecutive_failures} "
                        f"consecutive failures"
                    )
                    await asyncio.sleep(backoff_delay)

                # Wait for next interval
                await asyncio.sleep(self.interval)

            except asyncio.CancelledError:
                logger.info("Heartbeat loop cancelled")
                break
            except Exception as e:
                logger.error(f"Unexpected error in heartbeat loop: {e}")
                await asyncio.sleep(self.interval)

        logger.info(
            f"Heartbeat emitter stopped. Total: {self.heartbeat_count} heartbeats, "
            f"Success: {self.kpis['heartbeats_sent']}, Failed: {self.kpis['heartbeats_failed']}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="STATUS Heartbeat Emitter Service",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--interval', type=int, default=60,
        help='Heartbeat interval in seconds (default: 60)'
    )
    parser.add_argument(
        '--agent-id', type=str, default='CC',
        help='Agent ID (default: CC)'
    )
    parser.add_argument(
        '--agent-name', type=str, default='Claude Code',
        help='Agent name (default: Claude Code)'
    )
    parser.add_argument(
        '--priority', type=str, default='P2',
        choices=['P0', 'P1', 'P2', 'P3'],
        help='Message priority (default: P2)'
    )
    parser.add_argument(
        '--bus-issue', type=int, default=216,
        help='GitHub issue number for bus (default: 216)'
    )
    parser.add_argument(
        '--bus-repo', type=str, default='teano-uTTu-9788/AiCan_2.0',
        help='GitHub repository for bus (default: teano-uTTu-9788/AiCan_2.0)'
    )
    parser.add_argument(
        '--bus-jsonl', type=str, default=None,
        help='Path to bus JSONL file (default: DevAge/bus/message_bus.jsonl)'
    )

    args = parser.parse_args()

    emitter = HeartbeatEmitter(
        interval=args.interval,
        agent_id=args.agent_id,
        agent_name=args.agent_name,
        priority=args.priority,
        bus_issue_number=args.bus_issue,
        bus_repo=args.bus_repo,
        bus_jsonl_path=args.bus_jsonl
    )

    try:
        asyncio.run(emitter.run())
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received, shutting down...")
        sys.exit(0)


if __name__ == "__main__":
    main()
