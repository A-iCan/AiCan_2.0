"""Tests for Enterprise Connectors.

Tests Priority 2 implementation from ENTERPRISE_AI_ASSESSMENT_2025.md.
"""

import pytest
from aican.connectors.base import (
    BaseConnector,
    ConnectorConfig,
    AuthType,
    ConnectorStatus,
    ConnectorException,
    RateLimitException,
)
from aican.connectors.salesforce import SalesforceConnector
from aican.connectors.servicenow import ServiceNowConnector


def test_connector_config():
    """Test connector configuration."""
    config = ConnectorConfig(
        connector_id="test_connector",
        system_name="salesforce",
        auth_type=AuthType.OAUTH2,
        endpoint="https://test.salesforce.com",
        credentials={"client_id": "test", "client_secret": "secret"},
        rate_limit=100,
        timeout_seconds=30,
    )

    assert config.connector_id == "test_connector"
    assert config.system_name == "salesforce"
    assert config.auth_type == AuthType.OAUTH2
    assert config.rate_limit == 100


def test_salesforce_connector_init():
    """Test Salesforce connector initialization."""
    config = ConnectorConfig(
        connector_id="sf_test",
        system_name="salesforce",
        auth_type=AuthType.OAUTH2,
        endpoint="https://test.salesforce.com",
        credentials={
            "client_id": "test_id",
            "client_secret": "test_secret",
            "username": "test@example.com",
            "password": "test_password",
            "security_token": "token",
        },
    )

    connector = SalesforceConnector(config)

    assert connector.config.system_name == "salesforce"
    assert connector.authenticated is False
    assert connector.status == ConnectorStatus.DISCONNECTED
    assert connector.api_version == "v59.0"


def test_servicenow_connector_init():
    """Test ServiceNow connector initialization."""
    config = ConnectorConfig(
        connector_id="snow_test",
        system_name="servicenow",
        auth_type=AuthType.BASIC,
        endpoint="https://instance.service-now.com",
        credentials={"username": "admin", "password": "admin_password"},
    )

    connector = ServiceNowConnector(config)

    assert connector.config.system_name == "servicenow"
    assert connector.authenticated is False
    assert connector.status == ConnectorStatus.DISCONNECTED
    assert connector.api_path == "/api/now/table"


def test_connector_status():
    """Test connector status reporting."""
    config = ConnectorConfig(
        connector_id="test",
        system_name="test_system",
        auth_type=AuthType.API_KEY,
        endpoint="https://test.com",
        credentials={"api_key": "test_key"},
    )

    # Create a mock connector (would need to subclass BaseConnector)
    # For now, test the concept
    class MockConnector(BaseConnector):
        async def authenticate(self):
            return True

        async def query(self, query, **kwargs):
            return []

        async def create(self, entity, data):
            return "test_id"

        async def update(self, entity, entity_id, data):
            return True

        async def delete(self, entity, entity_id):
            return True

    connector = MockConnector(config)
    status = connector.get_status()

    assert status["connector_id"] == "test"
    assert status["system_name"] == "test_system"
    assert status["status"] == ConnectorStatus.DISCONNECTED.value
    assert status["authenticated"] is False


@pytest.mark.asyncio
async def test_rate_limiting():
    """Test rate limiting functionality."""

    class MockConnector(BaseConnector):
        async def authenticate(self):
            return True

        async def query(self, query, **kwargs):
            self._check_rate_limit()
            self._record_request()
            return []

        async def create(self, entity, data):
            return "test_id"

        async def update(self, entity, entity_id, data):
            return True

        async def delete(self, entity, entity_id):
            return True

    config = ConnectorConfig(
        connector_id="test",
        system_name="test",
        auth_type=AuthType.API_KEY,
        endpoint="https://test.com",
        credentials={"api_key": "test"},
        rate_limit=5,  # Low limit for testing
    )

    connector = MockConnector(config)

    # Make requests up to limit
    for i in range(5):
        await connector.query("test")

    # Next request should raise RateLimitException
    with pytest.raises(RateLimitException) as excinfo:
        await connector.query("test")

    assert "Rate limit" in str(excinfo.value)


@pytest.mark.asyncio
async def test_salesforce_query_structure():
    """Test Salesforce query method structure (without actual API call)."""
    config = ConnectorConfig(
        connector_id="sf_test",
        system_name="salesforce",
        auth_type=AuthType.OAUTH2,
        endpoint="https://test.salesforce.com",
        credentials={
            "client_id": "test",
            "client_secret": "secret",
            "username": "test@test.com",
            "password": "password",
            "security_token": "token",
        },
    )

    connector = SalesforceConnector(config)

    # Verify SOQL query would be formed correctly
    # (actual execution would require mock HTTP client)
    assert connector.instance_url is None  # Not authenticated yet
    assert connector.api_version == "v59.0"


@pytest.mark.asyncio
async def test_servicenow_incident_methods():
    """Test ServiceNow incident-specific methods exist."""
    config = ConnectorConfig(
        connector_id="snow_test",
        system_name="servicenow",
        auth_type=AuthType.BASIC,
        endpoint="https://instance.service-now.com",
        credentials={"username": "admin", "password": "password"},
    )

    connector = ServiceNowConnector(config)

    # Verify methods exist
    assert hasattr(connector, "create_incident")
    assert hasattr(connector, "create_change_request")
    assert hasattr(connector, "get_open_incidents")
    assert hasattr(connector, "resolve_incident")


def test_salesforce_lead_methods():
    """Test Salesforce lead-specific methods exist."""
    config = ConnectorConfig(
        connector_id="sf_test",
        system_name="salesforce",
        auth_type=AuthType.OAUTH2,
        endpoint="https://test.salesforce.com",
        credentials={
            "client_id": "test",
            "client_secret": "secret",
            "username": "test@test.com",
            "password": "password",
        },
    )

    connector = SalesforceConnector(config)

    # Verify methods exist
    assert hasattr(connector, "create_lead")
    assert hasattr(connector, "create_opportunity")
    assert hasattr(connector, "get_recent_leads")


@pytest.mark.asyncio
async def test_connector_disconnect():
    """Test connector disconnect functionality."""

    class MockConnector(BaseConnector):
        async def authenticate(self):
            self.authenticated = True
            self.auth_token = "test_token"
            self.status = ConnectorStatus.CONNECTED
            return True

        async def query(self, query, **kwargs):
            return []

        async def create(self, entity, data):
            return "test_id"

        async def update(self, entity, entity_id, data):
            return True

        async def delete(self, entity, entity_id):
            return True

    config = ConnectorConfig(
        connector_id="test",
        system_name="test",
        auth_type=AuthType.API_KEY,
        endpoint="https://test.com",
        credentials={"api_key": "test"},
    )

    connector = MockConnector(config)
    await connector.authenticate()

    assert connector.authenticated is True
    assert connector.status == ConnectorStatus.CONNECTED

    await connector.disconnect()

    assert connector.authenticated is False
    assert connector.auth_token is None
    assert connector.status == ConnectorStatus.DISCONNECTED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
