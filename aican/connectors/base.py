"""Base Connector Framework for Enterprise Systems.

Provides abstract base class and standard interfaces for all connectors.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional, Dict, List
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class AuthType(Enum):
    """Authentication types supported."""

    OAUTH2 = "oauth2"
    API_KEY = "api_key"
    SAML = "saml"
    BASIC = "basic"
    JWT = "jwt"


class ConnectorStatus(Enum):
    """Connector status."""

    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


@dataclass
class ConnectorConfig:
    """Standard connector configuration."""

    connector_id: str
    system_name: str  # salesforce, sap, servicenow, etc.
    auth_type: AuthType
    endpoint: str
    credentials: Dict[str, Any]
    rate_limit: int = 100  # requests per minute
    timeout_seconds: int = 30
    retry_count: int = 3
    retry_backoff_seconds: int = 2


class ConnectorException(Exception):
    """Base exception for connector errors."""

    pass


class AuthenticationException(ConnectorException):
    """Authentication failed."""

    pass


class RateLimitException(ConnectorException):
    """Rate limit exceeded."""

    pass


class ConnectorTimeoutException(ConnectorException):
    """Connector operation timed out."""

    pass


class BaseConnector(ABC):
    """Base class for all enterprise system connectors.

    Provides standard interface for authentication, querying, and CRUD operations.
    """

    def __init__(self, config: ConnectorConfig):
        """Initialize connector.

        Args:
            config: Connector configuration
        """
        self.config = config
        self.status = ConnectorStatus.DISCONNECTED
        self.authenticated = False
        self.auth_token: Optional[str] = None
        self.last_request_time: Optional[datetime] = None
        self._request_count = 0
        self.logger = logging.getLogger(f"{self.__class__.__name__}")

    @abstractmethod
    async def authenticate(self) -> bool:
        """Authenticate with target system.

        Returns:
            True if authentication successful

        Raises:
            AuthenticationException: If authentication fails
        """
        pass

    @abstractmethod
    async def query(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """Query data from system.

        Args:
            query: Query string (SQL, SOQL, etc.)
            **kwargs: Additional query parameters

        Returns:
            List of result records

        Raises:
            ConnectorException: If query fails
        """
        pass

    @abstractmethod
    async def create(self, entity: str, data: Dict[str, Any]) -> str:
        """Create entity in system.

        Args:
            entity: Entity type (e.g., "Lead", "Account")
            data: Entity data

        Returns:
            Created entity ID

        Raises:
            ConnectorException: If creation fails
        """
        pass

    @abstractmethod
    async def update(
        self, entity: str, entity_id: str, data: Dict[str, Any]
    ) -> bool:
        """Update entity in system.

        Args:
            entity: Entity type
            entity_id: Entity identifier
            data: Update data

        Returns:
            True if update successful

        Raises:
            ConnectorException: If update fails
        """
        pass

    @abstractmethod
    async def delete(self, entity: str, entity_id: str) -> bool:
        """Delete entity from system.

        Args:
            entity: Entity type
            entity_id: Entity identifier

        Returns:
            True if deletion successful

        Raises:
            ConnectorException: If deletion fails
        """
        pass

    async def get(
        self, entity: str, entity_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get entity by ID.

        Args:
            entity: Entity type
            entity_id: Entity identifier

        Returns:
            Entity data or None if not found

        Raises:
            ConnectorException: If retrieval fails
        """
        # Default implementation using query
        results = await self.query(f"SELECT * FROM {entity} WHERE id = '{entity_id}'")
        return results[0] if results else None

    async def disconnect(self) -> None:
        """Disconnect from system and cleanup resources."""
        self.authenticated = False
        self.auth_token = None
        self.status = ConnectorStatus.DISCONNECTED
        self.logger.info(f"Disconnected from {self.config.system_name}")

    def _check_rate_limit(self) -> None:
        """Check if rate limit is exceeded.

        Raises:
            RateLimitException: If rate limit exceeded
        """
        if not self.last_request_time:
            return

        elapsed = (datetime.utcnow() - self.last_request_time).total_seconds()

        # Reset counter if more than 1 minute has passed
        if elapsed >= 60:
            self._request_count = 0
            return

        # Check if we've exceeded rate limit
        if self._request_count >= self.config.rate_limit:
            raise RateLimitException(
                f"Rate limit of {self.config.rate_limit} requests/minute exceeded"
            )

    def _record_request(self) -> None:
        """Record request for rate limiting."""
        self.last_request_time = datetime.utcnow()
        self._request_count += 1

    def get_status(self) -> Dict[str, Any]:
        """Get connector status information.

        Returns:
            Dict with status, authentication state, request count, etc.
        """
        return {
            "connector_id": self.config.connector_id,
            "system_name": self.config.system_name,
            "status": self.status.value,
            "authenticated": self.authenticated,
            "request_count": self._request_count,
            "last_request_time": self.last_request_time.isoformat()
            if self.last_request_time
            else None,
        }
