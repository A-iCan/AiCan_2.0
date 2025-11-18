"""ServiceNow ITSM Connector.

Implements ServiceNow REST API integration for incident and task management.
"""

from typing import Dict, List, Any, Optional
import httpx
import logging
from datetime import datetime

from aican.connectors.base import (
    BaseConnector,
    ConnectorConfig,
    AuthType,
    ConnectorException,
    AuthenticationException,
    ConnectorStatus,
)

logger = logging.getLogger(__name__)


class ServiceNowConnector(BaseConnector):
    """ServiceNow ITSM connector using REST API.

    Supports:
    - Basic authentication
    - Incident management
    - Change requests
    - Task management
    - CMDB queries

    Reference: https://developer.servicenow.com/dev.do#!/reference/api/latest/rest
    """

    def __init__(self, config: ConnectorConfig):
        """Initialize ServiceNow connector.

        Args:
            config: Connector configuration with:
                - endpoint: ServiceNow instance URL (e.g., https://instance.service-now.com)
                - credentials.username
                - credentials.password
        """
        super().__init__(config)
        self.api_path = "/api/now/table"

    async def authenticate(self) -> bool:
        """Authenticate with ServiceNow using Basic Auth.

        ServiceNow uses basic authentication for REST API.

        Returns:
            True if authentication successful

        Raises:
            AuthenticationException: If authentication fails
        """
        try:
            creds = self.config.credentials

            # Test authentication with a simple query
            url = f"{self.config.endpoint}{self.api_path}/sys_user"

            auth = (creds["username"], creds["password"])

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    auth=auth,
                    params={"sysparm_limit": 1},
                    timeout=self.config.timeout_seconds,
                )

                if response.status_code != 200:
                    raise AuthenticationException(
                        f"ServiceNow authentication failed: {response.status_code} {response.text}"
                    )

                self.authenticated = True
                self.status = ConnectorStatus.CONNECTED
                # Store credentials for subsequent requests
                self.auth_token = auth  # tuple (username, password)

                self.logger.info(f"Successfully authenticated with ServiceNow at {self.config.endpoint}")

                return True

        except httpx.HTTPError as e:
            raise AuthenticationException(f"HTTP error during authentication: {e}")
        except KeyError as e:
            raise AuthenticationException(f"Missing credential: {e}")
        except Exception as e:
            raise AuthenticationException(f"Authentication failed: {e}")

    async def query(self, table: str, **kwargs) -> List[Dict[str, Any]]:
        """Query ServiceNow table.

        Args:
            table: Table name (incident, change_request, task, etc.)
            **kwargs: Query parameters:
                - sysparm_query: Encoded query string
                - sysparm_limit: Max records to return
                - sysparm_fields: Comma-separated fields

        Returns:
            List of records

        Raises:
            ConnectorException: If query fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.config.endpoint}{self.api_path}/{table}"

            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    auth=self.auth_token,
                    headers=headers,
                    params=kwargs,
                    timeout=self.config.timeout_seconds,
                )

                if response.status_code != 200:
                    raise ConnectorException(
                        f"ServiceNow query failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                result = response.json()
                return result.get("result", [])

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during query: {e}")
        except Exception as e:
            raise ConnectorException(f"Query failed: {e}")

    async def create(self, table: str, data: Dict[str, Any]) -> str:
        """Create ServiceNow record.

        Args:
            table: Table name (incident, change_request, etc.)
            data: Record data

        Returns:
            Created record sys_id

        Raises:
            ConnectorException: If creation fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.config.endpoint}{self.api_path}/{table}"

            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    auth=self.auth_token,
                    headers=headers,
                    json=data,
                    timeout=self.config.timeout_seconds,
                )

                if response.status_code != 201:
                    raise ConnectorException(
                        f"Create {table} failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                result = response.json()
                return result["result"]["sys_id"]

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during create: {e}")
        except Exception as e:
            raise ConnectorException(f"Create failed: {e}")

    async def update(
        self, table: str, sys_id: str, data: Dict[str, Any]
    ) -> bool:
        """Update ServiceNow record.

        Args:
            table: Table name
            sys_id: Record sys_id
            data: Update data

        Returns:
            True if update successful

        Raises:
            ConnectorException: If update fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.config.endpoint}{self.api_path}/{table}/{sys_id}"

            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient() as client:
                response = await client.put(
                    url,
                    auth=self.auth_token,
                    headers=headers,
                    json=data,
                    timeout=self.config.timeout_seconds,
                )

                if response.status_code != 200:
                    raise ConnectorException(
                        f"Update {table} failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                return True

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during update: {e}")
        except Exception as e:
            raise ConnectorException(f"Update failed: {e}")

    async def delete(self, table: str, sys_id: str) -> bool:
        """Delete ServiceNow record.

        Args:
            table: Table name
            sys_id: Record sys_id

        Returns:
            True if deletion successful

        Raises:
            ConnectorException: If deletion fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.config.endpoint}{self.api_path}/{table}/{sys_id}"

            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    url,
                    auth=self.auth_token,
                    timeout=self.config.timeout_seconds,
                )

                if response.status_code != 204:
                    raise ConnectorException(
                        f"Delete {table} failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                return True

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during delete: {e}")
        except Exception as e:
            raise ConnectorException(f"Delete failed: {e}")

    async def create_incident(self, incident_data: Dict[str, Any]) -> str:
        """Create incident in ServiceNow.

        Args:
            incident_data: Incident data with required fields:
                - short_description: Brief description
                - description: Detailed description
                - urgency: 1 (High), 2 (Medium), 3 (Low)
                - impact: 1 (High), 2 (Medium), 3 (Low)

        Returns:
            Created incident sys_id

        Example:
            >>> connector = ServiceNowConnector(config)
            >>> incident_id = await connector.create_incident({
            ...     "short_description": "Server down",
            ...     "description": "Production server is not responding",
            ...     "urgency": "1",
            ...     "impact": "1",
            ...     "caller_id": "user_sys_id"
            ... })
        """
        return await self.create("incident", incident_data)

    async def create_change_request(self, change_data: Dict[str, Any]) -> str:
        """Create change request in ServiceNow.

        Args:
            change_data: Change request data with required fields:
                - short_description
                - description
                - type: standard, normal, emergency
                - risk: high, medium, low

        Returns:
            Created change request sys_id
        """
        return await self.create("change_request", change_data)

    async def get_open_incidents(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get open incidents.

        Args:
            limit: Maximum number of incidents to return

        Returns:
            List of incident records
        """
        return await self.query(
            "incident",
            sysparm_query="state!=6^state!=7",  # Not Resolved or Closed
            sysparm_limit=limit,
            sysparm_fields="number,short_description,state,priority,assigned_to"
        )

    async def resolve_incident(
        self, sys_id: str, resolution_notes: str
    ) -> bool:
        """Resolve an incident.

        Args:
            sys_id: Incident sys_id
            resolution_notes: Resolution notes

        Returns:
            True if resolved successfully
        """
        return await self.update(
            "incident",
            sys_id,
            {
                "state": "6",  # Resolved
                "close_notes": resolution_notes,
                "resolved_at": datetime.utcnow().isoformat()
            }
        )
