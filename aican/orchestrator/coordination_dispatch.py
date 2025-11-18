#!/usr/bin/env python3
"""
Coordination Dispatch Helper Utilities

Provides helper functions for triggering GitHub repository_dispatch events
that invoke the coordination-dispatch.yml workflow.

Two integration patterns supported:
1. Direct GitHub API via gh CLI (recommended)
2. App-level API proxy at /api/cg-relay (if available)

Usage:
    from aican.orchestrator.coordination_dispatch import (
        trigger_coordination_dispatch_gh,
        trigger_coordination_dispatch_api,
        build_coordination_payload
    )

    # Pattern 1: Direct GitHub API
    trigger_coordination_dispatch_gh(
        hypothesis_id="H1",
        experiment_id="E1",
        branch="feature/h1-e1-devapp-scaffolder",
        correlation_id="cg-20251116-001"
    )

    # Pattern 2: App API proxy
    trigger_coordination_dispatch_api(
        hypothesis_id="H1",
        experiment_id="E1",
        branch="feature/h1-e1-devapp-scaffolder",
        correlation_id="cg-20251116-001",
        app_url="https://your-app-domain.com"
    )

References:
    - .github/workflows/coordination-dispatch.yml
    - aican/orchestrator/cg_orchestrator.py
"""

import json
import subprocess
from typing import Dict, List, Optional
from pathlib import Path
import hashlib
from datetime import datetime, timezone

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)


def build_coordination_payload(
    source: str,
    correlation_id: str,
    hypothesis_id: str,
    experiment_id: str,
    branch: str,
    directive_kind: str = "RUN_EXPERIMENT",
    issue: int = 525,
    pointers: Optional[List[str]] = None,
    idempotency_key: Optional[str] = None
) -> Dict[str, any]:
    """
    Build coordination-dispatch payload.

    Args:
        source: Source agent (CG, CC, CU, etc.)
        correlation_id: Correlation ID for tracking
        hypothesis_id: Hypothesis ID (e.g., "H1")
        experiment_id: Experiment ID (e.g., "E1")
        branch: Git branch name
        directive_kind: Type of directive (RUN_EXPERIMENT, VALIDATE, etc.)
        issue: GitHub issue number (default: 525)
        pointers: List of URLs to related resources
        idempotency_key: Optional idempotency key (auto-generated if None)

    Returns:
        Payload dictionary
    """
    if idempotency_key is None:
        idempotency_key = generate_idempotency_key(
            f"{source}-{hypothesis_id}-{experiment_id}"
        )

    if pointers is None:
        pointers = [
            f"https://github.com/A-iCan/AiCan_2.0/issues/{issue}"
        ]

    return {
        "source": source,
        "correlation_id": correlation_id,
        "idempotency_key": idempotency_key,
        "issue": issue,
        "pointers": pointers,
        "directive_kind": directive_kind,
        "hypothesis_id": hypothesis_id,
        "experiment_id": experiment_id,
        "branch": branch
    }


def trigger_coordination_dispatch_gh(
    hypothesis_id: str,
    experiment_id: str,
    branch: str,
    correlation_id: str,
    source: str = "CG",
    directive_kind: str = "RUN_EXPERIMENT",
    issue: int = 525,
    pointers: Optional[List[str]] = None,
    workspace: Optional[str] = None,
    timeout: int = 30
) -> bool:
    """
    Trigger coordination-dispatch workflow via GitHub API (gh CLI).

    This is the recommended pattern for triggering coordination workflows.

    Args:
        hypothesis_id: Hypothesis ID (e.g., "H1")
        experiment_id: Experiment ID (e.g., "E1")
        branch: Git branch name
        correlation_id: Correlation ID for tracking
        source: Source agent (default: "CG")
        directive_kind: Type of directive (default: "RUN_EXPERIMENT")
        issue: GitHub issue number (default: 525)
        pointers: Optional list of pointer URLs
        workspace: Optional workspace directory (default: current directory)
        timeout: Timeout in seconds (default: 30)

    Returns:
        True if successful, False otherwise

    Raises:
        subprocess.TimeoutExpired: If command times out
        subprocess.CalledProcessError: If command fails
    """
    payload = build_coordination_payload(
        source=source,
        correlation_id=correlation_id,
        hypothesis_id=hypothesis_id,
        experiment_id=experiment_id,
        branch=branch,
        directive_kind=directive_kind,
        issue=issue,
        pointers=pointers
    )

    logger.info(
        "triggering_coordination_dispatch_gh",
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
            cwd=workspace or Path.cwd(),
            capture_output=True,
            text=True,
            timeout=timeout
        )

        if result.returncode == 0:
            logger.info(
                "coordination_dispatch_triggered",
                hypothesis_id=hypothesis_id,
                experiment_id=experiment_id,
                correlation_id=correlation_id
            )
            return True
        else:
            logger.error(
                "coordination_dispatch_failed",
                error=result.stderr,
                hypothesis_id=hypothesis_id,
                experiment_id=experiment_id
            )
            return False

    except subprocess.TimeoutExpired:
        logger.error(
            "coordination_dispatch_timeout",
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            timeout=timeout
        )
        raise

    except Exception as e:
        logger.error(
            "coordination_dispatch_error",
            error=str(e),
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id
        )
        raise


def trigger_coordination_dispatch_api(
    hypothesis_id: str,
    experiment_id: str,
    branch: str,
    correlation_id: str,
    app_url: str,
    source: str = "CG",
    directive_kind: str = "RUN_EXPERIMENT",
    issue: int = 525,
    pointers: Optional[List[str]] = None,
    timeout: int = 30
) -> bool:
    """
    Trigger coordination-dispatch workflow via app API proxy.

    This pattern is useful when the app provides a /api/cg-relay endpoint
    that proxies to GitHub repository_dispatch.

    Args:
        hypothesis_id: Hypothesis ID (e.g., "H1")
        experiment_id: Experiment ID (e.g., "E1")
        branch: Git branch name
        correlation_id: Correlation ID for tracking
        app_url: App base URL (e.g., "https://your-app-domain.com")
        source: Source agent (default: "CG")
        directive_kind: Type of directive (default: "RUN_EXPERIMENT")
        issue: GitHub issue number (default: 525)
        pointers: Optional list of pointer URLs
        timeout: Timeout in seconds (default: 30)

    Returns:
        True if successful, False otherwise

    Raises:
        subprocess.TimeoutExpired: If command times out
        subprocess.CalledProcessError: If command fails
    """
    payload = build_coordination_payload(
        source=source,
        correlation_id=correlation_id,
        hypothesis_id=hypothesis_id,
        experiment_id=experiment_id,
        branch=branch,
        directive_kind=directive_kind,
        issue=issue,
        pointers=pointers
    )

    api_payload = {
        "event_type": "coordination-dispatch",
        "payload": payload
    }

    logger.info(
        "triggering_coordination_dispatch_api",
        hypothesis_id=hypothesis_id,
        experiment_id=experiment_id,
        branch=branch,
        app_url=app_url
    )

    try:
        # Use curl to POST to API endpoint
        cmd = [
            'curl', '-X', 'POST',
            f"{app_url}/api/cg-relay",
            '-H', 'Content-Type: application/json',
            '-d', json.dumps(api_payload)
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        if result.returncode == 0:
            logger.info(
                "coordination_dispatch_api_triggered",
                hypothesis_id=hypothesis_id,
                experiment_id=experiment_id,
                correlation_id=correlation_id,
                response=result.stdout
            )
            return True
        else:
            logger.error(
                "coordination_dispatch_api_failed",
                error=result.stderr,
                hypothesis_id=hypothesis_id,
                experiment_id=experiment_id
            )
            return False

    except subprocess.TimeoutExpired:
        logger.error(
            "coordination_dispatch_api_timeout",
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id,
            timeout=timeout
        )
        raise

    except Exception as e:
        logger.error(
            "coordination_dispatch_api_error",
            error=str(e),
            hypothesis_id=hypothesis_id,
            experiment_id=experiment_id
        )
        raise


def generate_idempotency_key(base: str) -> str:
    """
    Generate idempotency key from base string.

    Uses deterministic hash for consistent key generation.

    Args:
        base: Base string (e.g., "cg-h1-e1")

    Returns:
        Idempotency key (e.g., "cg-h1-e1-a1b2c3")
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    hash_suffix = hashlib.sha256(
        f"{base}{timestamp}".encode()
    ).hexdigest()[:8]

    return f"{base}-{hash_suffix}"


def generate_correlation_id(prefix: str = "cg") -> str:
    """
    Generate a new correlation ID.

    Args:
        prefix: Prefix for correlation ID (default: "cg")

    Returns:
        Correlation ID (e.g., "cg-20251116-a1b2c3")
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_suffix = hashlib.md5(
        f"{timestamp}{prefix}".encode()
    ).hexdigest()[:6]

    return f"{prefix}-{timestamp[:8]}-{random_suffix}"


if __name__ == '__main__':
    # Example usage
    import argparse

    parser = argparse.ArgumentParser(
        description='Trigger coordination-dispatch workflow'
    )

    parser.add_argument(
        '--hypothesis-id',
        required=True,
        help='Hypothesis ID (e.g., H1)'
    )

    parser.add_argument(
        '--experiment-id',
        required=True,
        help='Experiment ID (e.g., E1)'
    )

    parser.add_argument(
        '--branch',
        required=True,
        help='Git branch name'
    )

    parser.add_argument(
        '--correlation-id',
        help='Correlation ID (auto-generated if not provided)'
    )

    parser.add_argument(
        '--use-api',
        action='store_true',
        help='Use API proxy instead of gh CLI'
    )

    parser.add_argument(
        '--app-url',
        help='App URL for API proxy (required if --use-api)'
    )

    args = parser.parse_args()

    correlation_id = args.correlation_id or generate_correlation_id()

    if args.use_api:
        if not args.app_url:
            parser.error("--app-url is required when using --use-api")

        success = trigger_coordination_dispatch_api(
            hypothesis_id=args.hypothesis_id,
            experiment_id=args.experiment_id,
            branch=args.branch,
            correlation_id=correlation_id,
            app_url=args.app_url
        )
    else:
        success = trigger_coordination_dispatch_gh(
            hypothesis_id=args.hypothesis_id,
            experiment_id=args.experiment_id,
            branch=args.branch,
            correlation_id=correlation_id
        )

    if success:
        print(f"✅ Coordination dispatch triggered: {correlation_id}")
    else:
        print(f"❌ Coordination dispatch failed: {correlation_id}")
        exit(1)
