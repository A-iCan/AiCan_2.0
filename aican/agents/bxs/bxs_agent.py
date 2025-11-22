#!/usr/bin/env python3
"""
BXS Agent - Python wrapper for Binh Xập Xám game optimization API

Architecture influenced by:
- AWS GameLift: OpenTelemetry metrics, real-time latency tracking
- Meta Pluribus: Single-server efficiency, information set abstraction
- DeepMind AlphaZero: Self-play capability, policy+value network integration

Design Principles:
- F²S² (Fast, Safe, Simple, Scalable)
- Evidence-based observability (no claims without metrics)
- Anti-hallucination: All operations return structured, verifiable results
"""

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    raise ImportError(
        "BXSAgent requires 'requests' library. "
        "Install with: pip install requests"
    )

try:
    from pydantic import BaseModel, Field, field_validator
except ImportError:
    raise ImportError(
        "BXSAgent requires 'pydantic' library. "
        "Install with: pip install pydantic"
    )


class DeploymentTarget(str, Enum):
    """BXS deployment targets"""
    VERCEL = "vercel"
    GCP = "gcp"
    LOCAL = "local"


@dataclass
class BXSConfig:
    """
    BXS Agent configuration following AWS GameLift best practices

    Attributes:
        base_url: API endpoint (Vercel, GCP, or local)
        api_key: Optional authentication key
        timeout_ms: Request timeout in milliseconds (default: 5000ms per F²S²)
        max_retries: Max retry attempts for failed requests
        deployment: Deployment target (vercel, gcp, local)
        enable_metrics: Enable OpenTelemetry-style metrics collection
    """
    base_url: str
    api_key: Optional[str] = None
    timeout_ms: int = 5000
    max_retries: int = 3
    deployment: DeploymentTarget = DeploymentTarget.VERCEL
    enable_metrics: bool = True

    @classmethod
    def from_vercel(cls, api_key: Optional[str] = None) -> "BXSConfig":
        """Create config for Vercel deployment"""
        return cls(
            base_url="https://binh-xap-sam.vercel.app",
            api_key=api_key,
            deployment=DeploymentTarget.VERCEL,
        )

    @classmethod
    def from_gcp(cls, service_url: str, api_key: Optional[str] = None) -> "BXSConfig":
        """Create config for GCP Cloud Run deployment"""
        return cls(
            base_url=service_url,
            api_key=api_key,
            deployment=DeploymentTarget.GCP,
        )

    @classmethod
    def from_local(cls, port: int = 3000) -> "BXSConfig":
        """Create config for local development"""
        return cls(
            base_url=f"http://localhost:{port}",
            deployment=DeploymentTarget.LOCAL,
        )


class HealthStatus(BaseModel):
    """Health check response following AWS GameLift telemetry patterns"""
    status: str = Field(..., description="Health status: 'healthy' or 'unhealthy'")
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")
    version: str = Field(..., description="API version")
    deployment: str = Field(default="unknown", description="Deployment target")

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in ('healthy', 'unhealthy'):
            raise ValueError(f"Invalid status: {v}")
        return v


class HandEvaluation(BaseModel):
    """
    Hand evaluation result following Meta Pluribus information set abstraction

    Combines:
    - Policy network: Best arrangement prediction
    - Value network: Expected value estimation
    - MCTS: Exploration metadata
    """
    hand_id: str = Field(..., description="Unique hand identifier")
    best_arrangement: Dict[str, Any] = Field(..., description="Optimal card arrangement")
    expected_value: float = Field(..., description="Expected value (EV) of best arrangement")
    confidence_interval: Optional[Dict[str, float]] = Field(
        default=None,
        description="95% CI bounds (Student-t for n<30, Z for n≥30)"
    )
    alternatives: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Alternative arrangements from beam search"
    )
    cache_hit: bool = Field(default=False, description="Whether result was cached")
    latency_ms: float = Field(..., description="Server-side processing time")
    beam_width: Optional[int] = Field(default=None, description="Beam search K parameter used")


@dataclass
class RequestMetrics:
    """
    OpenTelemetry-style metrics for observability
    Following AWS GameLift telemetry architecture
    """
    request_id: str
    endpoint: str
    method: str
    status_code: int
    latency_ms: float
    bytes_sent: int
    bytes_received: int
    cache_hit: bool
    timestamp: datetime
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging/export"""
        return {
            "request_id": self.request_id,
            "endpoint": self.endpoint,
            "method": self.method,
            "status_code": self.status_code,
            "latency_ms": self.latency_ms,
            "bytes_sent": self.bytes_sent,
            "bytes_received": self.bytes_received,
            "cache_hit": self.cache_hit,
            "timestamp": self.timestamp.isoformat(),
            "error": self.error,
        }


class BXSAgent:
    """
    BXS Agent - Production-grade Python client for BXS API

    Implements best practices from:
    - AWS GameLift: Telemetry metrics, latency tracking
    - Meta Pluribus: Efficient single-server operations
    - DeepMind AlphaZero: Self-play capable architecture

    Example:
        >>> config = BXSConfig.from_vercel()
        >>> agent = BXSAgent(config)
        >>> health = agent.health_check()
        >>> print(f"BXS is {health.status}")
    """

    def __init__(self, config: BXSConfig):
        """
        Initialize BXS Agent

        Args:
            config: BXSConfig instance with API endpoint and settings
        """
        self.config = config
        self.session = self._create_session()
        self.metrics: List[RequestMetrics] = []
        self._request_count = 0

    def _create_session(self) -> requests.Session:
        """
        Create requests session with retry logic
        Following AWS best practices for resilient HTTP clients
        """
        session = requests.Session()

        # Retry strategy: exponential backoff
        retry_strategy = Retry(
            total=self.config.max_retries,
            backoff_factor=0.5,  # 0.5s, 1s, 2s delays
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Set default headers
        session.headers.update({
            "Content-Type": "application/json",
            "User-Agent": "BXSAgent/1.0 (AiCan Python Client)",
        })

        if self.config.api_key:
            session.headers.update({
                "Authorization": f"Bearer {self.config.api_key}"
            })

        return session

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request with metrics collection

        Args:
            method: HTTP method (GET, POST)
            endpoint: API endpoint path
            data: Optional request body

        Returns:
            Response JSON data

        Raises:
            requests.RequestException: On HTTP errors
        """
        self._request_count += 1
        request_id = f"{int(time.time() * 1000)}-{self._request_count}"

        url = f"{self.config.base_url}{endpoint}"
        start_time = time.time()

        try:
            if method == "GET":
                response = self.session.get(
                    url,
                    timeout=self.config.timeout_ms / 1000
                )
            elif method == "POST":
                response = self.session.post(
                    url,
                    json=data,
                    timeout=self.config.timeout_ms / 1000
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            latency_ms = (time.time() - start_time) * 1000

            # Collect metrics (AWS GameLift pattern)
            if self.config.enable_metrics:
                metrics = RequestMetrics(
                    request_id=request_id,
                    endpoint=endpoint,
                    method=method,
                    status_code=response.status_code,
                    latency_ms=latency_ms,
                    bytes_sent=len(data or {}),
                    bytes_received=len(response.content),
                    cache_hit=False,  # Will be updated from response if available
                    timestamp=datetime.now(),
                    error=None if response.ok else response.text,
                )
                self.metrics.append(metrics)

            response.raise_for_status()
            return response.json()

        except requests.RequestException as e:
            latency_ms = (time.time() - start_time) * 1000

            if self.config.enable_metrics:
                metrics = RequestMetrics(
                    request_id=request_id,
                    endpoint=endpoint,
                    method=method,
                    status_code=getattr(e.response, 'status_code', 0),
                    latency_ms=latency_ms,
                    bytes_sent=len(data or {}),
                    bytes_received=0,
                    cache_hit=False,
                    timestamp=datetime.now(),
                    error=str(e),
                )
                self.metrics.append(metrics)

            raise

    def health_check(self) -> HealthStatus:
        """
        Check BXS API health status

        Returns:
            HealthStatus with service health information

        Raises:
            requests.RequestException: If health check fails

        Example:
            >>> agent = BXSAgent(BXSConfig.from_local())
            >>> health = agent.health_check()
            >>> assert health.status == "healthy"
        """
        try:
            # Try primary health endpoint
            data = self._make_request("GET", "/health")
        except requests.RequestException:
            # Fallback to API-prefixed endpoint (Vercel routing)
            try:
                data = self._make_request("GET", "/api/bsx/health")
            except requests.RequestException as e:
                # If both fail, return unhealthy status with error
                return HealthStatus(
                    status="unhealthy",
                    timestamp=datetime.now().isoformat(),
                    uptime_seconds=0,
                    version="unknown",
                    deployment=self.config.deployment.value,
                )

        return HealthStatus(
            status=data.get("status", "unknown"),
            timestamp=data.get("timestamp", datetime.now().isoformat()),
            uptime_seconds=data.get("uptime", 0),
            version=data.get("version", "unknown"),
            deployment=self.config.deployment.value,
        )

    def evaluate_hand(
        self,
        cards: List[str],
        beam_width: Optional[int] = None
    ) -> HandEvaluation:
        """
        Evaluate optimal arrangement for a 13-card hand

        Args:
            cards: List of 13 card strings (e.g., ["As", "Kh", "Qd", ...])
            beam_width: Optional beam search width (K parameter)

        Returns:
            HandEvaluation with best arrangement and EV

        Raises:
            ValueError: If cards count != 13
            requests.RequestException: On API errors

        Example:
            >>> cards = ["As", "Ad", "Ac", "Kh", "Kd", ...]  # 13 cards
            >>> result = agent.evaluate_hand(cards)
            >>> print(f"EV: {result.expected_value}")
        """
        if len(cards) != 13:
            raise ValueError(f"Expected 13 cards, got {len(cards)}")

        payload = {"cards": cards}
        if beam_width is not None:
            payload["beam_width"] = beam_width

        data = self._make_request("POST", "/api/bsx/evaluate", data=payload)

        return HandEvaluation(
            hand_id=data.get("hand_id", "unknown"),
            best_arrangement=data.get("arrangement", {}),
            expected_value=data.get("ev", 0.0),
            confidence_interval=data.get("confidence_interval"),
            alternatives=data.get("alternatives", []),
            cache_hit=data.get("cache_hit", False),
            latency_ms=data.get("latency_ms", 0.0),
            beam_width=data.get("beam_width"),
        )

    def get_metrics_summary(self) -> Dict[str, Any]:
        """
        Get metrics summary following AWS CloudWatch patterns

        Returns:
            Dictionary with aggregated metrics:
            - total_requests
            - success_rate
            - p50_latency_ms
            - p95_latency_ms
            - p99_latency_ms
            - cache_hit_rate
            - error_count
        """
        if not self.metrics:
            return {
                "total_requests": 0,
                "success_rate": 0.0,
                "p50_latency_ms": 0.0,
                "p95_latency_ms": 0.0,
                "p99_latency_ms": 0.0,
                "cache_hit_rate": 0.0,
                "error_count": 0,
            }

        latencies = sorted(m.latency_ms for m in self.metrics)
        successful = sum(1 for m in self.metrics if 200 <= m.status_code < 300)
        errors = sum(1 for m in self.metrics if m.error is not None)
        cache_hits = sum(1 for m in self.metrics if m.cache_hit)

        def percentile(data: List[float], p: float) -> float:
            """Calculate percentile"""
            if not data:
                return 0.0
            k = (len(data) - 1) * p
            f = int(k)
            c = f + 1
            if c >= len(data):
                return data[-1]
            return data[f] + (k - f) * (data[c] - data[f])

        return {
            "total_requests": len(self.metrics),
            "success_rate": successful / len(self.metrics) if self.metrics else 0.0,
            "p50_latency_ms": percentile(latencies, 0.50),
            "p95_latency_ms": percentile(latencies, 0.95),
            "p99_latency_ms": percentile(latencies, 0.99),
            "cache_hit_rate": cache_hits / len(self.metrics) if self.metrics else 0.0,
            "error_count": errors,
        }

    def export_metrics_prometheus(self) -> str:
        """
        Export metrics in Prometheus text format
        Following AWS Managed Service for Prometheus patterns

        Returns:
            Prometheus-formatted metrics string
        """
        summary = self.get_metrics_summary()

        lines = [
            "# HELP bxs_requests_total Total number of BXS API requests",
            "# TYPE bxs_requests_total counter",
            f"bxs_requests_total {summary['total_requests']}",
            "",
            "# HELP bxs_request_latency_ms Request latency in milliseconds",
            "# TYPE bxs_request_latency_ms summary",
            f"bxs_request_latency_ms{{quantile=\"0.5\"}} {summary['p50_latency_ms']}",
            f"bxs_request_latency_ms{{quantile=\"0.95\"}} {summary['p95_latency_ms']}",
            f"bxs_request_latency_ms{{quantile=\"0.99\"}} {summary['p99_latency_ms']}",
            "",
            "# HELP bxs_cache_hit_rate Cache hit rate (0.0 to 1.0)",
            "# TYPE bxs_cache_hit_rate gauge",
            f"bxs_cache_hit_rate {summary['cache_hit_rate']}",
            "",
            "# HELP bxs_errors_total Total number of errors",
            "# TYPE bxs_errors_total counter",
            f"bxs_errors_total {summary['error_count']}",
        ]

        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"BXSAgent(deployment={self.config.deployment.value}, "
            f"base_url={self.config.base_url}, "
            f"requests={len(self.metrics)})"
        )


if __name__ == "__main__":
    # Smoke test
    print("BXSAgent smoke test")
    print("=" * 70)

    # Test local configuration
    config = BXSConfig.from_local()
    agent = BXSAgent(config)
    print(f"✓ BXSAgent instantiated: {agent}")

    # Test Vercel configuration
    vercel_config = BXSConfig.from_vercel()
    vercel_agent = BXSAgent(vercel_config)
    print(f"✓ Vercel agent configured: {vercel_agent}")

    print("\nSmoke test passed!")


if __name__ == "__main__":
    # Run smoke test when module is executed directly
    import asyncio
    asyncio.run(smoke_test())
