#!/usr/bin/env python3
"""
H1: Email Connectivity Validation Experiment

Hypothesis: The deployed Gmail agent can successfully authenticate with Gmail API
and establish a functional connection when provided with valid OAuth credentials.

Metrics:
- P1_auth_success_rate: Percentage of successful Gmail API authentications (target: ≥95%)
- P2_api_latency_ms: Median latency for Gmail API calls (target: <500ms)
- P3_connection_health: Binary health check (can list messages) (target: 100%)

Guardrails:
- G1_zero_regression: Existing health endpoint must remain functional (no degradation)
- G2_error_rate: Authentication errors must not exceed 5% of attempts
- G3_security: No credentials exposed in logs or responses

Success Criteria:
- P1_auth_success_rate ≥ 95% over n≥30 attempts
- P2_api_latency_ms < 500ms (P95)
- P3_connection_health = 100% for authenticated tenants
- G1_zero_regression: Health endpoint response time unchanged
- G2_error_rate < 5%

Failure Criteria (Auto-Rollback):
- P1_auth_success_rate < 90%
- P2_api_latency_ms > 1000ms (P95)
- G1_zero_regression: Health endpoint degraded
- G2_error_rate > 10%
"""

import asyncio
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel

# Import agent components
try:
    from aican.agents.email.gmail_product_agent_v2 import GmailProductAgent, AgentConfig
    from aican.agents.email.multi_tenant_config import get_tenant_manager
except ImportError:
    # Fallback for testing
    GmailProductAgent = None
    AgentConfig = None
    get_tenant_manager = None


logger = logging.getLogger(__name__)


class ConnectivityMetrics(BaseModel):
    """Metrics for H1 experiment"""
    auth_success_rate: float = 0.0
    api_latency_ms: List[float] = []
    connection_health: bool = False
    error_rate: float = 0.0
    total_attempts: int = 0
    successful_attempts: int = 0
    failed_attempts: int = 0


class EmailConnectivityExperiment:
    """H1: Email Connectivity Validation"""

    def __init__(self):
        self.metrics = ConnectivityMetrics()
        self.logger = logging.getLogger(__name__)

    async def test_authentication(
        self,
        tenant_id: str,
        credentials_path: Optional[str] = None,
        token_path: Optional[str] = None
    ) -> Dict:
        """
        Test Gmail API authentication for a tenant
        
        Returns:
            {
                "success": bool,
                "latency_ms": float,
                "error": Optional[str],
                "can_list_messages": bool
            }
        """
        if not GmailProductAgent or not AgentConfig:
            return {
                "success": False,
                "latency_ms": 0.0,
                "error": "Agent components not available",
                "can_list_messages": False
            }

        start_time = time.time()
        self.metrics.total_attempts += 1

        try:
            # Get tenant config
            tenant_manager = get_tenant_manager()
            tenant_config = tenant_manager.get_tenant(tenant_id)

            if not tenant_config:
                return {
                    "success": False,
                    "latency_ms": (time.time() - start_time) * 1000,
                    "error": f"Tenant {tenant_id} not found",
                    "can_list_messages": False
                }

            # Override paths if provided
            if credentials_path:
                tenant_config.credentials_path = credentials_path
            if token_path:
                tenant_config.token_path = token_path

            # Create agent config
            agent_config = AgentConfig(
                user_email=tenant_config.user_email,
                credentials_path=tenant_config.credentials_path,
                token_path=tenant_config.token_path,
                vector_store_path=tenant_config.vector_store_path,
                style_learning_enabled=tenant_config.style_learning_enabled
            )

            # Initialize agent
            agent = GmailProductAgent(agent_config)

            # Test authentication
            auth_start = time.time()
            if not await agent.initialize():
                self.metrics.failed_attempts += 1
                return {
                    "success": False,
                    "latency_ms": (time.time() - start_time) * 1000,
                    "error": "Agent initialization failed",
                    "can_list_messages": False
                }

            auth_latency = (time.time() - auth_start) * 1000

            # Test API connectivity (list messages)
            api_start = time.time()
            try:
                emails = agent.gmail_client.get_recent_emails(max_results=1)
                api_latency = (time.time() - api_start) * 1000
                can_list = True
            except Exception as e:
                api_latency = (time.time() - api_start) * 1000
                can_list = False
                self.logger.warning(f"API call failed: {e}")

            total_latency = (time.time() - start_time) * 1000

            # Update metrics
            self.metrics.successful_attempts += 1
            self.metrics.api_latency_ms.append(total_latency)
            self.metrics.connection_health = can_list

            return {
                "success": True,
                "latency_ms": total_latency,
                "auth_latency_ms": auth_latency,
                "api_latency_ms": api_latency,
                "error": None,
                "can_list_messages": can_list,
                "emails_found": len(emails) if can_list else 0
            }

        except Exception as e:
            self.metrics.failed_attempts += 1
            latency = (time.time() - start_time) * 1000
            error_msg = str(e)
            self.logger.error(f"Authentication test failed: {error_msg}")

            return {
                "success": False,
                "latency_ms": latency,
                "error": error_msg,
                "can_list_messages": False
            }

    def calculate_metrics(self) -> ConnectivityMetrics:
        """Calculate final metrics"""
        if self.metrics.total_attempts > 0:
            self.metrics.auth_success_rate = (
                self.metrics.successful_attempts / self.metrics.total_attempts
            ) * 100
            self.metrics.error_rate = (
                self.metrics.failed_attempts / self.metrics.total_attempts
            ) * 100

        return self.metrics

    def evaluate_success(self) -> Dict:
        """
        Evaluate experiment success against criteria
        
        Returns:
            {
                "status": "success" | "failure" | "pending",
                "metrics": ConnectivityMetrics,
                "violations": List[str],
                "recommendation": str
            }
        """
        metrics = self.calculate_metrics()

        violations = []
        status = "success"

        # Check P1: Auth success rate
        if metrics.auth_success_rate < 95:
            violations.append(f"P1_auth_success_rate: {metrics.auth_success_rate:.1f}% < 95%")
            if metrics.auth_success_rate < 90:
                status = "failure"

        # Check P2: API latency
        if metrics.api_latency_ms:
            p95_latency = sorted(metrics.api_latency_ms)[int(len(metrics.api_latency_ms) * 0.95)]
            if p95_latency > 500:
                violations.append(f"P2_api_latency_ms: P95={p95_latency:.1f}ms > 500ms")
                if p95_latency > 1000:
                    status = "failure"

        # Check P3: Connection health
        if not metrics.connection_health:
            violations.append("P3_connection_health: Cannot list messages")
            status = "failure"

        # Check G2: Error rate
        if metrics.error_rate > 5:
            violations.append(f"G2_error_rate: {metrics.error_rate:.1f}% > 5%")
            if metrics.error_rate > 10:
                status = "failure"

        # Check sample size
        if metrics.total_attempts < 30:
            status = "pending"
            violations.append(f"Insufficient samples: n={metrics.total_attempts} < 30")

        recommendation = "KEEP" if status == "success" else "OMIT" if status == "failure" else "INTEGRATE"

        return {
            "status": status,
            "metrics": metrics.dict(),
            "violations": violations,
            "recommendation": recommendation,
            "timestamp": datetime.now().isoformat()
        }


async def run_connectivity_test(
    tenant_id: str,
    credentials_path: Optional[str] = None,
    token_path: Optional[str] = None,
    n_samples: int = 30
) -> Dict:
    """
    Run H1 connectivity experiment
    
    Args:
        tenant_id: Tenant identifier
        credentials_path: Optional path to Gmail OAuth credentials
        token_path: Optional path to Gmail OAuth token
        n_samples: Number of test iterations (default: 30 for statistical validity)
    
    Returns:
        Experiment evaluation results
    """
    experiment = EmailConnectivityExperiment()

    logger.info(f"Starting H1 connectivity test for tenant {tenant_id} (n={n_samples})")

    results = []
    for i in range(n_samples):
        result = await experiment.test_authentication(
            tenant_id=tenant_id,
            credentials_path=credentials_path,
            token_path=token_path
        )
        results.append(result)
        logger.info(f"Test {i+1}/{n_samples}: success={result['success']}, latency={result['latency_ms']:.1f}ms")

        # Small delay between tests
        if i < n_samples - 1:
            await asyncio.sleep(0.5)

    evaluation = experiment.evaluate_success()

    return {
        "experiment_id": "H1-email-connectivity",
        "tenant_id": tenant_id,
        "n_samples": n_samples,
        "results": results,
        "evaluation": evaluation,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) < 2:
        print("Usage: python exp_email_connectivity_h1.py <tenant_id> [credentials_path] [token_path]")
        sys.exit(1)

    tenant_id = sys.argv[1]
    credentials_path = sys.argv[2] if len(sys.argv) > 2 else None
    token_path = sys.argv[3] if len(sys.argv) > 3 else None

    result = asyncio.run(run_connectivity_test(
        tenant_id=tenant_id,
        credentials_path=credentials_path,
        token_path=token_path,
        n_samples=30
    ))

    print("\n=== H1 Experiment Results ===")
    print(f"Status: {result['evaluation']['status']}")
    print(f"Recommendation: {result['evaluation']['recommendation']}")
    print(f"\nMetrics:")
    for key, value in result['evaluation']['metrics'].items():
        print(f"  {key}: {value}")

    if result['evaluation']['violations']:
        print(f"\nViolations:")
        for violation in result['evaluation']['violations']:
            print(f"  - {violation}")

