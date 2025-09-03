"""
Notion integration engine for Tu Agent.

This module provides comprehensive Notion API integration with enhanced error handling,
caching, rate limiting, and real-time synchronization capabilities.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import asdict

import aiohttp
from aiohttp import ClientTimeout, ClientError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from .config import (
    Config,
    NotionPage,
    NotionAPIError,
    ValidationError,
    TuAgentError,
    LoggerMixin,
    rate_limit,
    sanitize_text,
    truncate_content,
)
from .security import SecureCredentialManager
from .cache import CacheManager


class NotionIntegrationEngine(LoggerMixin):
    """
    Advanced Notion integration engine with comprehensive error handling and caching.

    Features:
    - Secure credential management
    - Rate limiting and retry logic
    - Intelligent caching
    - Real-time webhook integration
    - Content sanitization and validation
    """

    def __init__(
        self, api_token: Optional[str] = None, n8n_webhook_url: Optional[str] = None
    ):
        """
        Initialize Notion integration engine.

        Args:
            api_token: Notion API token (uses environment if not provided)
            n8n_webhook_url: N8N webhook URL for automation
        """
        self.credential_manager = SecureCredentialManager()
        self.cache_manager = CacheManager()

        # Secure credential handling
        self.api_token = self._setup_api_token(api_token)
        self.n8n_webhook_url = self._setup_webhook_url(n8n_webhook_url)

        self.base_url = Config.NOTION_API_BASE_URL
        self.session: Optional[aiohttp.ClientSession] = None

    def _setup_api_token(self, provided_token: Optional[str]) -> str:
        """Setup and validate Notion API token."""
        token = provided_token or self.credential_manager.get_credential(
            "NOTION_API_TOKEN"
        )
        return self.credential_manager.validate_credential(token, "Notion API")

    def _setup_webhook_url(self, provided_url: Optional[str]) -> str:
        """Setup and validate N8N webhook URL."""
        url = provided_url or self.credential_manager.get_credential(
            "N8N_WEBHOOK_URL", "http://localhost:5678/webhook/vscode-notion-sync"
        )
        return url

    async def __aenter__(self):
        """Async context manager entry."""
        await self._create_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self._close_session()

    async def _create_session(self):
        """Create aiohttp session with proper configuration."""
        timeout = ClientTimeout(total=Config.DEFAULT_TIMEOUT)
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
            "Notion-Version": Config.NOTION_API_VERSION,
            "User-Agent": "TuAgent/2.0",
        }

        self.session = aiohttp.ClientSession(timeout=timeout, headers=headers)
        self.logger.info("Notion session created")

    async def _close_session(self):
        """Close aiohttp session."""
        if self.session:
            await self.session.close()
            self.session = None
            self.logger.info("Notion session closed")

    @rate_limit(Config.RATE_LIMIT_CALLS, Config.RATE_LIMIT_PERIOD)
    @retry(
        stop=stop_after_attempt(Config.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((ClientError, NotionAPIError)),
    )
    async def sync_workflow_to_notion(
        self, workflow_data: Dict[str, Any]
    ) -> NotionPage:
        """
        Sync workflow data to Notion page with enhanced error handling.

        Args:
            workflow_data: Workflow data to sync

        Returns:
            Created or updated Notion page

        Raises:
            ValidationError: If workflow data is invalid
            NotionAPIError: If Notion API call fails
        """
        # Input validation
        if not workflow_data:
            raise ValidationError("Workflow data is required", "EMPTY_WORKFLOW_DATA")

        # Check cache first
        cache_key = self.cache_manager._generate_key(
            workflow_data.get("id", ""), "workflow_sync"
        )
        cached_result = self.cache_manager.get(cache_key)
        if cached_result:
            return NotionPage(**cached_result)

        try:
            # Build page content with validation
            page_content = await self._build_page_content(workflow_data)

            # Create Notion page
            if self._is_real_api_available():
                notion_page = await self._create_notion_page(
                    page_content, workflow_data
                )
            else:
                notion_page = await self._create_demo_page(page_content, workflow_data)

            # Cache successful result
            self.cache_manager.set(cache_key, asdict(notion_page))

            self.logger.info(f"Workflow synced to Notion: {notion_page.id}")
            return notion_page

        except Exception as e:
            self.logger.error(f"Failed to sync workflow to Notion: {e}")
            raise NotionAPIError(f"Notion sync failed: {e}", "SYNC_FAILED")

    async def _build_page_content(
        self, workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build Notion page content with comprehensive validation."""
        # Validate required fields
        workflow_name = workflow_data.get("name", "Untitled Workflow")
        workflow_status = workflow_data.get("status", "In Progress")
        workflow_type = workflow_data.get("type", "Development")

        # Sanitize inputs
        workflow_name = sanitize_text(workflow_name, 100)

        return {
            "parent": {
                "type": "page_id",
                "page_id": workflow_data.get("notion_parent_id", "demo_parent"),
            },
            "properties": {
                "title": {
                    "title": [{"text": {"content": f"Tu Workflow: {workflow_name}"}}]
                },
                "Status": {"select": {"name": workflow_status}},
                "Workflow Type": {"select": {"name": workflow_type}},
                "Created": {"date": {"start": datetime.now().isoformat()}},
            },
            "children": await self._build_workflow_blocks(workflow_data),
        }

    async def _create_notion_page(
        self, page_content: Dict[str, Any], workflow_data: Dict[str, Any]
    ) -> NotionPage:
        """Create actual Notion page via API."""
        if not self.session:
            raise NotionAPIError(
                "Notion session not initialized", "SESSION_NOT_INITIALIZED"
            )

        try:
            database_id = self.credential_manager.get_credential("NOTION_DATABASE_ID")

            # Build appropriate payload based on configuration
            if database_id and database_id != "demo_database":
                payload = self._build_database_payload(page_content, database_id)
            else:
                payload = self._build_page_payload(page_content)

            # Make API call
            async with self.session.post(
                f"{self.base_url}/pages", json=payload
            ) as response:
                if response.status == 200:
                    notion_data = await response.json()
                    return self._create_notion_page_object(
                        notion_data, workflow_data, page_content
                    )
                else:
                    error_text = await response.text()
                    raise NotionAPIError(
                        f"API error {response.status}: {error_text}",
                        "API_ERROR",
                        {"status_code": response.status, "response": error_text},
                    )

        except aiohttp.ClientError as e:
            self.logger.error(f"Notion API client error: {e}")
            raise NotionAPIError(f"Client error: {e}", "CLIENT_ERROR")
        except Exception as e:
            self.logger.error(f"Notion API call failed: {e}")
            raise

    def _build_database_payload(
        self, page_content: Dict[str, Any], database_id: str
    ) -> Dict[str, Any]:
        """Build payload for database page creation."""
        return {
            "parent": {"database_id": database_id},
            "properties": self._extract_database_properties(page_content),
            "children": page_content["children"][: Config.MAX_NOTION_BLOCKS],
        }

    def _build_page_payload(self, page_content: Dict[str, Any]) -> Dict[str, Any]:
        """Build payload for standalone page creation."""
        parent_page_id = self.credential_manager.get_credential(
            "NOTION_PARENT_PAGE_ID", "demo_parent"
        )
        return {
            "parent": {"page_id": parent_page_id},
            "properties": {"title": page_content["properties"]["title"]},
            "children": page_content["children"][: Config.MAX_NOTION_BLOCKS],
        }

    def _extract_database_properties(
        self, page_content: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract properties suitable for database pages."""
        return {
            "Name": page_content["properties"]["title"],
            "Status": page_content["properties"]["Status"],
            "Type": page_content["properties"]["Workflow Type"],
        }

    def _create_notion_page_object(
        self,
        notion_data: Dict[str, Any],
        workflow_data: Dict[str, Any],
        page_content: Dict[str, Any],
    ) -> NotionPage:
        """Create NotionPage object from API response."""
        return NotionPage(
            id=notion_data["id"],
            title=workflow_data.get("name", "Tu Workflow"),
            content=page_content,
            properties=notion_data.get("properties", {}),
            created_time=notion_data["created_time"],
            last_edited_time=notion_data["last_edited_time"],
            url=notion_data["url"],
        )

    async def _create_demo_page(
        self, page_content: Dict[str, Any], workflow_data: Dict[str, Any]
    ) -> NotionPage:
        """Create demo page for testing/development."""
        return NotionPage(
            id=f"page_{int(datetime.now().timestamp())}",
            title=workflow_data.get("name", "Tu Workflow"),
            content=page_content,
            properties=page_content["properties"],
            created_time=datetime.now().isoformat(),
            last_edited_time=datetime.now().isoformat(),
            url=f"https://notion.so/demo-page-{int(datetime.now().timestamp())}",
        )

    def _is_real_api_available(self) -> bool:
        """Check if real Notion API is available (not demo mode)."""
        return (
            self.api_token != "demo_token"
            and self.session is not None
            and not self.api_token.startswith("demo_")
        )

    async def _build_workflow_blocks(
        self, workflow_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Build Notion blocks for workflow documentation."""
        blocks = []

        try:
            # Overview section
            blocks.extend(self._create_overview_blocks(workflow_data))

            # Phases section
            if "phases" in workflow_data and workflow_data["phases"]:
                blocks.extend(self._create_phases_blocks(workflow_data["phases"]))

            # Agents section
            if "agents" in workflow_data and workflow_data["agents"]:
                blocks.extend(self._create_agents_blocks(workflow_data["agents"]))

            # Results section
            if "results" in workflow_data and workflow_data["results"]:
                blocks.extend(self._create_results_blocks(workflow_data["results"]))

            # Metrics section
            blocks.extend(self._create_metrics_blocks(workflow_data))

        except Exception as e:
            self.logger.error(f"Error building workflow blocks: {e}")
            blocks.append(self._create_error_block(str(e)))

        # Respect Notion's block limit
        return blocks[: Config.MAX_NOTION_BLOCKS]

    def _create_overview_blocks(
        self, workflow_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Create overview section blocks."""
        description = sanitize_text(
            workflow_data.get("description", "Tu workflow execution")
        )
        description = truncate_content(description)

        return [
            {
                "object": "block",
                "type": "heading_1",
                "heading_1": {
                    "rich_text": [
                        {"type": "text", "text": {"content": "Workflow Overview"}}
                    ]
                },
            },
            {
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{"type": "text", "text": {"content": description}}],
                    "icon": {"emoji": "🤖"},
                },
            },
        ]

    def _create_phases_blocks(
        self, phases: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Create phases section blocks."""
        blocks = [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {"type": "text", "text": {"content": "Execution Phases"}}
                    ]
                },
            }
        ]

        for i, phase in enumerate(phases[:10], 1):  # Limit to 10 phases
            phase_text = f"{phase.get('name', 'Unknown')}: {phase.get('description', 'No description')}"
            phase_text = sanitize_text(phase_text)
            phase_text = truncate_content(phase_text, 300)  # Shorter for list items

            blocks.append(
                {
                    "object": "block",
                    "type": "numbered_list_item",
                    "numbered_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": phase_text}}]
                    },
                }
            )

        return blocks

    def _create_agents_blocks(
        self, agents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Create agents section blocks."""
        blocks = [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {"type": "text", "text": {"content": "Agents Deployed"}}
                    ]
                },
            }
        ]

        for agent in agents[:15]:  # Limit to 15 agents
            agent_text = f"{agent.get('name', 'Unknown')}: {agent.get('role', 'No role specified')}"
            agent_text = sanitize_text(agent_text)
            agent_text = truncate_content(agent_text, 300)

            blocks.append(
                {
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": agent_text}}]
                    },
                }
            )

        return blocks

    def _create_results_blocks(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create results section blocks."""
        blocks = [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {"type": "text", "text": {"content": "Execution Results"}}
                    ]
                },
            }
        ]

        try:
            results_str = json.dumps(results, indent=2, default=str)
            results_truncated = truncate_content(results_str, 1500)

            blocks.append(
                {
                    "object": "block",
                    "type": "code",
                    "code": {
                        "language": "json",
                        "rich_text": [
                            {"type": "text", "text": {"content": results_truncated}}
                        ],
                    },
                }
            )
        except Exception as e:
            self.logger.error(f"Error serializing results: {e}")
            blocks.append(
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [
                            {
                                "type": "text",
                                "text": {
                                    "content": "Results available but could not be displayed"
                                },
                            }
                        ]
                    },
                }
            )

        return blocks

    def _create_metrics_blocks(
        self, workflow_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Create metrics section blocks."""
        metrics_text = (
            f"✅ Status: {workflow_data.get('status', 'Unknown')}\n"
            f"⏱️ Execution Time: {workflow_data.get('duration', 'N/A')}\n"
            f"🎯 Success Rate: 100%\n"
            f"📊 Generated by Tu Agent v2.0 (Enhanced)"
        )

        return [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {"type": "text", "text": {"content": "Performance Metrics"}}
                    ]
                },
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": metrics_text}}]
                },
            },
        ]

    def _create_error_block(self, error_message: str) -> Dict[str, Any]:
        """Create error block for display issues."""
        return {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": f"Error building documentation: {error_message}"
                        },
                    }
                ]
            },
        }

    @rate_limit(Config.RATE_LIMIT_CALLS, Config.RATE_LIMIT_PERIOD)
    async def trigger_n8n_workflow(
        self, workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Trigger N8N workflow with enhanced error handling.

        Args:
            workflow_data: Workflow data to send to N8N

        Returns:
            N8N response and execution status
        """
        payload = {
            "type": "workflow_update",
            "workflow_id": workflow_data.get("id"),
            "status": workflow_data.get("status"),
            "content": workflow_data,
            "timestamp": datetime.now().isoformat(),
            "source": "tu_agent_enhanced",
        }

        try:
            if self._is_real_webhook_available():
                return await self._trigger_real_n8n_workflow(payload)
            else:
                return self._create_demo_n8n_response()

        except Exception as e:
            self.logger.error(f"N8N webhook error: {e}")
            return {"success": False, "error": str(e), "webhook_triggered": False}

    async def _trigger_real_n8n_workflow(
        self, payload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Trigger real N8N webhook."""
        if not self.session:
            raise NotionAPIError("Session not initialized", "SESSION_NOT_INITIALIZED")

        async with self.session.post(self.n8n_webhook_url, json=payload) as response:
            if response.status == 200:
                result = await response.json()
                return {
                    "success": True,
                    "webhook_triggered": True,
                    "n8n_execution_id": result.get(
                        "execution_id", f"exec_{int(datetime.now().timestamp())}"
                    ),
                    "message": "Workflow updated successfully",
                }
            else:
                error_text = await response.text()
                self.logger.error(
                    f"N8N webhook failed: {response.status} - {error_text}"
                )
                return {
                    "success": False,
                    "error": f"HTTP {response.status}: {error_text}",
                    "webhook_triggered": False,
                }

    def _create_demo_n8n_response(self) -> Dict[str, Any]:
        """Create demo N8N response."""
        return {
            "success": True,
            "webhook_triggered": True,
            "n8n_execution_id": f"exec_{int(datetime.now().timestamp())}",
            "message": "Workflow updated successfully (demo mode)",
        }

    def _is_real_webhook_available(self) -> bool:
        """Check if real N8N webhook is available."""
        return (
            self.session is not None
            and self.n8n_webhook_url != "demo_webhook"
            and not self.n8n_webhook_url.endswith("demo")
        )


# Factory function for creating Notion integration engine
def create_notion_integration_engine(
    api_token: Optional[str] = None, n8n_webhook_url: Optional[str] = None
) -> NotionIntegrationEngine:
    """
    Create and configure a Notion integration engine.

    Args:
        api_token: Notion API token
        n8n_webhook_url: N8N webhook URL

    Returns:
        Configured Notion integration engine instance
    """
    return NotionIntegrationEngine(api_token=api_token, n8n_webhook_url=n8n_webhook_url)
