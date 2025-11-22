"""
Pytest Configuration for AiCan 2.0 Tests

CRITICAL: Set DATABASE_URL for tests BEFORE importing any database modules.
This ensures tests use SQLite instead of PostgreSQL.
"""
import os
import sys
import asyncio
import pytest
import logging
import tempfile
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Generator, AsyncGenerator
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from dataclasses import dataclass

# CRITICAL: Set DATABASE_URL for tests BEFORE any db imports
if "DATABASE_URL" not in os.environ or "postgresql" in os.environ.get("DATABASE_URL", ""):
    os.environ["DATABASE_URL"] = "sqlite:///./test_mergeproof.db"

# Insert project root into sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import database initialization AFTER setting DATABASE_URL
try:
    from aican.mergeproof.saas.db import init_db, engine as mergeproof_engine  # noqa: E402
except ImportError as e:
    print(f"Warning: Could not import MergeProof database: {e}")
    mergeproof_engine = None

# Import core models
from aican.domain.models import LeadRecord, OpportunityRecord  # noqa: E402
from aican.monetization.offer_slots import OfferSlotEngine  # noqa: E402
from aican.orchestrator.core import (  # noqa: E402
    AiCanOrchestrator, WorkflowExecutor, TaskManager,
    BaseOrchestrator, BaseAgent
)
from aican.agents.tu_agent.core import TuAgent, create_tu_agent  # noqa: E402
from aican.state.models import AiCanAgentState, Artifact, ArtifactType  # noqa: E402


# Initialize MergeProof database tables before any tests run
@pytest.fixture(scope="session", autouse=True)
def initialize_mergeproof_db():
    """Initialize MergeProof database schema before running tests.

    This fixture ensures all database tables are created before tests run.
    It's automatically used (autouse=True) and runs once per session.
    """
    if mergeproof_engine is not None:
        try:
            init_db(mergeproof_engine)
            print("\n✅ MergeProof database tables initialized successfully")
        except Exception as e:
            print(f"\n❌ CRITICAL: Failed to initialize MergeProof database: {e}")
            raise


# ============================================================================
# FIXTURES FOR MONETIZATION TESTS
# ============================================================================

@pytest.fixture(scope="session")
def functional_lead() -> LeadRecord:
    """Provide a minimal valid LeadRecord for monetization tests."""
    return LeadRecord(id="L_TEST_001", email="test@aican.dev", name="Test Lead", source="test_suite")


@pytest.fixture(scope="session")
def functional_offer_engine() -> OfferSlotEngine:
    """Provide an initialized OfferSlotEngine using default config."""
    return OfferSlotEngine()


@pytest.fixture
def lead_factory():
    """Factory fixture for creating LeadRecord instances."""
    def _factory(email: str = "test@example.com", company: str | None = None) -> LeadRecord:
        return LeadRecord(email=email, company=company)
    return _factory


# ============================================================================
# FIXTURES FOR COMPREHENSIVE TESTING
# ============================================================================

@dataclass
class TestEnvironment:
    """Test environment configuration"""
    name: str
    base_url: str
    timeout: int
    max_workers: int
    enable_logging: bool = True


@dataclass
class MockCredentials:
    """Mock credentials for testing"""
    notion_token: str = "test_notion_token"
    ssh_private_key: str = "test_ssh_key"
    api_keys: Dict[str, str] = None

    def __post_init__(self):
        if self.api_keys is None:
            self.api_keys = {
                "openai": "test_openai_key",
                "anthropic": "test_anthropic_key"
            }


@dataclass
class PerformanceMetrics:
    """Performance metrics for testing"""
    execution_time: float
    memory_usage: int
    cpu_usage: float
    concurrent_operations: int
    error_rate: float = 0.0


# Test Environment Configurations
TEST_ENVIRONMENTS = {
    "unit": TestEnvironment("unit", "http://localhost", 5, 1),
    "integration": TestEnvironment("integration", "http://localhost:8000", 30, 4),
    "performance": TestEnvironment("performance", "http://localhost:8000", 120, 8),
    "load": TestEnvironment("load", "http://localhost:8000", 300, 16)
}

# Global test configuration
pytest_plugins = ['pytest_asyncio']


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_environment() -> str:
    """Determine test environment from pytest markers"""
    return "unit"  # Default for most tests


@pytest.fixture
def test_config(test_environment: str) -> TestEnvironment:
    """Get test configuration for environment"""
    return TEST_ENVIRONMENTS[test_environment]


@pytest.fixture
def mock_credentials() -> MockCredentials:
    """Provide mock credentials for testing"""
    return MockCredentials()


@pytest.fixture
def temp_directory():
    """Create temporary directory for test files"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def test_logger():
    """Configure test logger"""
    logger = logging.getLogger("aican_test")
    logger.setLevel(logging.DEBUG)

    # Clear existing handlers
    for handler in logger.handlers:
        logger.removeHandler(handler)

    # Add console handler for test output
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


# ============================================================================
# CORE COMPONENT FIXTURES
# ============================================================================

@pytest.fixture
async def orchestrator():
    """Create and initialize AiCan orchestrator for testing"""
    orchestrator = AiCanOrchestrator()
    await orchestrator.initialize()
    yield orchestrator
    await orchestrator.shutdown()


@pytest.fixture
async def workflow_executor() -> WorkflowExecutor:
    """Create workflow executor for testing"""
    return WorkflowExecutor()


@pytest.fixture
def task_manager() -> TaskManager:
    """Create task manager for testing"""
    return TaskManager()


@pytest.fixture
async def tu_agent() -> AsyncGenerator[TuAgent, None]:
    """Create Tu Agent for testing"""
    agent = create_tu_agent("test_tu_agent")
    await agent.initialize()
    yield agent
    # Cleanup if needed


@pytest.fixture
def mock_agent_state() -> AiCanAgentState:
    """Create mock agent state for testing"""
    return {
        "session_id": "test_session_123",
        "tasks": [
            {
                "id": "task_1",
                "description": "Test workflow execution",
                "priority": "normal",
                "created_at": datetime.now().isoformat()
            }
        ],
        "messages": [
            {
                "role": "user",
                "content": "Execute comprehensive development workflow",
                "timestamp": datetime.now().isoformat()
            }
        ],
        "context": {
            "user_id": "test_user",
            "project_type": "development"
        }
    }


# ============================================================================
# MOCK EXTERNAL SERVICES
# ============================================================================

@pytest.fixture
def mock_notion_api():
    """Mock Notion API for testing"""
    mock = AsyncMock()
    mock.pages.create.return_value = Mock(
        id="test_page_id",
        url="https://notion.so/test_page_id",
        properties={}
    )
    mock.databases.query.return_value = Mock(
        results=[],
        has_more=False
    )
    return mock


@pytest.fixture
def mock_n8n_api():
    """Mock n8n API for testing"""
    mock = AsyncMock()
    mock.executions.list.return_value = {"data": []}
    mock.workflows.create.return_value = {
        "id": "test_workflow_id",
        "name": "Test Workflow",
        "active": True
    }
    mock.executions.create.return_value = {
        "id": "test_execution_id",
        "finished": True,
        "mode": "manual",
        "data": {"resultData": {"runData": {}}}
    }
    return mock


@pytest.fixture
def mock_ssh_client():
    """Mock SSH client for testing"""
    mock = Mock()
    mock.connect.return_value = None
    mock.exec_command.return_value = (Mock(), Mock(), Mock())
    mock.close.return_value = None
    return mock


@pytest.fixture
def mock_llm_model():
    """Mock LLM model for testing"""
    mock = AsyncMock()
    mock.generate.return_value = {
        "content": "Test response from LLM",
        "usage": {"tokens": 100},
        "model": "test-model"
    }
    return mock


# ============================================================================
# TEST DATA GENERATORS
# ============================================================================

@pytest.fixture
def sample_workflow_config() -> Dict[str, Any]:
    """Generate sample workflow configuration"""
    return {
        "workflow_id": "test_workflow_001",
        "execution_strategy": "sequential",
        "steps": [
            {
                "id": "step_1",
                "type": "data_processing",
                "timeout": 10,
                "retry_count": 2,
                "dependencies": []
            },
            {
                "id": "step_2",
                "type": "analysis",
                "timeout": 15,
                "retry_count": 1,
                "dependencies": ["step_1"]
            },
            {
                "id": "step_3",
                "type": "code_generation",
                "timeout": 20,
                "retry_count": 3,
                "dependencies": ["step_2"]
            }
        ],
        "max_parallel_steps": 2,
        "timeout": 120
    }


@pytest.fixture
def complex_workflow_config() -> Dict[str, Any]:
    """Generate complex workflow configuration for testing"""
    return {
        "workflow_id": "complex_workflow_001",
        "execution_strategy": "adaptive",
        "steps": [
            {
                "id": "init_step",
                "type": "initialization",
                "timeout": 5,
                "dependencies": [],
                "conditions": []
            },
            {
                "id": "parallel_step_1",
                "type": "data_processing",
                "timeout": 30,
                "dependencies": ["init_step"],
                "estimated_time": 25
            },
            {
                "id": "parallel_step_2",
                "type": "analysis",
                "timeout": 30,
                "dependencies": ["init_step"],
                "estimated_time": 20
            },
            {
                "id": "conditional_step",
                "type": "code_generation",
                "timeout": 45,
                "dependencies": ["parallel_step_1", "parallel_step_2"],
                "conditions": [
                    {
                        "type": "step_completed",
                        "step_id": "parallel_step_1"
                    },
                    {
                        "type": "result_contains",
                        "step_id": "parallel_step_2",
                        "key": "confidence",
                        "value": 0.8
                    }
                ]
            },
            {
                "id": "final_step",
                "type": "deployment",
                "timeout": 60,
                "dependencies": ["conditional_step"]
            }
        ],
        "max_parallel_steps": 4,
        "timeout": 300,
        "initial_data": {
            "project_name": "test_project",
            "version": "1.0.0"
        }
    }


@pytest.fixture
def error_scenarios() -> List[Dict[str, Any]]:
    """Generate error scenarios for testing"""
    return [
        {
            "name": "timeout_error",
            "step_config": {
                "id": "timeout_step",
                "type": "slow_operation",
                "timeout": 0.1,  # Very short timeout
                "retry_count": 0
            },
            "expected_status": "timeout"
        },
        {
            "name": "dependency_error",
            "step_config": {
                "id": "dependent_step",
                "type": "dependent_operation",
                "dependencies": ["missing_step"],
                "timeout": 10
            },
            "expected_status": "blocked"
        },
        {
            "name": "execution_error",
            "step_config": {
                "id": "error_step",
                "type": "error_operation",
                "timeout": 10,
                "retry_count": 1
            },
            "expected_status": "failed"
        }
    ]


# ============================================================================
# PERFORMANCE TESTING FIXTURES
# ============================================================================

@pytest.fixture
def performance_test_data() -> Dict[str, Any]:
    """Generate data for performance testing"""
    return {
        "concurrent_workflows": 10,
        "steps_per_workflow": 5,
        "max_execution_time": 60,
        "expected_throughput": 100,  # operations per second
        "memory_limit_mb": 512,
        "cpu_limit_percent": 80
    }


@pytest.fixture
def load_test_scenarios() -> List[Dict[str, Any]]:
    """Generate load test scenarios"""
    return [
        {
            "name": "light_load",
            "concurrent_users": 5,
            "workflows_per_user": 2,
            "duration_seconds": 30
        },
        {
            "name": "medium_load",
            "concurrent_users": 15,
            "workflows_per_user": 3,
            "duration_seconds": 60
        },
        {
            "name": "heavy_load",
            "concurrent_users": 50,
            "workflows_per_user": 5,
            "duration_seconds": 120
        }
    ]


# ============================================================================
# SECURITY TESTING FIXTURES
# ============================================================================

@pytest.fixture
def security_test_cases() -> List[Dict[str, Any]]:
    """Generate security test cases"""
    return [
        {
            "name": "sql_injection",
            "input": "'; DROP TABLE users; --",
            "expected_result": "sanitized"
        },
        {
            "name": "xss_attempt",
            "input": "<script>alert('xss')</script>",
            "expected_result": "escaped"
        },
        {
            "name": "path_traversal",
            "input": "../../../etc/passwd",
            "expected_result": "blocked"
        },
        {
            "name": "command_injection",
            "input": "; rm -rf /",
            "expected_result": "sanitized"
        }
    ]


@pytest.fixture
def mock_secure_credentials():
    """Mock secure credential storage"""
    credentials = {
        "notion": {
            "token": "encrypted_notion_token",
            "workspace_id": "test_workspace"
        },
        "ssh": {
            "private_key": "encrypted_ssh_key",
            "public_key": "test_public_key"
        },
        "api_keys": {
            "openai": "encrypted_openai_key",
            "anthropic": "encrypted_anthropic_key"
        }
    }

    mock_manager = Mock()
    mock_manager.get_credentials.return_value = credentials
    mock_manager.store_credentials.return_value = True
    mock_manager.validate_access.return_value = True

    return mock_manager


# ============================================================================
# UTILITY FUNCTIONS FOR TESTS
# ============================================================================

def create_test_artifact(artifact_type: ArtifactType = ArtifactType.CONFIGURATION) -> Artifact:
    """Create test artifact"""
    return Artifact(
        id=f"test_artifact_{int(time.time())}",
        type=artifact_type,
        content={"test": "data", "timestamp": datetime.now().isoformat()},
        metadata={"test": True, "environment": "test"},
        created_by="test_agent",
        created_at=datetime.now(),
        version="1.0.0",
        validation_status="valid",
        confidence_score=0.95
    )


def assert_workflow_result(result: Dict[str, Any], expected_status: str = "completed"):
    """Assert workflow result structure and status"""
    assert "status" in result
    assert "workflow_id" in result
    assert result["status"] == expected_status

    if expected_status == "completed":
        assert "step_results" in result
        assert "total_steps" in result
        assert "completed_steps" in result


def assert_performance_metrics(metrics: PerformanceMetrics, max_time: float, max_memory: int):
    """Assert performance metrics meet requirements"""
    assert metrics.execution_time <= max_time, f"Execution time {metrics.execution_time}s exceeds limit {max_time}s"
    assert metrics.memory_usage <= max_memory, f"Memory usage {metrics.memory_usage}MB exceeds limit {max_memory}MB"
    assert metrics.error_rate <= 0.05, f"Error rate {metrics.error_rate} exceeds 5% threshold"


async def wait_for_workflow_completion(orchestrator: AiCanOrchestrator,
                                     workflow_id: str,
                                     timeout: float = 30.0) -> Dict[str, Any]:
    """Wait for workflow completion with timeout"""
    start_time = time.time()

    while time.time() - start_time < timeout:
        # In a real implementation, you would check workflow status
        # For testing, we'll simulate completion
        await asyncio.sleep(0.1)

        # Mock completion check
        if time.time() - start_time > 1.0:  # Simulate 1 second execution
            return {
                "workflow_id": workflow_id,
                "status": "completed",
                "execution_time": time.time() - start_time
            }

    raise TimeoutError(f"Workflow {workflow_id} did not complete within {timeout}s")


# ============================================================================
# TEST MARKERS FOR CATEGORIZATION
# ============================================================================

def pytest_configure(config):
    """Configure custom pytest markers"""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "performance: Performance tests")
    config.addinivalue_line("markers", "security: Security tests")
    config.addinivalue_line("markers", "load: Load tests")
    config.addinivalue_line("markers", "slow: Slow tests")


# ============================================================================
# CLEANUP UTILITIES
# ============================================================================

@pytest.fixture
def isolated_db_connection():
    """Create isolated SQLite database connection for testing.

    This fixture provides a temporary in-memory database for each test,
    ensuring complete isolation between tests (no shared state).

    Pattern: AWS testing best practices - ephemeral test databases
    """
    import sqlite3

    # Create in-memory database (isolated, no file I/O)
    conn = sqlite3.connect(':memory:')

    # Initialize schema for TAA Scientific Notebook
    cursor = conn.cursor()

    # Activity logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            value REAL,
            data TEXT,
            correlation_id TEXT
        )
    ''')

    # Metrics table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL,
            agent_id TEXT,
            metadata TEXT
        )
    ''')

    # Create indices
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON activity_logs(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_agent_id ON activity_logs(agent_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_metric_name ON metrics(metric_name)')

    conn.commit()

    yield conn

    # Cleanup
    conn.close()


@pytest.fixture(autouse=True)
def cleanup_test_environment():
    """Cleanup test environment after each test"""
    yield
    # Cleanup code here
    # Reset global state, clear caches, etc.
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop is not None:
        setattr(loop, 'close_if_alive', lambda: None)
