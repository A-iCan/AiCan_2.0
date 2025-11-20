"""
Comprehensive unit tests for Tu Agent Notion integration module.

This module provides extensive testing coverage for the NotionIntegrationEngine class,
including API integration, page management, database operations, and error handling.
Tests target >90% code coverage with realistic Notion API scenarios.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from aican.agents.tu_agent.notion_integration import (
    NotionIntegrationEngine, create_notion_integration_engine
)
from aican.agents.tu_agent.config import (
    NotionPage, NotionAPIError, ValidationError, LoggerMixin
)
from aican.agents.tu_agent.security import SecureCredentialManager


class TestNotionIntegrationEngine:
    """Test NotionIntegrationEngine initialization and basic functionality."""
    
    @pytest.fixture
    def mock_credential_manager(self):
        """Create mock credential manager for testing."""
        manager = Mock(spec=SecureCredentialManager)
        manager.get_credentials = AsyncMock(return_value={
            "notion_token": "test_notion_token_123",
            "workspace_id": "test_workspace"
        })
        return manager
    
    @pytest.fixture
    def mock_notion_client(self):
        """Create mock Notion client for testing."""
        client = Mock()
        
        # Mock common API responses
        client.pages.retrieve = AsyncMock(return_value={
            "id": "test_page_123",
            "object": "page",
            "created_time": "2024-01-01T00:00:00.000Z",
            "last_edited_time": "2024-01-01T12:00:00.000Z",
            "properties": {
                "title": {
                    "id": "title",
                    "type": "title",
                    "title": [{"type": "text", "text": {"content": "Test Page"}}]
                },
                "Status": {
                    "id": "status",
                    "type": "select",
                    "select": {"name": "In Progress", "color": "blue"}
                }
            },
            "url": "https://notion.so/test_page_123"
        })
        
        client.pages.create = AsyncMock(return_value={
            "id": "new_page_456",
            "object": "page",
            "created_time": datetime.now().isoformat(),
            "properties": {}
        })
        
        client.pages.update = AsyncMock(return_value={
            "id": "test_page_123",
            "object": "page",
            "last_edited_time": datetime.now().isoformat()
        })
        
        client.databases.query = AsyncMock(return_value={
            "object": "list",
            "results": [
                {
                    "id": "page_1",
                    "properties": {
                        "title": {"title": [{"text": {"content": "Page 1"}}]}
                    }
                },
                {
                    "id": "page_2",
                    "properties": {
                        "title": {"title": [{"text": {"content": "Page 2"}}]}
                    }
                }
            ],
            "has_more": False,
            "next_cursor": None
        })
        
        client.blocks.children.list = AsyncMock(return_value={
            "object": "list",
            "results": [
                {
                    "id": "block_1",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": "Test content"}}]
                    }
                }
            ]
        })
        
        return client
    
    @pytest.mark.unit
    def test_notion_integration_engine_initialization(self, mock_credential_manager):
        """Test NotionIntegrationEngine initialization."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client_class.return_value = Mock()
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            
            assert engine.credential_manager == mock_credential_manager
            assert engine.client is not None
            assert hasattr(engine, 'page_cache')
            assert hasattr(engine, 'sync_status')
    
    @pytest.mark.unit
    def test_create_notion_integration_engine_factory(self, mock_credential_manager):
        """Test NotionIntegrationEngine creation via factory function."""
        with patch('aican.agents.tu_agent.notion_integration.Client'):
            engine = create_notion_integration_engine(
                credential_manager=mock_credential_manager
            )
            
            assert isinstance(engine, NotionIntegrationEngine)
            assert engine.credential_manager == mock_credential_manager
    
    @pytest.mark.unit
    async def test_initialize_with_credentials(self, mock_credential_manager):
        """Test engine initialization with credential validation."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            await engine.initialize()
            
            # Verify credentials were retrieved
            mock_credential_manager.get_credentials.assert_called_once_with("notion")
            
            # Verify client was configured
            mock_client_class.assert_called_once()
    
    @pytest.mark.unit
    async def test_initialization_failure_invalid_credentials(self, mock_credential_manager):
        """Test initialization failure with invalid credentials."""
        mock_credential_manager.get_credentials = AsyncMock(
            side_effect=Exception("Invalid credentials")
        )
        
        with patch('aican.agents.tu_agent.notion_integration.Client'):
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            
            with pytest.raises(NotionAPIError):
                await engine.initialize()


class TestNotionPageOperations:
    """Test Notion page CRUD operations."""
    
    @pytest.fixture
    def notion_engine(self, mock_credential_manager, mock_notion_client):
        """Create NotionIntegrationEngine for testing."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client_class.return_value = mock_notion_client
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            engine.client = mock_notion_client
            return engine
    
    @pytest.mark.unit
    async def test_get_page_success(self, notion_engine, mock_notion_client):
        """Test successful page retrieval."""
        page_id = "test_page_123"
        
        page = await notion_engine.get_page(page_id)
        
        assert page is not None
        assert page.page_id == page_id
        assert page.title == "Test Page"
        assert "In Progress" in str(page.properties)
        
        mock_notion_client.pages.retrieve.assert_called_once_with(page_id)
    
    @pytest.mark.unit
    async def test_get_page_not_found(self, notion_engine, mock_notion_client):
        """Test page retrieval with non-existent page."""
        from notion_client.errors import APIResponseError
        
        mock_notion_client.pages.retrieve = AsyncMock(
            side_effect=APIResponseError(
                response=Mock(status_code=404),
                message="Page not found",
                code="object_not_found"
            )
        )
        
        with pytest.raises(NotionAPIError):
            await notion_engine.get_page("non_existent_page")
    
    @pytest.mark.unit
    async def test_create_page_success(self, notion_engine, mock_notion_client):
        """Test successful page creation."""
        page_data = {
            "parent": {"database_id": "test_database_123"},
            "properties": {
                "title": {
                    "title": [{"text": {"content": "New Test Page"}}]
                },
                "Status": {
                    "select": {"name": "To Do"}
                }
            }
        }
        
        page = await notion_engine.create_page(page_data)
        
        assert page is not None
        assert page.page_id == "new_page_456"
        
        mock_notion_client.pages.create.assert_called_once_with(**page_data)
    
    @pytest.mark.unit
    async def test_create_page_validation_error(self, notion_engine):
        """Test page creation with invalid data."""
        invalid_data = {
            "parent": {},  # Missing required parent info
            "properties": {}  # Missing required properties
        }
        
        with pytest.raises(ValidationError):
            await notion_engine.create_page(invalid_data)
    
    @pytest.mark.unit
    async def test_update_page_success(self, notion_engine, mock_notion_client):
        """Test successful page update."""
        page_id = "test_page_123"
        update_data = {
            "properties": {
                "Status": {
                    "select": {"name": "Completed"}
                },
                "Priority": {
                    "number": 1
                }
            }
        }
        
        updated_page = await notion_engine.update_page(page_id, update_data)
        
        assert updated_page is not None
        assert updated_page.page_id == page_id
        
        mock_notion_client.pages.update.assert_called_once_with(
            page_id, **update_data
        )
    
    @pytest.mark.unit
    async def test_delete_page_success(self, notion_engine, mock_notion_client):
        """Test successful page deletion (archiving)."""
        page_id = "test_page_123"
        
        # Mock archive operation (Notion doesn't have true delete)
        mock_notion_client.pages.update = AsyncMock(return_value={
            "id": page_id,
            "archived": True
        })
        
        result = await notion_engine.delete_page(page_id)
        
        assert result is True
        
        mock_notion_client.pages.update.assert_called_once_with(
            page_id, archived=True
        )
    
    @pytest.mark.unit
    async def test_page_content_extraction(self, notion_engine, mock_notion_client):
        """Test extraction of page content and blocks."""
        page_id = "test_page_123"
        
        content = await notion_engine.get_page_content(page_id)
        
        assert content is not None
        assert "Test content" in content
        
        mock_notion_client.blocks.children.list.assert_called_once_with(
            block_id=page_id
        )


class TestNotionDatabaseOperations:
    """Test Notion database query and management operations."""
    
    @pytest.fixture
    def notion_engine(self, mock_credential_manager, mock_notion_client):
        """Create NotionIntegrationEngine for testing."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client_class.return_value = mock_notion_client
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            engine.client = mock_notion_client
            return engine
    
    @pytest.mark.unit
    async def test_query_database_success(self, notion_engine, mock_notion_client):
        """Test successful database query."""
        database_id = "test_database_123"
        
        results = await notion_engine.query_database(database_id)
        
        assert results is not None
        assert len(results) == 2
        assert all(isinstance(page, NotionPage) for page in results)
        
        mock_notion_client.databases.query.assert_called_once_with(
            database_id=database_id
        )
    
    @pytest.mark.unit
    async def test_query_database_with_filter(self, notion_engine, mock_notion_client):
        """Test database query with filters."""
        database_id = "test_database_123"
        filter_criteria = {
            "property": "Status",
            "select": {"equals": "In Progress"}
        }
        
        results = await notion_engine.query_database(database_id, filter=filter_criteria)
        
        assert results is not None
        
        mock_notion_client.databases.query.assert_called_once_with(
            database_id=database_id,
            filter=filter_criteria
        )
    
    @pytest.mark.unit
    async def test_query_database_with_sort(self, notion_engine, mock_notion_client):
        """Test database query with sorting."""
        database_id = "test_database_123"
        sort_criteria = [
            {
                "property": "Created",
                "direction": "descending"
            }
        ]
        
        results = await notion_engine.query_database(database_id, sorts=sort_criteria)
        
        assert results is not None
        
        mock_notion_client.databases.query.assert_called_once_with(
            database_id=database_id,
            sorts=sort_criteria
        )
    
    @pytest.mark.unit
    async def test_query_database_pagination(self, notion_engine, mock_notion_client):
        """Test database query with pagination."""
        database_id = "test_database_123"
        
        # Mock paginated response
        mock_notion_client.databases.query = AsyncMock(side_effect=[
            {
                "object": "list",
                "results": [{"id": "page_1", "properties": {}}],
                "has_more": True,
                "next_cursor": "cursor_123"
            },
            {
                "object": "list",
                "results": [{"id": "page_2", "properties": {}}],
                "has_more": False,
                "next_cursor": None
            }
        ])
        
        all_results = await notion_engine.query_database_all_pages(database_id)
        
        assert len(all_results) == 2
        assert mock_notion_client.databases.query.call_count == 2
    
    @pytest.mark.unit
    async def test_search_pages(self, notion_engine, mock_notion_client):
        """Test page search functionality."""
        search_query = "test search"
        
        # Mock search response
        mock_notion_client.search = AsyncMock(return_value={
            "object": "list",
            "results": [
                {
                    "id": "search_result_1",
                    "object": "page",
                    "properties": {
                        "title": {"title": [{"text": {"content": "Search Result 1"}}]}
                    }
                }
            ]
        })
        
        results = await notion_engine.search_pages(search_query)
        
        assert results is not None
        assert len(results) == 1
        
        mock_notion_client.search.assert_called_once_with(
            query=search_query,
            filter={"value": "page", "property": "object"}
        )


class TestNotionSyncOperations:
    """Test Notion synchronization and workflow integration."""
    
    @pytest.fixture
    def notion_engine(self, mock_credential_manager, mock_notion_client):
        """Create NotionIntegrationEngine for testing."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client_class.return_value = mock_notion_client
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            engine.client = mock_notion_client
            return engine
    
    @pytest.mark.unit
    async def test_sync_workflow_status(self, notion_engine, mock_notion_client):
        """Test syncing workflow status to Notion."""
        workflow_data = {
            "workflow_id": "test_workflow_123",
            "execution_id": "exec_456",
            "status": "completed",
            "phases": [
                {"name": "phase_1", "status": "completed"},
                {"name": "phase_2", "status": "completed"}
            ],
            "notion_page_id": "workflow_page_789"
        }
        
        result = await notion_engine.sync_workflow_status(workflow_data)
        
        assert result is True
        
        # Verify page was updated with workflow status
        mock_notion_client.pages.update.assert_called_once()
        update_call = mock_notion_client.pages.update.call_args
        assert update_call[0][0] == "workflow_page_789"  # page_id
        assert "completed" in str(update_call[1])  # status in update data
    
    @pytest.mark.unit
    async def test_create_workflow_page(self, notion_engine, mock_notion_client):
        """Test creating a new Notion page for workflow tracking."""
        workflow_config = {
            "workflow_id": "new_workflow_123",
            "name": "Test Workflow",
            "description": "A test workflow for validation",
            "phases": ["init", "process", "complete"],
            "database_id": "workflow_db_456"
        }
        
        page = await notion_engine.create_workflow_page(workflow_config)
        
        assert page is not None
        assert page.page_id == "new_page_456"
        
        # Verify page creation with workflow data
        mock_notion_client.pages.create.assert_called_once()
        create_call = mock_notion_client.pages.create.call_args
        assert create_call[1]["parent"]["database_id"] == "workflow_db_456"
    
    @pytest.mark.unit
    async def test_sync_execution_log(self, notion_engine, mock_notion_client):
        """Test syncing execution logs to Notion."""
        execution_log = {
            "execution_id": "exec_789",
            "workflow_id": "workflow_123",
            "start_time": datetime.now().isoformat(),
            "end_time": datetime.now().isoformat(),
            "status": "completed",
            "logs": [
                {"timestamp": datetime.now().isoformat(), "level": "INFO", "message": "Started"},
                {"timestamp": datetime.now().isoformat(), "level": "INFO", "message": "Completed"}
            ]
        }
        
        result = await notion_engine.sync_execution_log(execution_log)
        
        assert result is True
        
        # Should create or update a page with execution details
        mock_notion_client.pages.create.assert_called()
    
    @pytest.mark.unit
    async def test_bulk_sync_operations(self, notion_engine, mock_notion_client):
        """Test bulk synchronization of multiple items."""
        items_to_sync = [
            {"type": "workflow", "data": {"workflow_id": "wf_1", "status": "completed"}},
            {"type": "workflow", "data": {"workflow_id": "wf_2", "status": "in_progress"}},
            {"type": "execution", "data": {"execution_id": "exec_1", "status": "failed"}}
        ]
        
        results = await notion_engine.bulk_sync(items_to_sync)
        
        assert len(results) == 3
        assert all(result["success"] for result in results)
        
        # Should have made multiple API calls
        assert mock_notion_client.pages.update.call_count >= 2


class TestNotionErrorHandling:
    """Test Notion integration error handling and recovery."""
    
    @pytest.fixture
    def notion_engine(self, mock_credential_manager):
        """Create NotionIntegrationEngine for error testing."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client = Mock()
            mock_client_class.return_value = mock_client
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            engine.client = mock_client
            return engine
    
    @pytest.mark.unit
    async def test_rate_limit_handling(self, notion_engine):
        """Test handling of Notion API rate limits."""
        from notion_client.errors import APIResponseError
        
        # Mock rate limit error
        rate_limit_error = APIResponseError(
            response=Mock(status_code=429, headers={"Retry-After": "1"}),
            message="Rate limited",
            code="rate_limited"
        )
        
        notion_engine.client.pages.retrieve = AsyncMock(
            side_effect=[rate_limit_error, {"id": "page_123", "properties": {}}]
        )
        
        # Should retry and succeed
        page = await notion_engine.get_page_with_retry("page_123")
        assert page is not None
        
        # Should have been called twice (initial + retry)
        assert notion_engine.client.pages.retrieve.call_count == 2
    
    @pytest.mark.unit
    async def test_permission_error_handling(self, notion_engine):
        """Test handling of permission errors."""
        from notion_client.errors import APIResponseError
        
        permission_error = APIResponseError(
            response=Mock(status_code=403),
            message="Insufficient permissions",
            code="unauthorized"
        )
        
        notion_engine.client.pages.retrieve = AsyncMock(side_effect=permission_error)
        
        with pytest.raises(NotionAPIError) as exc_info:
            await notion_engine.get_page("page_123")
        
        assert "permission" in str(exc_info.value).lower()
    
    @pytest.mark.unit
    async def test_network_error_retry(self, notion_engine):
        """Test retry mechanism for network errors."""
        import asyncio
        
        # Mock network errors followed by success
        notion_engine.client.pages.retrieve = AsyncMock(
            side_effect=[
                asyncio.TimeoutError("Network timeout"),
                ConnectionError("Connection failed"),
                {"id": "page_123", "properties": {}}
            ]
        )
        
        page = await notion_engine.get_page_with_retry("page_123", max_retries=3)
        assert page is not None
        
        # Should have been called 3 times (2 failures + 1 success)
        assert notion_engine.client.pages.retrieve.call_count == 3
    
    @pytest.mark.unit
    async def test_invalid_response_handling(self, notion_engine):
        """Test handling of invalid API responses."""
        # Mock malformed response
        notion_engine.client.pages.retrieve = AsyncMock(
            return_value={"invalid": "response", "missing": "required_fields"}
        )
        
        with pytest.raises(NotionAPIError):
            await notion_engine.get_page("page_123")
    
    @pytest.mark.unit
    async def test_circuit_breaker_pattern(self, notion_engine):
        """Test circuit breaker pattern for repeated failures."""
        from notion_client.errors import APIResponseError
        
        # Mock repeated failures
        error = APIResponseError(
            response=Mock(status_code=500),
            message="Internal server error",
            code="internal_error"
        )
        
        notion_engine.client.pages.retrieve = AsyncMock(side_effect=error)
        
        # After multiple failures, circuit should open
        failure_count = 0
        for i in range(10):
            try:
                await notion_engine.get_page(f"page_{i}")
            except NotionAPIError:
                failure_count += 1
        
        assert failure_count == 10
        
        # Circuit breaker should now prevent further calls
        assert notion_engine.circuit_breaker_open is True


class TestNotionCaching:
    """Test Notion data caching and performance optimization."""
    
    @pytest.fixture
    def notion_engine(self, mock_credential_manager, mock_notion_client):
        """Create NotionIntegrationEngine with caching for testing."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client_class.return_value = mock_notion_client
            
            engine = NotionIntegrationEngine(
                credential_manager=mock_credential_manager,
                enable_caching=True,
                cache_ttl=300  # 5 minutes
            )
            engine.client = mock_notion_client
            return engine
    
    @pytest.mark.unit
    async def test_page_caching(self, notion_engine, mock_notion_client):
        """Test page data caching."""
        page_id = "cached_page_123"
        
        # First call should hit API
        page1 = await notion_engine.get_page(page_id)
        assert page1 is not None
        
        # Second call should use cache
        page2 = await notion_engine.get_page(page_id)
        assert page2 is not None
        assert page1.page_id == page2.page_id
        
        # Should only call API once
        mock_notion_client.pages.retrieve.assert_called_once()
    
    @pytest.mark.unit
    async def test_cache_invalidation(self, notion_engine, mock_notion_client):
        """Test cache invalidation on updates."""
        page_id = "updated_page_123"
        
        # Get page (caches result)
        await notion_engine.get_page(page_id)
        
        # Update page (should invalidate cache)
        await notion_engine.update_page(page_id, {"properties": {}})
        
        # Get page again (should hit API again)
        await notion_engine.get_page(page_id)
        
        # Should have called retrieve twice (before and after update)
        assert mock_notion_client.pages.retrieve.call_count == 2
    
    @pytest.mark.unit
    async def test_cache_expiration(self, notion_engine):
        """Test cache expiration based on TTL."""
        page_id = "expiring_page_123"
        
        # Mock short TTL for testing
        notion_engine.cache_ttl = 0.1  # 100ms
        
        # Get page (caches result)
        await notion_engine.get_page(page_id)
        
        # Wait for cache to expire
        await asyncio.sleep(0.2)
        
        # Get page again (should hit API due to expiration)
        await notion_engine.get_page(page_id)
        
        # Should have called API twice
        assert notion_engine.client.pages.retrieve.call_count == 2
    
    @pytest.mark.performance
    async def test_cache_performance_improvement(self, notion_engine, performance_meter):
        """Test performance improvement from caching."""
        page_id = "performance_page_123"
        
        # First call (uncached)
        performance_meter.start()
        await notion_engine.get_page(page_id)
        uncached_time = performance_meter.stop()
        
        # Second call (cached)
        performance_meter.start()
        await notion_engine.get_page(page_id)
        cached_time = performance_meter.stop()
        
        # Cached call should be significantly faster
        assert cached_time < uncached_time * 0.1  # At least 10x faster


class TestNotionBulkOperations:
    """Test Notion bulk operations and batch processing."""
    
    @pytest.fixture
    def notion_engine(self, mock_credential_manager, mock_notion_client):
        """Create NotionIntegrationEngine for bulk testing."""
        with patch('aican.agents.tu_agent.notion_integration.Client') as mock_client_class:
            mock_client_class.return_value = mock_notion_client
            
            engine = NotionIntegrationEngine(credential_manager=mock_credential_manager)
            engine.client = mock_notion_client
            return engine
    
    @pytest.mark.unit
    async def test_bulk_page_creation(self, notion_engine, mock_notion_client):
        """Test bulk creation of multiple pages."""
        pages_data = [
            {
                "parent": {"database_id": "db_123"},
                "properties": {"title": {"title": [{"text": {"content": f"Page {i}"}}]}}
            }
            for i in range(5)
        ]
        
        # Mock successful creations
        mock_notion_client.pages.create = AsyncMock(
            side_effect=[
                {"id": f"page_{i}", "object": "page"}
                for i in range(5)
            ]
        )
        
        results = await notion_engine.bulk_create_pages(pages_data)
        
        assert len(results) == 5
        assert all(result["success"] for result in results)
        assert mock_notion_client.pages.create.call_count == 5
    
    @pytest.mark.unit
    async def test_bulk_page_updates(self, notion_engine, mock_notion_client):
        """Test bulk updates of multiple pages."""
        updates = [
            {
                "page_id": f"page_{i}",
                "properties": {"Status": {"select": {"name": "Updated"}}}
            }
            for i in range(3)
        ]
        
        # Mock successful updates
        mock_notion_client.pages.update = AsyncMock(
            side_effect=[
                {"id": f"page_{i}", "object": "page"}
                for i in range(3)
            ]
        )
        
        results = await notion_engine.bulk_update_pages(updates)
        
        assert len(results) == 3
        assert all(result["success"] for result in results)
        assert mock_notion_client.pages.update.call_count == 3
    
    @pytest.mark.performance
    async def test_bulk_operation_performance(self, notion_engine, performance_meter):
        """Test performance of bulk operations vs individual operations."""
        page_data = [
            {"parent": {"database_id": "db_123"}, "properties": {}}
            for _ in range(10)
        ]
        
        # Test bulk operation
        performance_meter.start()
        await notion_engine.bulk_create_pages(page_data)
        bulk_time = performance_meter.stop()
        
        # Test individual operations
        performance_meter.start()
        for data in page_data:
            await notion_engine.create_page(data)
        individual_time = performance_meter.stop()
        
        # Bulk should be more efficient (due to concurrent execution)
        assert bulk_time < individual_time * 0.8  # At least 20% faster