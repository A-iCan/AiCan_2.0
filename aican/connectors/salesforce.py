"""Salesforce CRM Connector.

Implements Salesforce REST API integration with OAuth2 authentication.
"""

from typing import Dict, List, Any, Optional
import asyncio
import httpx
import logging
from datetime import datetime, timedelta

from aican.connectors.base import (
    BaseConnector,
    ConnectorConfig,
    AuthType,
    ConnectorException,
    AuthenticationException,
    ConnectorStatus,
)

logger = logging.getLogger(__name__)


class SalesforceConnector(BaseConnector):
    """Salesforce CRM connector using REST API.

    Supports:
    - OAuth2 authentication
    - SOQL queries
    - Standard and custom objects
    - Lead, Account, Contact, Opportunity management

    Reference: https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/
    """

    def __init__(self, config: ConnectorConfig):
        """Initialize Salesforce connector.

        Args:
            config: Connector configuration with:
                - credentials.client_id
                - credentials.client_secret
                - credentials.username
                - credentials.password
                - credentials.security_token
        """
        super().__init__(config)
        self.instance_url: Optional[str] = None
        self.api_version = "v59.0"  # Latest as of 2025

    async def authenticate(self) -> bool:
        """Authenticate with Salesforce using OAuth2 password flow.

        Returns:
            True if authentication successful

        Raises:
            AuthenticationException: If authentication fails
        """
        try:
            creds = self.config.credentials

            # OAuth2 password flow
            auth_url = f"{self.config.endpoint}/services/oauth2/token"

            data = {
                "grant_type": "password",
                "client_id": creds["client_id"],
                "client_secret": creds["client_secret"],
                "username": creds["username"],
                "password": f"{creds['password']}{creds.get('security_token', '')}",
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    auth_url, data=data, timeout=self.config.timeout_seconds
                )

                if response.status_code != 200:
                    raise AuthenticationException(
                        f"Salesforce authentication failed: {response.text}"
                    )

                auth_data = response.json()
                self.auth_token = auth_data["access_token"]
                self.instance_url = auth_data["instance_url"]
                self.authenticated = True
                self.status = ConnectorStatus.CONNECTED

                self.logger.info(
                    f"Successfully authenticated with Salesforce at {self.instance_url}"
                )

                return True

        except httpx.HTTPError as e:
            raise AuthenticationException(f"HTTP error during authentication: {e}")
        except KeyError as e:
            raise AuthenticationException(f"Missing credential: {e}")
        except Exception as e:
            raise AuthenticationException(f"Authentication failed: {e}")

    async def query(self, soql: str, **kwargs) -> List[Dict[str, Any]]:
        """Execute SOQL query.

        Args:
            soql: SOQL query string
            **kwargs: Additional parameters (e.g., include_deleted=True)

        Returns:
            List of records

        Raises:
            ConnectorException: If query fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.instance_url}/services/data/{self.api_version}/query"

            headers = {"Authorization": f"Bearer {self.auth_token}"}

            params = {"q": soql}
            if kwargs.get("include_deleted"):
                url = f"{self.instance_url}/services/data/{self.api_version}/queryAll"

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=self.config.timeout_seconds,
                )

                if response.status_code != 200:
                    raise ConnectorException(
                        f"SOQL query failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                result = response.json()
                return result.get("records", [])

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during query: {e}")
        except Exception as e:
            raise ConnectorException(f"Query failed: {e}")

    async def create(self, entity: str, data: Dict[str, Any]) -> str:
        """Create Salesforce object.

        Args:
            entity: Object type (Lead, Account, Contact, etc.)
            data: Object data

        Returns:
            Created object ID

        Raises:
            ConnectorException: If creation fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.instance_url}/services/data/{self.api_version}/sobjects/{entity}"

            headers = {
                "Authorization": f"Bearer {self.auth_token}",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url, headers=headers, json=data, timeout=self.config.timeout_seconds
                )

                if response.status_code not in [200, 201]:
                    raise ConnectorException(
                        f"Create {entity} failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                result = response.json()
                return result["id"]

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during create: {e}")
        except Exception as e:
            raise ConnectorException(f"Create failed: {e}")

    async def update(
        self, entity: str, entity_id: str, data: Dict[str, Any]
    ) -> bool:
        """Update Salesforce object.

        Args:
            entity: Object type
            entity_id: Object ID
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
            url = f"{self.instance_url}/services/data/{self.api_version}/sobjects/{entity}/{entity_id}"

            headers = {
                "Authorization": f"Bearer {self.auth_token}",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient() as client:
                response = await client.patch(
                    url, headers=headers, json=data, timeout=self.config.timeout_seconds
                )

                if response.status_code != 204:
                    raise ConnectorException(
                        f"Update {entity} failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                return True

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during update: {e}")
        except Exception as e:
            raise ConnectorException(f"Update failed: {e}")

    async def delete(self, entity: str, entity_id: str) -> bool:
        """Delete Salesforce object.

        Args:
            entity: Object type
            entity_id: Object ID

        Returns:
            True if deletion successful

        Raises:
            ConnectorException: If deletion fails
        """
        if not self.authenticated:
            await self.authenticate()

        self._check_rate_limit()

        try:
            url = f"{self.instance_url}/services/data/{self.api_version}/sobjects/{entity}/{entity_id}"

            headers = {"Authorization": f"Bearer {self.auth_token}"}

            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    url, headers=headers, timeout=self.config.timeout_seconds
                )

                if response.status_code != 204:
                    raise ConnectorException(
                        f"Delete {entity} failed: {response.status_code} {response.text}"
                    )

                self._record_request()

                return True

        except httpx.HTTPError as e:
            raise ConnectorException(f"HTTP error during delete: {e}")
        except Exception as e:
            raise ConnectorException(f"Delete failed: {e}")

    async def create_lead(self, lead_data: Dict[str, Any]) -> str:
        """Create lead in Salesforce.

        Args:
            lead_data: Lead data with required fields:
                - FirstName
                - LastName
                - Company

        Returns:
            Created Lead ID

        Example:
            >>> connector = SalesforceConnector(config)
            >>> lead_id = await connector.create_lead({
            ...     "FirstName": "John",
            ...     "LastName": "Doe",
            ...     "Company": "Acme Corp",
            ...     "Email": "john.doe@acme.com"
            ... })
        """
        return await self.create("Lead", lead_data)

    async def create_opportunity(self, opp_data: Dict[str, Any]) -> str:
        """Create opportunity in Salesforce.

        Args:
            opp_data: Opportunity data with required fields:
                - Name
                - StageName
                - CloseDate
                - Amount (optional)

        Returns:
            Created Opportunity ID
        """
        return await self.create("Opportunity", opp_data)

    async def get_recent_leads(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent leads.

        Args:
            limit: Maximum number of leads to return

        Returns:
            List of lead records
        """
        soql = f"SELECT Id, Name, Company, Email, Status FROM Lead ORDER BY CreatedDate DESC LIMIT {limit}"
        return await self.query(soql)
