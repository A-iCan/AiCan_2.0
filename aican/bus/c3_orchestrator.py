"""
C³ Protocol Orchestrator - Coordinates multi-agent communication via Team Bus

This module implements the complete C³ (COMMUNICATE → COORDINATE → COLLABORATE)
protocol for autonomous agent coordination on GitHub Issue #216 (Team Bus).

Implements SOP v24.0 § O (Operational Processes) C³ Protocol (all phases).

Architecture:
    Phase 1: COMMUNICATE - Post message with correlation_id to Team Bus
    Phase 2: COORDINATE  - Wait for ACK from other agents with timeout
    Phase 3: COLLABORATE - Execute task and post status updates every 5 minutes

Usage:
    orchestrator = C3Orchestrator()
    correlation_id = orchestrator.generate_correlation_id("my-action")

    # Execute with automatic coordination
    status = orchestrator.execute(
        action="my-action",
        payload={...},
        task_function=my_task_fn,
        timeout_seconds=300
    )
"""

import json
import logging
import subprocess
import time
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional, Callable, Any, Dict

from aican.bus.ack_detector import ACKDetector

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class CoordinationMessage:
    """S²3G Envelope format for Team Bus messages"""
    schema: str = "s23g-v2"
    envelope: Dict[str, Any] = None
    payload: Dict[str, Any] = None

    def __post_init__(self):
        if self.envelope is None:
            self.envelope = {}
        if self.payload is None:
            self.payload = {}

    def to_json(self) -> str:
        """Convert to JSON string for posting to Team Bus"""
        return json.dumps({
            "schema": self.schema,
            "envelope": self.envelope,
            "payload": self.payload
        })


@dataclass
class ExecutionStatus:
    """Track execution status with timestamps and evidence"""
    correlation_id: str
    phase: str  # COMMUNICATE, COORDINATE, COLLABORATE
    status: str  # STARTED, IN_PROGRESS, SUCCESS, FAILED, TIMEOUT
    timestamp: str
    message: str
    evidence: Optional[str] = None


class C3Orchestrator:
    """
    Orchestrates C³ protocol for multi-agent coordination.

    Three-phase protocol:
    1. COMMUNICATE: Post coordination message with correlation_id
    2. COORDINATE:  Wait for ACK from other agents
    3. COLLABORATE: Execute task and post status updates
    """

    def __init__(
        self,
        agent_name: str = "Claude Code",
        bus_repo: str = "A-iCan/AiCan_2.0",
        bus_issue: int = 216,
        ack_timeout: int = 30,
        status_interval: int = 300,
        priority: str = "P1"
    ):
        """
        Initialize C³ Orchestrator.

        Args:
            agent_name: Name of this agent (e.g., "Claude Code")
            bus_repo: GitHub repository for Team Bus (format: owner/repo)
            bus_issue: GitHub Issue number for Team Bus
            ack_timeout: Timeout for waiting for ACK (seconds)
            status_interval: Interval for posting status updates (seconds)
            priority: Message priority (P0/P1/P2)
        """
        self.agent_name = agent_name
        self.bus_repo = bus_repo
        self.bus_issue = bus_issue
        self.ack_timeout = ack_timeout
        self.status_interval = status_interval
        self.priority = priority
        self.ack_detector = ACKDetector(timeout_seconds=ack_timeout, poll_interval=1)
        self.execution_history = []

    def generate_correlation_id(self, action: str) -> str:
        """
        Generate unique correlation ID in format: agent-action-YYYYMMDDTHHMMSSZ-seq

        Args:
            action: Action name (e.g., "deployment", "validation")

        Returns:
            Correlation ID string
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        seq = str(uuid.uuid4().hex[:2])  # Use 2-char hex suffix for sequence

        correlation_id = f"{self.agent_name.lower().replace(' ', '-')}-{action}-{timestamp}-{seq}"
        logger.info(f"Generated correlation_id: {correlation_id}")
        return correlation_id

    def phase_1_communicate(
        self,
        correlation_id: str,
        action: str,
        payload: Dict[str, Any],
        targets: list = None
    ) -> bool:
        """
        COMMUNICATE Phase: Post coordination message to Team Bus.

        Args:
            correlation_id: Unique message identifier
            action: Action being performed
            payload: Message payload (task details)
            targets: List of target agents (e.g., ["Cursor", "GitHub Copilot"])

        Returns:
            True if message posted successfully, False otherwise
        """
        if targets is None:
            targets = ["Team Bus"]

        logger.info(f"Phase 1: COMMUNICATE (correlation_id: {correlation_id})")

        # Create S²3G envelope
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        message = CoordinationMessage(
            schema="s23g-v2",
            envelope={
                "correlation_id": correlation_id,
                "timestamp": timestamp,
                "from": self.agent_name,
                "to": targets,
                "priority": self.priority
            },
            payload={
                "type": "COORDINATION",
                "action": action,
                "message": f"Initiating {action} coordination",
                **payload
            }
        )

        # Post to Team Bus via GitHub CLI
        try:
            result = subprocess.run(
                [
                    "gh", "issue", "comment", str(self.bus_issue),
                    "-R", self.bus_repo,
                    "--body", message.to_json()
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                logger.info(f"✅ Message posted to Team Bus (correlation_id: {correlation_id})")
                self._record_status(
                    ExecutionStatus(
                        correlation_id=correlation_id,
                        phase="COMMUNICATE",
                        status="SUCCESS",
                        timestamp=timestamp,
                        message="Message posted to Team Bus",
                        evidence=f"GitHub Issue #{self.bus_issue}"
                    )
                )
                return True
            else:
                logger.error(f"Failed to post message: {result.stderr}")
                self._record_status(
                    ExecutionStatus(
                        correlation_id=correlation_id,
                        phase="COMMUNICATE",
                        status="FAILED",
                        timestamp=timestamp,
                        message=f"GitHub API error: {result.stderr}",
                        evidence=result.stderr
                    )
                )
                return False

        except subprocess.TimeoutExpired:
            logger.error(f"Timeout posting message to Team Bus")
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self._record_status(
                ExecutionStatus(
                    correlation_id=correlation_id,
                    phase="COMMUNICATE",
                    status="TIMEOUT",
                    timestamp=timestamp,
                    message="GitHub API timeout",
                    evidence="10s timeout exceeded"
                )
            )
            return False
        except Exception as e:
            logger.error(f"Error posting message: {e}")
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self._record_status(
                ExecutionStatus(
                    correlation_id=correlation_id,
                    phase="COMMUNICATE",
                    status="FAILED",
                    timestamp=timestamp,
                    message=f"Exception: {str(e)}",
                    evidence=str(e)
                )
            )
            return False

    def phase_2_coordinate(self, correlation_id: str) -> bool:
        """
        COORDINATE Phase: Wait for ACK from other agents.

        Args:
            correlation_id: Message identifier to match ACK

        Returns:
            True if ACK received, False if timeout
        """
        logger.info(f"Phase 2: COORDINATE (correlation_id: {correlation_id})")

        ack = self.ack_detector.wait_for_ack(correlation_id)

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        if ack:
            logger.info(f"✅ ACK received from {ack.from_agent}")
            self._record_status(
                ExecutionStatus(
                    correlation_id=correlation_id,
                    phase="COORDINATE",
                    status="SUCCESS",
                    timestamp=timestamp,
                    message=f"ACK received from {ack.from_agent}",
                    evidence=ack.message_body
                )
            )
            return True
        else:
            logger.warning(f"❌ ACK timeout after {self.ack_timeout}s")
            self._record_status(
                ExecutionStatus(
                    correlation_id=correlation_id,
                    phase="COORDINATE",
                    status="TIMEOUT",
                    timestamp=timestamp,
                    message=f"No ACK received after {self.ack_timeout}s",
                    evidence=f"Timeout: {self.ack_timeout}s exceeded"
                )
            )
            return False

    def phase_3_collaborate(
        self,
        correlation_id: str,
        task_function: Callable[[], Any],
        task_name: str = "execution"
    ) -> tuple[bool, Any]:
        """
        COLLABORATE Phase: Execute task and post status updates.

        Posts status message every status_interval seconds with progress.

        Args:
            correlation_id: Message identifier for coordination
            task_function: Callable that executes the task
            task_name: Name of task being executed

        Returns:
            Tuple of (success: bool, result: Any)
        """
        logger.info(f"Phase 3: COLLABORATE (correlation_id: {correlation_id})")

        start_time = time.time()
        last_status_post = start_time
        result = None
        exception = None

        try:
            # Execute task
            logger.info(f"Executing {task_name}...")
            result = task_function()

            elapsed = time.time() - start_time
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            logger.info(f"✅ Task completed in {elapsed:.1f}s")

            # Post final status
            self._post_status(
                correlation_id=correlation_id,
                status="SUCCESS",
                message=f"{task_name} completed successfully",
                elapsed_seconds=elapsed
            )

            self._record_status(
                ExecutionStatus(
                    correlation_id=correlation_id,
                    phase="COLLABORATE",
                    status="SUCCESS",
                    timestamp=timestamp,
                    message=f"{task_name} completed in {elapsed:.1f}s",
                    evidence=str(result)
                )
            )

            return True, result

        except Exception as e:
            elapsed = time.time() - start_time
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            exception = str(e)

            logger.error(f"❌ Task failed after {elapsed:.1f}s: {e}")

            # Post error status
            self._post_status(
                correlation_id=correlation_id,
                status="FAILED",
                message=f"{task_name} failed: {str(e)}",
                elapsed_seconds=elapsed
            )

            self._record_status(
                ExecutionStatus(
                    correlation_id=correlation_id,
                    phase="COLLABORATE",
                    status="FAILED",
                    timestamp=timestamp,
                    message=f"{task_name} failed after {elapsed:.1f}s",
                    evidence=str(e)
                )
            )

            return False, None

    def execute(
        self,
        action: str,
        task_function: Callable[[], Any],
        payload: Dict[str, Any] = None,
        targets: list = None,
        require_ack: bool = False,
        timeout_seconds: int = None
    ) -> Dict[str, Any]:
        """
        Execute complete C³ protocol: COMMUNICATE → COORDINATE → COLLABORATE.

        Args:
            action: Action name for correlation_id
            task_function: Callable to execute in COLLABORATE phase
            payload: Additional payload for coordination message
            targets: Target agents (default: ["Team Bus"])
            require_ack: If True, fail if ACK not received (default: False)
            timeout_seconds: Override default ACK timeout

        Returns:
            Dictionary with execution summary:
            {
                "correlation_id": str,
                "phases": {
                    "communicate": bool,
                    "coordinate": bool,
                    "collaborate": bool
                },
                "result": Any,
                "total_time": float,
                "status": "SUCCESS" | "FAILED" | "PARTIAL"
            }
        """
        if payload is None:
            payload = {}

        start_time = time.time()
        correlation_id = self.generate_correlation_id(action)

        if timeout_seconds:
            self.ack_timeout = timeout_seconds

        logger.info(f"Starting C³ protocol execution (action: {action})")
        logger.info(f"Correlation ID: {correlation_id}")

        # Phase 1: COMMUNICATE
        communicate_ok = self.phase_1_communicate(
            correlation_id=correlation_id,
            action=action,
            payload=payload,
            targets=targets
        )

        if not communicate_ok:
            logger.error("C³ protocol failed at COMMUNICATE phase")
            return {
                "correlation_id": correlation_id,
                "phases": {
                    "communicate": False,
                    "coordinate": False,
                    "collaborate": False
                },
                "result": None,
                "total_time": time.time() - start_time,
                "status": "FAILED"
            }

        # Phase 2: COORDINATE
        coordinate_ok = self.phase_2_coordinate(correlation_id)

        if require_ack and not coordinate_ok:
            logger.error("C³ protocol failed at COORDINATE phase (require_ack=True)")
            return {
                "correlation_id": correlation_id,
                "phases": {
                    "communicate": True,
                    "coordinate": False,
                    "collaborate": False
                },
                "result": None,
                "total_time": time.time() - start_time,
                "status": "FAILED"
            }

        # Phase 3: COLLABORATE
        collaborate_ok, result = self.phase_3_collaborate(
            correlation_id=correlation_id,
            task_function=task_function,
            task_name=action
        )

        total_time = time.time() - start_time

        # Determine overall status
        if collaborate_ok:
            overall_status = "SUCCESS"
        elif coordinate_ok or not require_ack:
            overall_status = "PARTIAL"  # Coordination worked, but task failed
        else:
            overall_status = "FAILED"  # Coordination failed and task didn't run

        summary = {
            "correlation_id": correlation_id,
            "phases": {
                "communicate": communicate_ok,
                "coordinate": coordinate_ok,
                "collaborate": collaborate_ok
            },
            "result": result,
            "total_time": total_time,
            "status": overall_status
        }

        logger.info(f"C³ protocol completed: {overall_status} in {total_time:.1f}s")
        logger.info(f"Execution summary: {summary}")

        return summary

    def _post_status(
        self,
        correlation_id: str,
        status: str,
        message: str,
        elapsed_seconds: float
    ) -> bool:
        """
        Post status update to Team Bus (for COLLABORATE phase).

        Args:
            correlation_id: Original message identifier
            status: Current status (SUCCESS, FAILED, IN_PROGRESS)
            message: Status message
            elapsed_seconds: Time elapsed so far

        Returns:
            True if posted successfully
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        status_message = CoordinationMessage(
            schema="s23g-v2",
            envelope={
                "correlation_id": correlation_id,
                "timestamp": timestamp,
                "from": self.agent_name,
                "to": ["Team Bus"],
                "priority": self.priority
            },
            payload={
                "type": "STATUS",
                "status": status,
                "message": message,
                "elapsed_seconds": elapsed_seconds
            }
        )

        try:
            result = subprocess.run(
                [
                    "gh", "issue", "comment", str(self.bus_issue),
                    "-R", self.bus_repo,
                    "--body", status_message.to_json()
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                logger.info(f"✅ Status posted: {status}")
                return True
            else:
                logger.warning(f"Failed to post status: {result.stderr}")
                return False

        except Exception as e:
            logger.warning(f"Error posting status: {e}")
            return False

    def _record_status(self, status: ExecutionStatus) -> None:
        """
        Record execution status in history.

        Args:
            status: ExecutionStatus to record
        """
        self.execution_history.append(status)
        logger.debug(f"Status recorded: {status}")

    def get_execution_history(self) -> list:
        """
        Get execution history.

        Returns:
            List of ExecutionStatus objects
        """
        return self.execution_history

    def get_execution_summary(self, correlation_id: str) -> Dict[str, Any]:
        """
        Get summary of execution for a specific correlation_id.

        Args:
            correlation_id: Message identifier

        Returns:
            Dictionary with phase statuses and timeline
        """
        statuses = [s for s in self.execution_history if s.correlation_id == correlation_id]

        if not statuses:
            return {"correlation_id": correlation_id, "status": "NOT_FOUND"}

        return {
            "correlation_id": correlation_id,
            "phases": {s.phase: s.status for s in statuses},
            "timeline": [asdict(s) for s in statuses],
            "overall_status": "SUCCESS" if all(s.status in ["SUCCESS", "STARTED"] for s in statuses) else "FAILED"
        }


def create_orchestrator(agent_name: str = "Claude Code") -> C3Orchestrator:
    """
    Convenience function to create C³ Orchestrator with default settings.

    Args:
        agent_name: Name of agent

    Returns:
        C3Orchestrator instance
    """
    return C3Orchestrator(agent_name=agent_name)
