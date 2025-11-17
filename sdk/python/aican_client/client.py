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
    """

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self._client = httpx.Client(timeout=timeout)

        # Set default headers
        self._headers = {"Content-Type": "application/json"}
        if api_key:
            self._headers["Authorization"] = f"Bearer {api_key}"

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        """Close the underlying HTTP client"""
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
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
                method=method,
                url=url,
                json=json,
                params=params,
                headers=self._headers,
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
        """
        Get workflow execution status.

        Args:
            workflow_id: Workflow identifier

        Returns:
            Workflow status information
        """
        return self._request("GET", f"/workflow/{workflow_id}/status")

    def workflow_templates(self) -> Dict[str, Any]:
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
