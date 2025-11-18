"""
AiCan API Client

Simple HTTP client for the AiCan production API.
"""

from typing import Any, Dict, Optional
import httpx


class AicanClientError(Exception):
    """Base exception for AiCan client errors"""
    pass


class AicanClient:
    """
    Client for AiCan production API.

    Provides methods for:
    - Health checks
    - Master workflow execution
    - Social media publishing (Facebook, Instagram)
    - Product offer generation (H59)
    - Sales lead processing (H60)
    - Email processing
    - Notion synchronization

    Args:
        base_url: Base URL of the AiCan API (e.g., "https://aican-api.run.app")
        api_key: Optional API key for authenticated endpoints
        timeout: Request timeout in seconds (default: 30.0)

    Example:
        >>> client = AicanClient(base_url="https://aican-api.run.app")
        >>> health = client.health()
        >>> print(health)
        {'status': 'healthy', 'timestamp': '2025-11-17T...'}
AiCan Python Client - Core Implementation

Industry-aligned design patterns from:
- AWS Boto3: Clean async/sync API split
- Google Cloud Client Libraries: Retry logic and error handling
- Stripe Python: Idiomatic Pythonic interface
- OpenAI Python: Type-safe request/response models
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import httpx
from pydantic import BaseModel, Field, HttpUrl

logger = logging.getLogger(__name__)


class AiCanException(Exception):
    """Base exception for AiCan client errors."""

    def __init__(self, message: str, status_code: Optional[int] = None, response: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


class WorkflowRequest(BaseModel):
    """Request model for workflow execution."""

    workflow_id: str = Field(..., description="Unique identifier for the workflow")
    execution_strategy: str = Field(default="sequential", description="Execution strategy: sequential or parallel")
    steps: List[Dict[str, Any]] = Field(..., description="Workflow steps")
    timeout: Optional[int] = Field(default=300, description="Timeout in seconds")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")


class AgentRequest(BaseModel):
    """Request model for agent execution."""

    agent_id: str = Field(..., description="Agent identifier")
    task_type: str = Field(..., description="Type of task")
    payload: Dict[str, Any] = Field(..., description="Task payload")
    priority: Optional[str] = Field(default="normal", description="Task priority: low, normal, high")


class GmailDraftRequest(BaseModel):
    """Request model for Gmail draft generation."""

    to: str = Field(..., description="Recipient email address")
    subject: Optional[str] = Field(None, description="Email subject (optional - AI can generate)")
    context: str = Field(..., description="Context or prompt for email generation")
    thread_id: Optional[str] = Field(None, description="Thread ID for reply (optional)")
    tone: Optional[str] = Field("professional", description="Desired tone: professional, casual, friendly, formal")
    max_length: Optional[int] = Field(200, description="Maximum words in response")
    auto_send: Optional[bool] = Field(False, description="Auto-send if confidence > threshold")


class AiCanClient:
    """
    Python client for the AiCan API.

    Provides typed, idiomatic Python interface to all AiCan endpoints.

    Args:
        base_url: Base URL of the AiCan API (e.g., "https://aican-api-XXX.run.app")
        api_key: Optional API key for authenticated requests
        timeout: Default request timeout in seconds (default: 60)
        max_retries: Maximum number of retries for failed requests (default: 3)

    Example:
        >>> client = AiCanClient(base_url="https://aican-api-XXX.run.app")
        >>> health = client.health()
        >>> print(health)
        {"status": "ok"}
    """

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
        timeout: int = 60,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self._client = httpx.Client(timeout=timeout)

        # Set default headers
        self._headers = {"Content-Type": "application/json"}
        if api_key:
            self._headers["Authorization"] = f"Bearer {api_key}"
        self.max_retries = max_retries

        # Create HTTP client with retry logic
        transport = httpx.HTTPTransport(retries=max_retries)
        self.client = httpx.Client(transport=transport, timeout=timeout)

        # Set default headers
        self.headers = {
            "Content-Type": "application/json",
            "User-Agent": "aican-python-client/0.1.0",
        }
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        """Close the underlying HTTP client"""
        self._client.close()
        """Close the HTTP client."""
        self.client.close()

    def _request(
        self,
        method: str,
        path: str,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Internal request method with error handling.

        Raises:
            AicanClientError: On non-2xx status codes or request failures
        """
        url = f"{self.base_url}{path}"

        try:
            response = self._client.request(
        Internal method to make HTTP requests with error handling.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            json: JSON request body
            params: URL query parameters

        Returns:
            JSON response as dictionary

        Raises:
            AiCanException: On HTTP errors or invalid responses
        """
        url = urljoin(self.base_url, endpoint)

        try:
            response = self.client.request(
                method=method,
                url=url,
                json=json,
                params=params,
                headers=self._headers,
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AicanClientError(
                f"HTTP {e.response.status_code}: {e.response.text}"
            ) from e
        except httpx.RequestError as e:
            raise AicanClientError(f"Request failed: {e}") from e
        except Exception as e:
            raise AicanClientError(f"Unexpected error: {e}") from e

    # =========================================================================
    # Infrastructure Endpoints
    # =========================================================================
            logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise AiCanException(
                message=f"HTTP {e.response.status_code}: {e.response.text}",
                status_code=e.response.status_code,
                response=e.response.json() if e.response.headers.get("content-type") == "application/json" else None,
            )
        except httpx.RequestError as e:
            logger.error(f"Request error: {e}")
            raise AiCanException(message=f"Request error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise AiCanException(message=f"Unexpected error: {e}")

    # ===== Core Endpoints =====

    def health(self) -> Dict[str, Any]:
        """
        Check API health status.

        Returns:
            Health check response with status and timestamp

        Example:
            >>> client.health()
            {'status': 'healthy', 'timestamp': '2025-11-17T...'}
        """
        return self._request("GET", "/health")

    def system_info(self) -> Dict[str, Any]:
        """
        Get system information.

        Returns:
            System info including version, uptime, etc.
        """
        return self._request("GET", "/system/info")

    def metrics(self) -> str:
        """
        Get Prometheus metrics.

        Returns:
            Prometheus-formatted metrics text
        """
        response = self._client.get(
            f"{self.base_url}/metrics",
            headers=self._headers,
        )
        response.raise_for_status()
        return response.text

    # =========================================================================
    # Workflow Endpoints
    # =========================================================================

    def execute_workflow(
        self,
        workflow_id: str,
        steps: list,
        execution_strategy: str = "sequential",
        timeout: int = 300,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
            Health status dictionary

        Example:
            >>> client.health()
            {"status": "ok"}
        """
        return self._request("GET", "/health")

    def metrics(self) -> str:
        """
        Fetch Prometheus metrics.

        Returns:
            Prometheus metrics in text format

        Example:
            >>> metrics = client.metrics()
            >>> print(metrics[:100])
            # HELP aican_requests_total Total HTTP requests
        """
        url = urljoin(self.base_url, "/metrics")
        response = self.client.get(url, headers=self.headers)
        response.raise_for_status()
        return response.text

    def system_info(self) -> Dict[str, Any]:
        """
        Get system information.

        Returns:
            System info dictionary (version, uptime, etc.)
        """
        return self._request("GET", "/system/info")

    # ===== Workflow Endpoints =====

    def execute_workflow(self, workflow: WorkflowRequest) -> Dict[str, Any]:
        """
        Execute a workflow.

        Args:
            workflow_id: Unique workflow identifier
            steps: List of workflow steps
            execution_strategy: "sequential" or "parallel"
            timeout: Execution timeout in seconds
            context: Optional additional context

        Returns:
            Workflow execution result
        """
        payload = {
            "workflow_id": workflow_id,
            "execution_strategy": execution_strategy,
            "steps": steps,
            "timeout": timeout,
        }
        if context:
            payload["context"] = context

        return self._request("POST", "/workflow/execute", json=payload)

    def workflow_status(self, workflow_id: str) -> Dict[str, Any]:
            workflow: WorkflowRequest object

        Returns:
            Workflow execution result

        Example:
            >>> workflow = WorkflowRequest(
            ...     workflow_id="test-workflow",
            ...     steps=[{"action": "process", "data": {}}]
            ... )
            >>> result = client.execute_workflow(workflow)
        """
        return self._request("POST", "/workflow/execute", json=workflow.model_dump())

    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """
        Get workflow execution status.

        Args:
            workflow_id: Workflow identifier

        Returns:
            Workflow status information
        """
        return self._request("GET", f"/workflow/{workflow_id}/status")

    def workflow_templates(self) -> Dict[str, Any]:
            workflow_id: Workflow ID

        Returns:
            Workflow status dictionary
        """
        return self._request("GET", f"/workflow/{workflow_id}/status")

    def list_workflow_templates(self) -> Dict[str, Any]:
        """
        List available workflow templates.

        Returns:
            List of workflow templates
        """
        return self._request("GET", "/workflow/templates")

    # =========================================================================
    # Agent Execution Endpoints
    # =========================================================================

    def execute_agent(
        self,
        agent_id: str,
        task_type: str,
        payload: Dict[str, Any],
        priority: str = "normal",
    ) -> Dict[str, Any]:
    # ===== Agent Endpoints =====

    def execute_agent(self, agent_request: AgentRequest) -> Dict[str, Any]:
        """
        Execute an agent task.

        Args:
            agent_id: Agent identifier
            task_type: Type of task
            payload: Task-specific payload
            priority: Task priority ("normal", "high", "low")

        Returns:
            Agent execution result
        """
        data = {
            "agent_id": agent_id,
            "task_type": task_type,
            "payload": payload,
            "priority": priority,
        }
        return self._request("POST", "/agent/execute", json=data)

    # =========================================================================
    # Business Agent Endpoints (H59, H60, TAA)
    # =========================================================================

    def generate_product_offer(
        self,
        customer_profile: Dict[str, Any],
        product_catalog: Optional[list] = None,
    ) -> Dict[str, Any]:
        """
        Generate product offer using H59 Product Agent.

        Args:
            customer_profile: Customer information
            product_catalog: Optional list of products

        Returns:
            Generated product offer
        """
        payload = {"customer_profile": customer_profile}
        if product_catalog:
            payload["product_catalog"] = product_catalog

        return self._request("POST", "/api/agents/product", json=payload)

    def process_sales_lead(
        self,
        lead_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Process sales lead using H60 Sales Agent.

        Args:
            lead_data: Lead information

        Returns:
            Sales lead processing result
        """
        return self._request("POST", "/api/agents/sales", json=lead_data)

    def process_lead_taa(
        self,
        lead_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Process lead using TAA (Triple Assessment) framework.

        Args:
            lead_data: Lead information

        Returns:
            TAA lead scoring result
        """
        return self._request("POST", "/api/taa/process_lead", json=lead_data)

    # =========================================================================
    # Communication Endpoints
    # =========================================================================

    def generate_gmail_draft(
        self,
        to: str,
        context: str,
        subject: Optional[str] = None,
        thread_id: Optional[str] = None,
        tone: str = "professional",
        max_length: int = 200,
        auto_send: bool = False,
    ) -> Dict[str, Any]:
        """
        Generate Gmail draft using AI.

        Args:
            to: Recipient email address
            context: Context or prompt for email generation
            subject: Optional email subject
            thread_id: Optional thread ID for reply
            tone: Desired tone (professional, casual, friendly, formal)
            max_length: Maximum words in response
            auto_send: Auto-send if confidence > threshold

        Returns:
            Gmail draft response with subject, body, confidence scores
        """
        payload = {
            "to": to,
            "context": context,
            "tone": tone,
            "max_length": max_length,
            "auto_send": auto_send,
        }
        if subject:
            payload["subject"] = subject
        if thread_id:
            payload["thread_id"] = thread_id

        return self._request("POST", "/api/gmail/draft", json=payload)

    def process_email(
        self,
        email_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Process email using email agent.

        Args:
            email_data: Email processing data
            agent_request: AgentRequest object

        Returns:
            Agent execution result

        Example:
            >>> request = AgentRequest(
            ...     agent_id="product_agent_h59",
            ...     task_type="generate_offer",
            ...     payload={"product": "Enterprise Plan"}
            ... )
            >>> result = client.execute_agent(request)
        """
        return self._request("POST", "/agent/execute", json=agent_request.model_dump())

    # ===== Business Agents =====

    def generate_product_offer(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate product offer (ProductAgent H59).

        Args:
            payload: Product context and requirements

        Returns:
            Generated offer
        """
        return self._request("POST", "/api/agents/product", json=payload)

    def process_sales_lead(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process sales lead (SalesAgent H60).

        Args:
            payload: Lead data

        Returns:
            Sales processing result
        """
        return self._request("POST", "/api/agents/sales", json=payload)

    def score_lead(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Score lead using TAA (LeadScoringAgent H61).

        Args:
            payload: Lead information

        Returns:
            Lead score and analysis
        """
        return self._request("POST", "/api/taa/process_lead", json=payload)

    # ===== Email Agent =====

    def generate_gmail_draft(self, request: GmailDraftRequest) -> Dict[str, Any]:
        """
        Generate Gmail draft with AI.

        Args:
            request: GmailDraftRequest object

        Returns:
            Gmail draft with subject, body, and confidence scores

        Example:
            >>> draft_request = GmailDraftRequest(
            ...     to="customer@example.com",
            ...     context="Follow up on pricing discussion",
            ...     tone="professional"
            ... )
            >>> draft = client.generate_gmail_draft(draft_request)
            >>> print(draft["subject"])
        """
        return self._request("POST", "/api/gmail/draft", json=request.model_dump())

    def process_email(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process email through EmailAgent.

        Args:
            payload: Email data

        Returns:
            Email processing result
        """
        return self._request("POST", "/api/email/process", json=email_data)

    # =========================================================================
    # Social Media Endpoints
    # =========================================================================

    def publish_facebook(
        self,
        content: str,
        media_urls: Optional[list] = None,
    ) -> Dict[str, Any]:
        """
        Publish to Facebook.

        Args:
            content: Post content
            media_urls: Optional list of media URLs
        return self._request("POST", "/api/email/process", json=payload)

    # ===== Social Media =====

    def publish_facebook_post(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Publish Facebook post (FacebookAgent H64).

        Args:
            payload: Post content and targeting

        Returns:
            Publication result
        """
        payload = {"content": content}
        if media_urls:
            payload["media_urls"] = media_urls

        return self._request("POST", "/api/social/facebook", json=payload)

    def publish_instagram(
        self,
        content: str,
        media_urls: Optional[list] = None,
    ) -> Dict[str, Any]:
        """
        Publish to Instagram.

        Args:
            content: Post content/caption
            media_urls: Optional list of media URLs
        return self._request("POST", "/api/social/facebook", json=payload)

    def publish_instagram_post(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Publish Instagram post (InstagramAgent H65).

        Args:
            payload: Post content and media

        Returns:
            Publication result
        """
        payload = {"content": content}
        if media_urls:
            payload["media_urls"] = media_urls

        return self._request("POST", "/api/social/instagram", json=payload)

    # =========================================================================
    # Integration Endpoints
    # =========================================================================

    def sync_notion(
        self,
        operation: str,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Synchronize with Notion.

        Args:
            operation: Sync operation type
            data: Operation-specific data

        Returns:
            Notion sync result
        """
        payload = {"operation": operation, "data": data}
        return self._request("POST", "/api/notion/sync", json=payload)

    def orchestrate_ceo_task(
        self,
        task: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Orchestrate CEO-level task.

        Args:
            task: Task description
            context: Optional task context

        Returns:
            CEO task orchestration result
        """
        payload = {"task": task}
        if context:
            payload["context"] = context

        return self._request("POST", "/api/orchestrator/ceo_task", json=payload)

    # =========================================================================
    # Code Review Endpoint
    # =========================================================================

    def code_review(
        self,
        code: str,
        language: str = "python",
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Request AI code review.

        Args:
            code: Source code to review
            language: Programming language
            context: Optional context for the review

        Returns:
            Code review with issues and suggestions
        """
        payload = {
            "code": code,
            "language": language,
        }
        if context:
            payload["context"] = context

        return self._request("POST", "/ai/code-review", json=payload)
        return self._request("POST", "/api/social/instagram", json=payload)

    # ===== Code Review =====

    def code_review(self, code: str, language: str = "python", context: Optional[str] = None) -> Dict[str, Any]:
        """
        Request AI code review.

        Args:
            code: Source code to review
            language: Programming language (default: python)
            context: Additional context for review

        Returns:
            Code review with issues and suggestions

        Example:
            >>> code = '''
            ... def add(a, b):
            ...     return a + b
            ... '''
            >>> review = client.code_review(code, language="python")
            >>> print(review["review"])
        """
        return self._request(
            "POST",
            "/ai/code-review",
            json={"code": code, "language": language, "context": context},
        )


class AsyncAiCanClient:
    """
    Async version of AiCanClient for use with asyncio.

    Example:
        >>> import asyncio
        >>> async def main():
        ...     async with AsyncAiCanClient(base_url="https://aican-api-XXX.run.app") as client:
        ...         health = await client.health()
        ...         print(health)
        >>> asyncio.run(main())
    """

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: int = 60,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries

        transport = httpx.AsyncHTTPTransport(retries=max_retries)
        self.client = httpx.AsyncClient(transport=transport, timeout=timeout)

        self.headers = {
            "Content-Type": "application/json",
            "User-Agent": "aican-python-client/0.1.0",
        }
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def close(self):
        """Close the async HTTP client."""
        await self.client.aclose()

    async def _request(
        self,
        method: str,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Async HTTP request with error handling."""
        url = urljoin(self.base_url, endpoint)

        try:
            response = await self.client.request(
                method=method,
                url=url,
                json=json,
                params=params,
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            raise AiCanException(
                message=f"HTTP {e.response.status_code}: {e.response.text}",
                status_code=e.response.status_code,
                response=e.response.json() if e.response.headers.get("content-type") == "application/json" else None,
            )
        except httpx.RequestError as e:
            raise AiCanException(message=f"Request error: {e}")
        except Exception as e:
            raise AiCanException(message=f"Unexpected error: {e}")

    # All methods mirror the sync client, just with async/await
    async def health(self) -> Dict[str, Any]:
        """Async health check."""
        return await self._request("GET", "/health")

    async def execute_workflow(self, workflow: WorkflowRequest) -> Dict[str, Any]:
        """Async workflow execution."""
        return await self._request("POST", "/workflow/execute", json=workflow.model_dump())

    async def execute_agent(self, agent_request: AgentRequest) -> Dict[str, Any]:
        """Async agent execution."""
        return await self._request("POST", "/agent/execute", json=agent_request.model_dump())

    # Add other methods as needed...
