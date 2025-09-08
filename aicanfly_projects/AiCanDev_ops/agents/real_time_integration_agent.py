#!/usr/bin/env python3
"""
Real-Time Integration Agent - API Connection & Data Pipeline Manager
Tu Agent Deployment - Specialized Agent for Integration Gaps

Responsibilities:
- Integrate real flight search APIs (Amadeus, Sabre, Expedia)
- Establish LLM model API connections (OpenAI, Anthropic, Google, Perplexity)
- Validate API connectivity and health monitoring
- Implement circuit breakers and failover mechanisms
- Manage real-time data pipelines and caching
"""

import asyncio
import hashlib
import json
import logging
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import aiohttp
import redis.asyncio as redis

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProviderStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class IntegrationStatus(Enum):
    CONNECTED = "connected"
    CONNECTING = "connecting"
    FAILED = "failed"
    DISCONNECTED = "disconnected"


@dataclass
class FlightProvider:
    name: str
    api_key: str
    base_url: str
    timeout: int = 30
    max_retries: int = 3
    rate_limit_per_minute: int = 100


@dataclass
class LLMModel:
    name: str
    provider: str
    api_key: str
    base_url: str
    max_tokens: int
    cost_per_token: float
    timeout: int = 30


@dataclass
class ConnectionResult:
    provider_name: str
    status: IntegrationStatus
    response_time_ms: int
    error_message: Optional[str] = None
    last_tested: str = None


@dataclass
class IntegrationResult:
    successful_connections: List[ConnectionResult]
    failed_connections: List[ConnectionResult]
    total_providers: int
    success_rate: float
    integration_time: str


@dataclass
class ConnectivityReport:
    timestamp: str
    overall_status: ProviderStatus
    provider_statuses: Dict[str, ConnectionResult]
    recommendations: List[str]


class CircuitBreaker:
    """Circuit breaker implementation for API resilience"""

    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open

    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is open")

        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise e

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if self.last_failure_time is None:
            return True
        return time.time() - self.last_failure_time >= self.timeout

    async def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        self.state = "closed"

    async def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = "open"


class RealTimeIntegrationAgent:
    """
    Specialized agent for real-time API integration and data pipeline management.
    Implements Tu Agent's research findings for enterprise-grade integration.
    """

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.session: Optional[aiohttp.ClientSession] = None
        self.redis_client: Optional[redis.Redis] = None
        self.redis_url = redis_url
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.connection_pool: Dict[str, Any] = {}

        # Initialize providers from environment
        self.flight_providers = self._initialize_flight_providers()
        self.llm_models = self._initialize_llm_models()

        # Health check intervals
        self.health_check_interval = 60  # seconds
        self.connectivity_cache_ttl = 300  # 5 minutes

    async def __aenter__(self):
        """Async context manager entry"""
        await self._initialize_connections()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self._cleanup_connections()

    async def _initialize_connections(self):
        """Initialize HTTP session and Redis connection"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(limit=100, limit_per_host=20),
        )

        try:
            self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
            await self.redis_client.ping()
            logger.info("✅ Redis connection established")
        except Exception as e:
            logger.warning(f"⚠️  Redis connection failed: {e}")
            self.redis_client = None

    async def _cleanup_connections(self):
        """Cleanup connections"""
        if self.session:
            await self.session.close()
        if self.redis_client:
            await self.redis_client.close()

    def _initialize_flight_providers(self) -> List[FlightProvider]:
        """Initialize flight search providers from environment"""
        providers = []

        # Amadeus API
        if os.getenv("AMADEUS_API_KEY"):
            providers.append(
                FlightProvider(
                    name="amadeus",
                    api_key=os.getenv("AMADEUS_API_KEY"),
                    base_url="https://api.amadeus.com",
                    rate_limit_per_minute=100,
                )
            )

        # Sabre API
        if os.getenv("SABRE_API_KEY"):
            providers.append(
                FlightProvider(
                    name="sabre",
                    api_key=os.getenv("SABRE_API_KEY"),
                    base_url="https://api.sabre.com",
                    rate_limit_per_minute=50,
                )
            )

        # Expedia API
        if os.getenv("EXPEDIA_API_KEY"):
            providers.append(
                FlightProvider(
                    name="expedia",
                    api_key=os.getenv("EXPEDIA_API_KEY"),
                    base_url="https://api.expediagroup.com",
                    rate_limit_per_minute=200,
                )
            )

        return providers

    def _initialize_llm_models(self) -> List[LLMModel]:
        """Initialize LLM model providers from environment"""
        models = []

        # OpenAI Models
        if os.getenv("OPENAI_API_KEY"):
            models.extend(
                [
                    LLMModel(
                        name="gpt-4-turbo",
                        provider="openai",
                        api_key=os.getenv("OPENAI_API_KEY"),
                        base_url="https://api.openai.com/v1",
                        max_tokens=128000,
                        cost_per_token=0.00003,
                    ),
                    LLMModel(
                        name="gpt-3.5-turbo",
                        provider="openai",
                        api_key=os.getenv("OPENAI_API_KEY"),
                        base_url="https://api.openai.com/v1",
                        max_tokens=16385,
                        cost_per_token=0.0000015,
                    ),
                ]
            )

        # Anthropic Models
        if os.getenv("ANTHROPIC_API_KEY"):
            models.extend(
                [
                    LLMModel(
                        name="claude-3.5-sonnet",
                        provider="anthropic",
                        api_key=os.getenv("ANTHROPIC_API_KEY"),
                        base_url="https://api.anthropic.com",
                        max_tokens=200000,
                        cost_per_token=0.000003,
                    ),
                    LLMModel(
                        name="claude-3-opus",
                        provider="anthropic",
                        api_key=os.getenv("ANTHROPIC_API_KEY"),
                        base_url="https://api.anthropic.com",
                        max_tokens=200000,
                        cost_per_token=0.000015,
                    ),
                ]
            )

        # Google Models
        if os.getenv("GOOGLE_API_KEY"):
            models.extend(
                [
                    LLMModel(
                        name="gemini-pro",
                        provider="google",
                        api_key=os.getenv("GOOGLE_API_KEY"),
                        base_url="https://generativelanguage.googleapis.com",
                        max_tokens=30720,
                        cost_per_token=0.00000025,
                    ),
                    LLMModel(
                        name="gemini-ultra",
                        provider="google",
                        api_key=os.getenv("GOOGLE_API_KEY"),
                        base_url="https://generativelanguage.googleapis.com",
                        max_tokens=30720,
                        cost_per_token=0.000001,
                    ),
                ]
            )

        # Perplexity API
        if os.getenv("PERPLEXITY_API_KEY"):
            models.append(
                LLMModel(
                    name="pplx-7b-online",
                    provider="perplexity",
                    api_key=os.getenv("PERPLEXITY_API_KEY"),
                    base_url="https://api.perplexity.ai",
                    max_tokens=4096,
                    cost_per_token=0.000001,
                )
            )

        return models

    async def integrate_flight_apis(
        self, providers: List[FlightProvider] = None
    ) -> IntegrationResult:
        """
        Integrate flight search APIs with real connectivity testing
        """
        if providers is None:
            providers = self.flight_providers

        logger.info(f"🛫 Starting flight API integration for {len(providers)} providers")

        successful = []
        failed = []
        start_time = time.time()

        # Test each provider concurrently with limited concurrency
        semaphore = asyncio.Semaphore(5)  # Limit concurrent connections

        tasks = []
        for provider in providers:
            task = self._test_flight_provider_connection(provider, semaphore)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                failed.append(
                    ConnectionResult(
                        provider_name=providers[i].name,
                        status=IntegrationStatus.FAILED,
                        response_time_ms=0,
                        error_message=str(result),
                        last_tested=datetime.now().isoformat(),
                    )
                )
            elif result.status == IntegrationStatus.CONNECTED:
                successful.append(result)
            else:
                failed.append(result)

        total_time = time.time() - start_time
        success_rate = len(successful) / len(providers) if providers else 0

        integration_result = IntegrationResult(
            successful_connections=successful,
            failed_connections=failed,
            total_providers=len(providers),
            success_rate=success_rate,
            integration_time=f"{total_time:.2f}s",
        )

        # Cache results
        await self._cache_integration_results("flight_apis", integration_result)

        logger.info(
            f"✅ Flight API integration complete: {len(successful)}/{len(providers)} successful"
        )

        return integration_result

    async def _test_flight_provider_connection(
        self, provider: FlightProvider, semaphore: asyncio.Semaphore
    ) -> ConnectionResult:
        """Test connection to a specific flight provider"""
        async with semaphore:
            # Initialize circuit breaker for this provider
            if provider.name not in self.circuit_breakers:
                self.circuit_breakers[provider.name] = CircuitBreaker()

            breaker = self.circuit_breakers[provider.name]

            try:
                result = await breaker.call(self._perform_flight_api_test, provider)
                return result
            except Exception as e:
                return ConnectionResult(
                    provider_name=provider.name,
                    status=IntegrationStatus.FAILED,
                    response_time_ms=0,
                    error_message=str(e),
                    last_tested=datetime.now().isoformat(),
                )

    async def _perform_flight_api_test(
        self, provider: FlightProvider
    ) -> ConnectionResult:
        """Perform actual flight API connectivity test"""
        start_time = time.time()

        # Provider-specific test endpoints and authentication
        test_configs = {
            "amadeus": {
                "auth_endpoint": "/v1/security/oauth2/token",
                "test_endpoint": "/v1/reference-data/locations?keyword=LON&subType=AIRPORT",
                "auth_method": "oauth2",
            },
            "sabre": {
                "auth_endpoint": "/v2/auth/token",
                "test_endpoint": "/v1/lists/supported/shop/flights/origins-destinations",
                "auth_method": "oauth2",
            },
            "expedia": {"test_endpoint": "/v3/properties", "auth_method": "api_key"},
        }

        config = test_configs.get(provider.name, {})

        try:
            # Step 1: Authentication (if required)
            access_token = None
            if config.get("auth_method") == "oauth2":
                access_token = await self._authenticate_oauth2_provider(
                    provider, config["auth_endpoint"]
                )

            # Step 2: Test API call
            headers = self._build_request_headers(provider, access_token)
            test_url = f"{provider.base_url}{config.get('test_endpoint', '/health')}"

            async with self.session.get(
                test_url, headers=headers, timeout=provider.timeout
            ) as response:
                response_time_ms = int((time.time() - start_time) * 1000)

                if response.status == 200:
                    # Validate response structure
                    data = await response.json()
                    if self._validate_provider_response(provider.name, data):
                        return ConnectionResult(
                            provider_name=provider.name,
                            status=IntegrationStatus.CONNECTED,
                            response_time_ms=response_time_ms,
                            last_tested=datetime.now().isoformat(),
                        )

                return ConnectionResult(
                    provider_name=provider.name,
                    status=IntegrationStatus.FAILED,
                    response_time_ms=response_time_ms,
                    error_message=f"HTTP {response.status}: {await response.text()}",
                    last_tested=datetime.now().isoformat(),
                )

        except asyncio.TimeoutError:
            return ConnectionResult(
                provider_name=provider.name,
                status=IntegrationStatus.FAILED,
                response_time_ms=int((time.time() - start_time) * 1000),
                error_message="Connection timeout",
                last_tested=datetime.now().isoformat(),
            )
        except Exception as e:
            return ConnectionResult(
                provider_name=provider.name,
                status=IntegrationStatus.FAILED,
                response_time_ms=int((time.time() - start_time) * 1000),
                error_message=str(e),
                last_tested=datetime.now().isoformat(),
            )

    async def _authenticate_oauth2_provider(
        self, provider: FlightProvider, auth_endpoint: str
    ) -> str:
        """Authenticate with OAuth2 provider"""
        auth_url = f"{provider.base_url}{auth_endpoint}"

        # Provider-specific OAuth2 configurations
        oauth_configs = {
            "amadeus": {
                "grant_type": "client_credentials",
                "client_id": provider.api_key,
                "client_secret": os.getenv("AMADEUS_API_SECRET", ""),
            },
            "sabre": {
                "grant_type": "client_credentials",
                "client_id": provider.api_key,
                "client_secret": os.getenv("SABRE_API_SECRET", ""),
            },
        }

        oauth_data = oauth_configs.get(provider.name, {})

        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        async with self.session.post(
            auth_url, data=oauth_data, headers=headers
        ) as response:
            if response.status == 200:
                auth_response = await response.json()
                return auth_response.get("access_token")
            else:
                raise Exception(f"OAuth2 authentication failed: {response.status}")

    def _build_request_headers(
        self, provider: FlightProvider, access_token: str = None
    ) -> Dict[str, str]:
        """Build request headers for API calls"""
        headers = {"User-Agent": "AiCanFly/1.0", "Accept": "application/json"}

        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        elif provider.name == "expedia":
            headers["Authorization"] = f"Bearer {provider.api_key}"
        else:
            headers["X-API-Key"] = provider.api_key

        return headers

    def _validate_provider_response(
        self, provider_name: str, response_data: Dict
    ) -> bool:
        """Validate provider response structure"""
        # Provider-specific response validation
        validation_rules = {
            "amadeus": lambda d: "data" in d or "meta" in d,
            "sabre": lambda d: "Links" in d or "Results" in d,
            "expedia": lambda d: "data" in d or "results" in d,
        }

        validator = validation_rules.get(provider_name, lambda d: True)
        return validator(response_data)

    async def setup_model_connections(
        self, models: List[LLMModel] = None
    ) -> IntegrationResult:
        """
        Setup LLM model API connections with health validation
        """
        if models is None:
            models = self.llm_models

        logger.info(f"🤖 Setting up LLM model connections for {len(models)} models")

        successful = []
        failed = []
        start_time = time.time()

        # Test each model concurrently
        semaphore = asyncio.Semaphore(3)  # Limit concurrent model tests

        tasks = []
        for model in models:
            task = self._test_model_connection(model, semaphore)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                failed.append(
                    ConnectionResult(
                        provider_name=f"{models[i].provider}:{models[i].name}",
                        status=IntegrationStatus.FAILED,
                        response_time_ms=0,
                        error_message=str(result),
                        last_tested=datetime.now().isoformat(),
                    )
                )
            elif result.status == IntegrationStatus.CONNECTED:
                successful.append(result)
            else:
                failed.append(result)

        total_time = time.time() - start_time
        success_rate = len(successful) / len(models) if models else 0

        integration_result = IntegrationResult(
            successful_connections=successful,
            failed_connections=failed,
            total_providers=len(models),
            success_rate=success_rate,
            integration_time=f"{total_time:.2f}s",
        )

        # Cache results
        await self._cache_integration_results("llm_models", integration_result)

        logger.info(
            f"✅ LLM model integration complete: {len(successful)}/{len(models)} successful"
        )

        return integration_result

    async def _test_model_connection(
        self, model: LLMModel, semaphore: asyncio.Semaphore
    ) -> ConnectionResult:
        """Test connection to a specific LLM model"""
        async with semaphore:
            model_key = f"{model.provider}:{model.name}"

            # Initialize circuit breaker for this model
            if model_key not in self.circuit_breakers:
                self.circuit_breakers[model_key] = CircuitBreaker()

            breaker = self.circuit_breakers[model_key]

            try:
                result = await breaker.call(self._perform_model_api_test, model)
                return result
            except Exception as e:
                return ConnectionResult(
                    provider_name=model_key,
                    status=IntegrationStatus.FAILED,
                    response_time_ms=0,
                    error_message=str(e),
                    last_tested=datetime.now().isoformat(),
                )

    async def _perform_model_api_test(self, model: LLMModel) -> ConnectionResult:
        """Perform actual model API connectivity test"""
        start_time = time.time()

        # Provider-specific test configurations
        test_configs = {
            "openai": {
                "endpoint": "/chat/completions",
                "payload": {
                    "model": model.name,
                    "messages": [{"role": "user", "content": "Hello"}],
                    "max_tokens": 5,
                },
            },
            "anthropic": {
                "endpoint": "/v1/messages",
                "payload": {
                    "model": model.name,
                    "max_tokens": 5,
                    "messages": [{"role": "user", "content": "Hello"}],
                },
            },
            "google": {
                "endpoint": f"/v1/models/{model.name}:generateContent",
                "payload": {"contents": [{"parts": [{"text": "Hello"}]}]},
            },
            "perplexity": {
                "endpoint": "/chat/completions",
                "payload": {
                    "model": model.name,
                    "messages": [{"role": "user", "content": "Hello"}],
                    "max_tokens": 5,
                },
            },
        }

        config = test_configs.get(model.provider, {})

        try:
            headers = self._build_model_headers(model)
            test_url = f"{model.base_url}{config.get('endpoint', '/models')}"
            payload = config.get("payload", {})

            async with self.session.post(
                test_url, json=payload, headers=headers, timeout=model.timeout
            ) as response:
                response_time_ms = int((time.time() - start_time) * 1000)

                if response.status == 200:
                    # Validate response structure
                    data = await response.json()
                    if self._validate_model_response(model.provider, data):
                        return ConnectionResult(
                            provider_name=f"{model.provider}:{model.name}",
                            status=IntegrationStatus.CONNECTED,
                            response_time_ms=response_time_ms,
                            last_tested=datetime.now().isoformat(),
                        )

                error_text = await response.text()
                return ConnectionResult(
                    provider_name=f"{model.provider}:{model.name}",
                    status=IntegrationStatus.FAILED,
                    response_time_ms=response_time_ms,
                    error_message=f"HTTP {response.status}: {error_text}",
                    last_tested=datetime.now().isoformat(),
                )

        except Exception as e:
            return ConnectionResult(
                provider_name=f"{model.provider}:{model.name}",
                status=IntegrationStatus.FAILED,
                response_time_ms=int((time.time() - start_time) * 1000),
                error_message=str(e),
                last_tested=datetime.now().isoformat(),
            )

    def _build_model_headers(self, model: LLMModel) -> Dict[str, str]:
        """Build request headers for model API calls"""
        headers = {"Content-Type": "application/json", "User-Agent": "AiCanFly/1.0"}

        if model.provider == "openai":
            headers["Authorization"] = f"Bearer {model.api_key}"
        elif model.provider == "anthropic":
            headers["x-api-key"] = model.api_key
            headers["anthropic-version"] = "2023-06-01"
        elif model.provider == "google":
            headers["Authorization"] = f"Bearer {model.api_key}"
        elif model.provider == "perplexity":
            headers["Authorization"] = f"Bearer {model.api_key}"

        return headers

    def _validate_model_response(self, provider: str, response_data: Dict) -> bool:
        """Validate model response structure"""
        validation_rules = {
            "openai": lambda d: "choices" in d or "id" in d,
            "anthropic": lambda d: "content" in d or "id" in d,
            "google": lambda d: "candidates" in d or "modelVersion" in d,
            "perplexity": lambda d: "choices" in d or "id" in d,
        }

        validator = validation_rules.get(provider, lambda d: True)
        return validator(response_data)

    async def validate_api_connectivity(self) -> ConnectivityReport:
        """
        Comprehensive API connectivity validation
        """
        logger.info("🔍 Validating API connectivity across all providers")

        # Test both flight providers and LLM models
        flight_result = await self.integrate_flight_apis()
        model_result = await self.setup_model_connections()

        # Combine results
        all_providers = {}

        for conn in (
            flight_result.successful_connections + flight_result.failed_connections
        ):
            all_providers[f"flight:{conn.provider_name}"] = conn

        for conn in (
            model_result.successful_connections + model_result.failed_connections
        ):
            all_providers[f"llm:{conn.provider_name}"] = conn

        # Determine overall status
        total_providers = len(all_providers)
        healthy_providers = sum(
            1
            for conn in all_providers.values()
            if conn.status == IntegrationStatus.CONNECTED
        )

        if healthy_providers == total_providers:
            overall_status = ProviderStatus.HEALTHY
        elif healthy_providers >= total_providers * 0.7:
            overall_status = ProviderStatus.DEGRADED
        else:
            overall_status = ProviderStatus.UNHEALTHY

        # Generate recommendations
        recommendations = self._generate_connectivity_recommendations(all_providers)

        report = ConnectivityReport(
            timestamp=datetime.now().isoformat(),
            overall_status=overall_status,
            provider_statuses=all_providers,
            recommendations=recommendations,
        )

        # Save report
        await self._save_connectivity_report(report)

        logger.info(
            f"📊 Connectivity validation complete: {healthy_providers}/{total_providers} providers healthy"
        )

        return report

    def _generate_connectivity_recommendations(
        self, providers: Dict[str, ConnectionResult]
    ) -> List[str]:
        """Generate recommendations based on connectivity status"""
        recommendations = []

        failed_providers = [
            name
            for name, conn in providers.items()
            if conn.status == IntegrationStatus.FAILED
        ]
        slow_providers = [
            name
            for name, conn in providers.items()
            if conn.status == IntegrationStatus.CONNECTED
            and conn.response_time_ms > 2000
        ]

        if failed_providers:
            recommendations.append(
                f"Fix connectivity issues for: {', '.join(failed_providers)}"
            )

        if slow_providers:
            recommendations.append(
                f"Optimize performance for slow providers: {', '.join(slow_providers)}"
            )

        # Provider-specific recommendations
        flight_providers = [
            name for name in providers.keys() if name.startswith("flight:")
        ]
        llm_providers = [name for name in providers.keys() if name.startswith("llm:")]

        if len(flight_providers) < 2:
            recommendations.append("Add backup flight search providers for redundancy")

        if len(llm_providers) < 3:
            recommendations.append("Add more LLM model options for cost optimization")

        return recommendations

    async def _cache_integration_results(
        self, cache_key: str, result: IntegrationResult
    ):
        """Cache integration results for performance"""
        if self.redis_client:
            try:
                cache_data = {
                    "result": asdict(result),
                    "cached_at": datetime.now().isoformat(),
                }
                await self.redis_client.setex(
                    f"integration:{cache_key}",
                    self.connectivity_cache_ttl,
                    json.dumps(cache_data),
                )
            except Exception as e:
                logger.warning(f"Failed to cache integration results: {e}")

    async def _save_connectivity_report(self, report: ConnectivityReport):
        """Save connectivity report to artifacts"""
        artifacts_dir = Path(os.getcwd()) / "artifacts"
        artifacts_dir.mkdir(exist_ok=True)

        report_path = (
            artifacts_dir
            / f"connectivity_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        report_data = {
            "timestamp": report.timestamp,
            "overall_status": report.overall_status.value,
            "provider_statuses": {
                name: {
                    "provider_name": conn.provider_name,
                    "status": conn.status.value,
                    "response_time_ms": conn.response_time_ms,
                    "error_message": conn.error_message,
                    "last_tested": conn.last_tested,
                }
                for name, conn in report.provider_statuses.items()
            },
            "recommendations": report.recommendations,
        }

        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        logger.info(f"📄 Connectivity report saved: {report_path}")

    async def start_health_monitoring(self):
        """Start continuous health monitoring of all integrations"""
        logger.info("🩺 Starting continuous health monitoring")

        while True:
            try:
                # Perform health checks
                report = await self.validate_api_connectivity()

                # Log status
                healthy_count = sum(
                    1
                    for conn in report.provider_statuses.values()
                    if conn.status == IntegrationStatus.CONNECTED
                )
                total_count = len(report.provider_statuses)

                logger.info(
                    f"Health check: {healthy_count}/{total_count} providers healthy"
                )

                # Alert on issues
                if report.overall_status == ProviderStatus.UNHEALTHY:
                    logger.error("🚨 CRITICAL: Overall system health is UNHEALTHY")
                elif report.overall_status == ProviderStatus.DEGRADED:
                    logger.warning("⚠️  WARNING: System health is DEGRADED")

                # Wait before next check
                await asyncio.sleep(self.health_check_interval)

            except Exception as e:
                logger.error(f"Health monitoring error: {e}")
                await asyncio.sleep(60)  # Wait longer on error


async def main():
    """Main execution for Real-Time Integration Agent"""
    print("🔌 Real-Time Integration Agent - Tu Agent Deployment")
    print("=" * 60)

    async with RealTimeIntegrationAgent() as agent:
        try:
            # Validate current API connectivity
            report = await agent.validate_api_connectivity()

            print(f"\n📊 API Connectivity Report:")
            print(f"Overall Status: {report.overall_status.value.upper()}")
            print(f"Total Providers: {len(report.provider_statuses)}")

            # Display provider statuses
            healthy = sum(
                1
                for conn in report.provider_statuses.values()
                if conn.status == IntegrationStatus.CONNECTED
            )
            print(f"Healthy Providers: {healthy}/{len(report.provider_statuses)}")

            # Show individual provider status
            print(f"\n📋 Provider Status Details:")
            for name, conn in report.provider_statuses.items():
                status_emoji = (
                    "✅" if conn.status == IntegrationStatus.CONNECTED else "❌"
                )
                print(
                    f"   {status_emoji} {name}: {conn.status.value} ({conn.response_time_ms}ms)"
                )
                if conn.error_message:
                    print(f"      → Error: {conn.error_message}")

            # Display recommendations
            if report.recommendations:
                print(f"\n🔧 Recommendations:")
                for i, rec in enumerate(report.recommendations, 1):
                    print(f"   {i}. {rec}")

            print(f"\n✅ Real-Time Integration Agent deployment complete")

        except Exception as e:
            logger.error(f"❌ Real-Time Integration Agent failed: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(main())
