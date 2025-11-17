#!/usr/bin/env python3
"""
CG Orchestrator - Research & Monetization Lead for AiCan_2.0 Ecosystem

This module implements the [A]iCan Dev Scientific Method orchestration system,
coordinating experiments across DevApp and DevAge through bus messages and
GitHub Actions.

Key Responsibilities:
1. Process bus DIRECTIVE messages addressed to CG
2. Design and execute experiments (H/E pairs)
3. Orchestrate CC async jobs and Cursor sessions
4. Manage experiment registry and results
5. Post STATUS/ERROR messages to bus
6. Trigger coordination-dispatch workflows

Architecture:
- Reads bus messages from Issue #216
- Maintains idempotency for duplicate prevention
- Coordinates via repository_dispatch to coordination-dispatch.yml
- Enforces Dev Scientific Method (H0M + KIO + F²S²)

Usage:
    # Process pending bus directives
    python3 -m aican.orchestrator.cg_orchestrator --process-bus

    # Design new experiment
    python3 -m aican.orchestrator.cg_orchestrator \
        --design-experiment H1 \
        --description "DevApp monetizable scaffolder"

    # Run specific experiment
    python3 -m aican.orchestrator.cg_orchestrator \
        --run-experiment H1/E1

References:
    - aican/orchestrator/bus_schema_v3.py (bus protocol)
    - aican/science/rapid_experiment_runner.py (experiment execution)
    - experiments/registry.json (experiment tracking)
"""

import asyncio
import json
import subprocess
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, asdict

from aican.orchestrator.bus_schema_v3 import (
    BusMessageV3,
    Actor,
    Priority,
    MessageType,
    create_status_message,
    create_coordination_message,
)
from aican.orchestrator.bus_client import BusClientV3, get_bus_client_v3
from aican.science.rapid_experiment_runner import RapidExperimentRunner
from aican.science.dev_method import Hypothesis, MetricSpec

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)


@dataclass
class ExperimentSpec:
    """Specification for a single experiment."""
    hypothesis_id: str
    experiment_id: str
    description: str
    target_surface: str  # DevApp | DevAge | Platform
    branch: str
    change_paths: List[str]
    metrics: List[MetricSpec]
    guardrail_tests: List[str]
    priority: Priority
    created_at: str = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        d = asdict(self)
        # Convert MetricSpec objects to dicts
        d['metrics'] = [asdict(m) for m in self.metrics]
        return d


class CGOrchestrator:
    """
    CG (Research & Monetization Lead) Orchestrator.

    Implements the [A]iCan Dev Scientific Method with:
    - Bus-driven DIRECTIVE processing
    - Hypothesis generation and experiment design
    - Coordination via repository_dispatch
    - Zero regression enforcement
    """

    def __init__(self, workspace: str = '/home/user/AiCan_2.0'):
        self.workspace = Path(workspace)
        self.bus_client = get_bus_client_v3(actor=Actor.CG)
        self.experiment_runner = RapidExperimentRunner(workspace=str(workspace))

        # Experiment registry
        self.registry_path = self.workspace / 'experiments' / 'registry.json'
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)

        # Processed directives tracking (idempotency)
        self.processed_keys: Set[str] = set()

        # Issue #216 URL (bus coordination hub)
        self.bus_issue_url = "https://github.com/A-iCan/AiCan_2.0/issues/525"

    async def process_bus_directives(self, limit: int = 10):
        """
        Process pending bus DIRECTIVE messages addressed to CG.

        Args:
            limit: Maximum number of directives to process in one run
        """
        logger.info("cg_processing_bus_directives", limit=limit)

        processed_count = 0

        # Listen for DIRECTIVE messages
        async for message in self.bus_client.listen_v3(
            target_filter="CG",
            poll_interval=0.5,
            timeout=10.0,  # Quick scan
            skip_duplicates=True
        ):
            # Only process DIRECTIVE messages
            if message.type != MessageType.DIRECTIVE.value:
                continue

            # Check if already processed
            if message.idempotency_key in self.processed_keys:
                logger.debug(
                    "cg_directive_already_processed",
                    idempotency_key=message.idempotency_key
                )
                continue

            # Process directive
            try:
                await self._process_directive(message)
                self.processed_keys.add(message.idempotency_key)
                processed_count += 1

                if processed_count >= limit:
                    logger.info("cg_directive_limit_reached", count=processed_count)
                    break

            except Exception as e:
                logger.error(
                    "cg_directive_processing_failed",
                    idempotency_key=message.idempotency_key,
                    error=str(e)
                )
                # Post ERROR to bus
                await self._post_error(
                    correlation_id=message.correlation_id,
                    priority=message.priority,
                    summary=f"Failed to process DIRECTIVE: {str(e)}",
                    pointers={"original_directive": message.get_cloudevents_id()}
                )

        logger.info("cg_bus_processing_complete", processed=processed_count)

    async def _process_directive(self, message: BusMessageV3):
        """
        Process a single DIRECTIVE message.

        Directive types:
        - RUN_EXPERIMENT: Execute specific H/E pair
        - DESIGN_EXPERIMENT: Create new experiment from hypothesis
        - GENERATE_HYPOTHESES: Auto-generate hypotheses from pending work
        """
        # Start latency measurement (H1/E1 experiment metric)
        start_time = time.monotonic()

        logger.info(
            "cg_processing_directive",
            correlation_id=message.correlation_id,
            message_event=message.event,
            notes=message.notes
        )

        # Extract directive type from event field
        directive_type = message.metadata.get('directive_kind', 'UNKNOWN')

        try:
            if directive_type == 'RUN_EXPERIMENT':
                await self._run_experiment_directive(message, start_time)
            elif directive_type == 'DESIGN_EXPERIMENT':
                await self._design_experiment_directive(message, start_time)
            elif directive_type == 'GENERATE_HYPOTHESES':
                await self._generate_hypotheses_directive(message, start_time)
            else:
                logger.warning(
                    "cg_unknown_directive_type",
                    directive_type=directive_type,
                    correlation_id=message.correlation_id
                )
        finally:
            # Calculate latency in milliseconds
            latency_ms = (time.monotonic() - start_time) * 1000

            logger.info(
                "cg_directive_processed",
                correlation_id=message.correlation_id,
                directive_type=directive_type,
                latency_ms=latency_ms
            )

    async def _run_experiment_directive(self, message: BusMessageV3, start_time: float):
        """Execute RUN_EXPERIMENT directive."""
        hypothesis_id = message.metadata.get('hypothesis_id')
        experiment_id = message.metadata.get('experiment_id')
        branch = message.metadata.get('branch')

        if not all([hypothesis_id, experiment_id, branch]):
            raise ValueError(
                f"Missing required fields: hypothesis_id={hypothesis_id}, "
                f"experiment_id={experiment_id}, branch={branch}"
            )

        logger.info(
            "cg_running_experiment",
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            branch=branch
        )

        # Trigger coordination-dispatch workflow
        await self._trigger_coordination_dispatch(
            source="CG",
            correlation_id=message.correlation_id,
            idempotency_key=f"cg-exp-{hypothesis_id}-{experiment_id}",
            directive_kind="RUN_EXPERIMENT",
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            branch=branch,
            pointers=message.pointers
        )

        # Calculate latency
        latency_ms = (time.monotonic() - start_time) * 1000

        # Post STATUS to bus
        await self._post_status(
            correlation_id=message.correlation_id,
            priority=message.priority,
            summary=f"Triggered coordination-dispatch for {hypothesis_id}/{experiment_id}",
            pointers={
                "issue": self.bus_issue_url,
                "branch": f"https://github.com/A-iCan/AiCan_2.0/tree/{branch}"
            },
            latency_ms=latency_ms
        )

    async def _design_experiment_directive(self, message: BusMessageV3, start_time: float):
        """Execute DESIGN_EXPERIMENT directive."""
        hypothesis_id = message.metadata.get('hypothesis_id')
        description = message.metadata.get('description')
        change_paths = message.metadata.get('change_paths', [])

        if not all([hypothesis_id, description]):
            raise ValueError(
                f"Missing required fields: hypothesis_id={hypothesis_id}, "
                f"description={description}"
            )

        logger.info(
            "cg_designing_experiment",
            hypothesis_id=hypothesis_id,
            description=description
        )

        # Generate hypothesis
        hypothesis = self.experiment_runner.generate_hypothesis_from_changes(
            hypothesis_id=hypothesis_id,
            description=description,
            change_paths=change_paths
        )

        # Add to registry
        self._add_experiment_to_registry(
            hypothesis_id=hypothesis_id,
            experiment_id="E1",  # First experiment for this hypothesis
            description=description,
            target_surface=message.metadata.get('target_surface', 'Platform'),
            branch=f"feature/{hypothesis_id.lower()}-e1-{self._slugify(description)}",
            change_paths=change_paths,
            metrics=hypothesis.metrics,
            guardrail_tests=hypothesis.guardrail_tests,
            priority=Priority(message.priority),
            status="PENDING"
        )

        # Calculate latency
        latency_ms = (time.monotonic() - start_time) * 1000

        # Post STATUS to bus
        await self._post_status(
            correlation_id=message.correlation_id,
            priority=message.priority,
            summary=f"Designed experiment {hypothesis_id}/E1",
            pointers={
                "issue": self.bus_issue_url,
                "hypothesis_doc": f"docs/hypotheses/{hypothesis_id}_*.md",
                "registry": "experiments/registry.json"
            },
            latency_ms=latency_ms
        )

    async def _generate_hypotheses_directive(self, message: BusMessageV3, start_time: float):
        """Execute GENERATE_HYPOTHESES directive."""
        logger.info("cg_generating_hypotheses")

        # Calculate latency
        latency_ms = (time.monotonic() - start_time) * 1000

        # This would scan pending work and generate hypotheses
        # For now, post a STATUS acknowledging the request
        await self._post_status(
            correlation_id=message.correlation_id,
            priority=message.priority,
            summary="Hypothesis generation requested - feature not yet implemented",
            pointers={"issue": self.bus_issue_url},
            latency_ms=latency_ms
        )

    async def _trigger_coordination_dispatch(
        self,
        source: str,
        correlation_id: str,
        idempotency_key: str,
        directive_kind: str,
        hypothesis_id: str,
        experiment_id: str,
        branch: str,
        pointers: Dict[str, str]
    ):
        """
        Trigger coordination-dispatch.yml workflow via repository_dispatch.

        Uses gh CLI to send repository_dispatch event.
        """
        payload = {
            "source": source,
            "correlation_id": correlation_id,
            "idempotency_key": idempotency_key,
            "issue": 525,
            "pointers": [self.bus_issue_url] + list(pointers.values()),
            "directive_kind": directive_kind,
            "hypothesis_id": hypothesis_id,
            "experiment_id": experiment_id,
            "branch": branch
        }

        logger.info(
            "cg_triggering_coordination_dispatch",
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            branch=branch
        )

        try:
            # Use gh CLI to trigger repository_dispatch
            cmd = [
                'gh', 'api',
                'repos/A-iCan/AiCan_2.0/dispatches',
                '-X', 'POST',
                '-F', 'event_type=coordination-dispatch',
                '-f', f'client_payload={json.dumps(payload)}'
            ]

            result = subprocess.run(
                cmd,
                cwd=self.workspace,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                logger.info(
                    "cg_coordination_dispatch_triggered",
                    hypothesis_id=hypothesis_id,
                    experiment_id=experiment_id
                )
            else:
                logger.error(
                    "cg_coordination_dispatch_failed",
                    error=result.stderr,
                    hypothesis_id=hypothesis_id,
                    experiment_id=experiment_id
                )
                raise RuntimeError(f"Failed to trigger coordination-dispatch: {result.stderr}")

        except Exception as e:
            logger.error(
                "cg_coordination_dispatch_error",
                error=str(e),
                hypothesis_id=hypothesis_id,
                experiment_id=experiment_id
            )
            raise

    def _add_experiment_to_registry(
        self,
        hypothesis_id: str,
        experiment_id: str,
        description: str,
        target_surface: str,
        branch: str,
        change_paths: List[str],
        metrics: List[MetricSpec],
        guardrail_tests: List[str],
        priority: Priority,
        status: str = "PENDING"
    ):
        """Add experiment to registry.json."""
        # Load registry
        registry = self._load_registry()

        # Create experiment entry
        experiment = {
            "hypothesis_id": hypothesis_id,
            "experiment_id": experiment_id,
            "description": description,
            "target_surface": target_surface,
            "status": status,
            "branch": branch,
            "pr_url": None,
            "change_paths": change_paths,
            "metrics": {
                "specs": [asdict(m) for m in metrics],
                "baseline": None,
                "variant": None,
                "outcome": None
            },
            "guardrail_tests": guardrail_tests,
            "priority": priority.value if isinstance(priority, Priority) else priority,
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "completed_at": None
        }

        # Add to registry
        registry['experiments'].append(experiment)
        registry['metadata']['last_updated'] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        # Save registry
        self._save_registry(registry)

        logger.info(
            "cg_experiment_added_to_registry",
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            status=status
        )

    def _load_registry(self) -> Dict[str, Any]:
        """Load experiments registry."""
        if not self.registry_path.exists():
            return {
                "schema": "v1",
                "description": "AiCan Dev Scientific Method - Experiment Registry",
                "experiments": [],
                "metadata": {
                    "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "last_updated": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "version": "1.0.0"
                }
            }

        with open(self.registry_path, 'r') as f:
            return json.load(f)

    def _save_registry(self, registry: Dict[str, Any]):
        """Save experiments registry."""
        with open(self.registry_path, 'w') as f:
            json.dump(registry, f, indent=2)

    async def _post_status(
        self,
        correlation_id: str,
        priority: str,
        summary: str,
        pointers: Optional[Dict[str, str]] = None,
        latency_ms: Optional[float] = None
    ):
        """
        Post STATUS message to bus.

        Args:
            correlation_id: Correlation ID for tracking
            priority: Priority level
            summary: Status summary message
            pointers: Optional pointers to resources
            latency_ms: Optional processing latency in milliseconds (H1/E1 metric)
        """
        metadata = {}
        if latency_ms is not None:
            metadata["metrics"] = {"cg_directive_latency_ms": latency_ms}

        await self.bus_client.post_status_v3(
            correlation_id=correlation_id,
            priority=Priority(priority) if isinstance(priority, str) else priority,
            status="update",
            pointers=pointers or {},
            notes=summary,
            metadata=metadata
        )

    async def _post_error(
        self,
        correlation_id: str,
        priority: str,
        summary: str,
        pointers: Optional[Dict[str, str]] = None
    ):
        """Post ERROR message to bus."""
        # Use COORDINATION type with error event
        await self.bus_client.post_message_v3(
            msg_type=MessageType.COORDINATION,
            priority=Priority(priority) if isinstance(priority, str) else priority,
            correlation_id=correlation_id,
            event="error:processing_failed",
            pointers=pointers or {},
            notes=summary,
            metadata={"error": True}
        )

    def _slugify(self, text: str) -> str:
        """Convert text to slug (lowercase, hyphenated)."""
        return text[:40].lower().replace(' ', '-').replace('_', '-')

    def _generate_correlation_id(self, prefix: str = "cg") -> str:
        """Generate a new correlation ID."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        random_suffix = hashlib.md5(
            f"{timestamp}{prefix}".encode()
        ).hexdigest()[:6]
        return f"{prefix}-{timestamp[:8]}-{random_suffix}"


async def main():
    """CLI entry point for CG orchestrator."""
    import argparse

    parser = argparse.ArgumentParser(
        description='CG Orchestrator - Research & Monetization Lead'
    )

    parser.add_argument(
        '--process-bus',
        action='store_true',
        help='Process pending bus DIRECTIVE messages'
    )

    parser.add_argument(
        '--design-experiment',
        type=str,
        metavar='H-ID',
        help='Design new experiment for hypothesis ID'
    )

    parser.add_argument(
        '--description',
        type=str,
        help='Experiment description'
    )

    parser.add_argument(
        '--change-paths',
        type=str,
        nargs='+',
        help='Files that will be changed'
    )

    args = parser.parse_args()

    orchestrator = CGOrchestrator()

    if args.process_bus:
        await orchestrator.process_bus_directives()

    elif args.design_experiment and args.description:
        # Create DIRECTIVE message for experiment design
        correlation_id = orchestrator._generate_correlation_id()

        await orchestrator.bus_client.post_message_v3(
            msg_type=MessageType.DIRECTIVE,
            priority=Priority.P1,
            correlation_id=correlation_id,
            target=["CG"],
            event="cg:design_experiment",
            metadata={
                "directive_kind": "DESIGN_EXPERIMENT",
                "hypothesis_id": args.design_experiment,
                "description": args.description,
                "change_paths": args.change_paths or [],
                "target_surface": "Platform"
            },
            notes=f"Design experiment {args.design_experiment}: {args.description}"
        )

        # Process it
        await orchestrator.process_bus_directives(limit=1)

    else:
        parser.print_help()


if __name__ == '__main__':
    asyncio.run(main())
