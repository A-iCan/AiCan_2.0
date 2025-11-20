"""Model Context Protocol (MCP) Adapter.

Implements MCP standard for external tool and knowledge server integration.

Based on industry standards from:
- Salesforce Agentforce 3 (MCP support announced)
- Google Vertex AI (MCP integration)
- Microsoft Copilot Studio (MCP for external APIs)

MCP enables agents to:
- Connect to external knowledge servers
- Access real-time data sources
- Integrate with third-party APIs
- Maintain simplified maintenance

Reference: ENTERPRISE_AI_BEST_PRACTICES_2025.md § 1.3
"""

from typing import Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import asyncio
import json
import logging

import httpx

logger = logging.getLogger(__name__)


class MCPProtocolVersion(Enum):
    """Supported MCP protocol versions."""

    V2025_11 = "2025-11"  # Latest standard
    V2024_12 = "2024-12"  # Previous version


class MCPResourceType(Enum):
    """Types of MCP resources."""

    KNOWLEDGE_BASE = "knowledge_base"
    API_ENDPOINT = "api_endpoint"
    DATABASE = "database"
    FILE_SYSTEM = "file_system"
    SEARCH_ENGINE = "search_engine"


@dataclass
class MCPConnection:
    """MCP connection configuration."""

    connection_id: str
    server_url: str
    protocol_version: MCPProtocolVersion
    resource_type: MCPResourceType
    auth_token: Optional[str] = None
    timeout_seconds: int = 30
    max_retries: int = 3
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_used: Optional[datetime] = None
    status: str = "active"  # active, inactive, error


@dataclass
class MCPRequest:
    """MCP request to external server."""

    request_id: str
    connection_id: str
    query: str
    context: dict[str, Any] = field(default_factory=dict)
    filters: Optional[dict] = None
    limit: int = 10
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class MCPResponse:
    """Response from MCP server."""

    request_id: str
    status: str  # success, error, partial
    data: Any = None
    error: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)


class MCPAdapter:
    """Production-grade MCP adapter for external integrations.

    Implements the Model Context Protocol standard for connecting
    agents to external knowledge servers and APIs.

    Features:
    - Connection pooling and management
    - Automatic retries with exponential backoff
    - Request/response transformation
    - Error handling and recovery
    - Performance metrics tracking
    """

    def __init__(self):
        """Initialize MCP adapter."""
        self._connections: dict[str, MCPConnection] = {}
        self._client = httpx.AsyncClient(timeout=30.0)
        self._metrics: dict[str, dict] = {}

    async def connect_knowledge_server(
        self,
        server_url: str,
        connection_id: str,
        protocol_version: str = "2025-11",
        auth_token: Optional[str] = None,
        **kwargs
    ) -> MCPConnection:
        """Connect to external knowledge server via MCP.

        Args:
            server_url: Knowledge server URL
            connection_id: Unique connection identifier
            protocol_version: MCP protocol version
            auth_token: Optional authentication token
            **kwargs: Additional connection parameters

        Returns:
            MCP connection object

        Raises:
            MCPConnectionError: If connection fails
        """
        try:
            version = MCPProtocolVersion(protocol_version)
        except ValueError:
            version = MCPProtocolVersion.V2025_11

        connection = MCPConnection(
            connection_id=connection_id,
            server_url=server_url,
            protocol_version=version,
            resource_type=kwargs.get(
                "resource_type",
                MCPResourceType.KNOWLEDGE_BASE
            ),
            auth_token=auth_token,
            timeout_seconds=kwargs.get("timeout_seconds", 30),
            max_retries=kwargs.get("max_retries", 3),
            metadata=kwargs.get("metadata", {})
        )

        # Test connection
        try:
            await self._test_connection(connection)
            connection.status = "active"
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            connection.status = "error"
            raise MCPConnectionError(
                f"Failed to connect to {server_url}: {e}"
            )

        self._connections[connection_id] = connection
        logger.info(
            f"Connected to MCP server: {connection_id} "
            f"({server_url}, protocol {protocol_version})"
        )

        return connection

    async def query_external_tool(
        self,
        connection_id: str,
        query: str,
        context: Optional[dict] = None,
        **kwargs
    ) -> MCPResponse:
        """Query external tool via MCP standard.

        Args:
            connection_id: Connection to use
            query: Query string
            context: Optional context data
            **kwargs: Additional query parameters

        Returns:
            MCP response with results

        Raises:
            MCPConnectionError: If connection not found
            MCPQueryError: If query fails
        """
        if connection_id not in self._connections:
            raise MCPConnectionError(
                f"Connection {connection_id} not found"
            )

        connection = self._connections[connection_id]
        start_time = datetime.utcnow()

        request = MCPRequest(
            request_id=f"mcp_{connection_id}_{start_time.timestamp()}",
            connection_id=connection_id,
            query=query,
            context=context or {},
            filters=kwargs.get("filters"),
            limit=kwargs.get("limit", 10)
        )

        # Execute with retries
        last_error = None
        for attempt in range(connection.max_retries):
            try:
                response = await self._execute_query(connection, request)

                # Update metrics
                duration = (
                    datetime.utcnow() - start_time
                ).total_seconds() * 1000
                response.duration_ms = duration

                self._update_metrics(connection_id, success=True)
                connection.last_used = datetime.utcnow()

                return response

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Query attempt {attempt + 1} failed: {e}"
                )

                if attempt < connection.max_retries - 1:
                    # Exponential backoff
                    await asyncio.sleep(2 ** attempt)
                    continue

        # All retries failed
        self._update_metrics(connection_id, success=False)
        raise MCPQueryError(
            f"Query failed after {connection.max_retries} attempts: "
            f"{last_error}"
        )

    async def query_knowledge_base(
        self,
        connection_id: str,
        question: str,
        context: Optional[dict] = None,
        top_k: int = 5
    ) -> list[dict]:
        """Query knowledge base and return top-k results.

        Args:
            connection_id: Connection to knowledge base
            question: Question to answer
            context: Optional context
            top_k: Number of results to return

        Returns:
            List of knowledge base results
        """
        response = await self.query_external_tool(
            connection_id,
            question,
            context,
            limit=top_k
        )

        if response.status == "success":
            return response.data if isinstance(response.data, list) else []
        else:
            logger.error(f"Knowledge base query failed: {response.error}")
            return []

    async def _test_connection(self, connection: MCPConnection) -> None:
        """Test MCP connection.

        Args:
            connection: Connection to test

        Raises:
            Exception: If connection test fails
        """
        headers = self._build_headers(connection)

        # Test with health check endpoint
        health_url = f"{connection.server_url}/health"

        try:
            response = await self._client.get(
                health_url,
                headers=headers,
                timeout=connection.timeout_seconds
            )
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise Exception(f"Health check failed: {e}")

    async def _execute_query(
        self,
        connection: MCPConnection,
        request: MCPRequest
    ) -> MCPResponse:
        """Execute MCP query.

        Args:
            connection: MCP connection
            request: Query request

        Returns:
            MCP response

        Raises:
            Exception: On query error
        """
        headers = self._build_headers(connection)

        # Build request payload
        payload = {
            "query": request.query,
            "context": request.context,
            "limit": request.limit,
            "protocol_version": connection.protocol_version.value
        }

        if request.filters:
            payload["filters"] = request.filters

        # Execute request
        try:
            response = await self._client.post(
                f"{connection.server_url}/query",
                json=payload,
                headers=headers,
                timeout=connection.timeout_seconds
            )
            response.raise_for_status()

            data = response.json()

            return MCPResponse(
                request_id=request.request_id,
                status="success",
                data=data.get("results", []),
                metadata=data.get("metadata", {})
            )

        except httpx.HTTPError as e:
            return MCPResponse(
                request_id=request.request_id,
                status="error",
                error=str(e)
            )

    def _build_headers(self, connection: MCPConnection) -> dict:
        """Build HTTP headers for MCP request.

        Args:
            connection: MCP connection

        Returns:
            Headers dictionary
        """
        headers = {
            "Content-Type": "application/json",
            "MCP-Protocol-Version": connection.protocol_version.value
        }

        if connection.auth_token:
            headers["Authorization"] = f"Bearer {connection.auth_token}"

        return headers

    def _update_metrics(self, connection_id: str, success: bool) -> None:
        """Update connection metrics.

        Args:
            connection_id: Connection ID
            success: Whether query succeeded
        """
        if connection_id not in self._metrics:
            self._metrics[connection_id] = {
                "total_queries": 0,
                "successful_queries": 0,
                "failed_queries": 0,
                "success_rate": 1.0
            }

        metrics = self._metrics[connection_id]
        metrics["total_queries"] += 1

        if success:
            metrics["successful_queries"] += 1
        else:
            metrics["failed_queries"] += 1

        metrics["success_rate"] = (
            metrics["successful_queries"] / metrics["total_queries"]
        )

    def get_connection(self, connection_id: str) -> Optional[MCPConnection]:
        """Get connection by ID.

        Args:
            connection_id: Connection identifier

        Returns:
            Connection or None if not found
        """
        return self._connections.get(connection_id)

    def get_metrics(self, connection_id: str) -> dict[str, Any]:
        """Get connection metrics.

        Args:
            connection_id: Connection identifier

        Returns:
            Metrics dictionary
        """
        return self._metrics.get(connection_id, {})

    async def disconnect(self, connection_id: str) -> None:
        """Disconnect from MCP server.

        Args:
            connection_id: Connection to disconnect
        """
        if connection_id in self._connections:
            connection = self._connections[connection_id]
            connection.status = "inactive"
            del self._connections[connection_id]
            logger.info(f"Disconnected from {connection_id}")

    async def close(self) -> None:
        """Close all connections and cleanup."""
        await self._client.aclose()
        self._connections.clear()
        logger.info("MCP adapter closed")


class MCPConnectionError(Exception):
    """MCP connection error."""
    pass


class MCPQueryError(Exception):
    """MCP query error."""
    pass
