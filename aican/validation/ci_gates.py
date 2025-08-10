"""
CI Gates and Testing System for AiCan 2.0

Implements automated testing gates with:
- Targeted tests after each milestone
- Failure blocking with advancement prevention
- Auto-retry mechanisms before human escalation
- Test result aggregation and reporting
"""

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import json
from pathlib import Path

# Import orchestrator for milestone integration
try:
    from aican.orchestrator.event_driven import Event, EventType, EventBus
    from aican.tools.sandboxed_executor import (
        create_sandboxed_tool_system, ExecutionRequest, ExecutionMode, ExecutionResult
    )
except ImportError:
    # Fallback for testing
    pass


class TestType(str, Enum):
    """Types of tests that can be executed."""
    UNIT = "unit"
    INTEGRATION = "integration"
    FUNCTIONAL = "functional"
    PERFORMANCE = "performance"
    SECURITY = "security"
    REGRESSION = "regression"
    ACCEPTANCE = "acceptance"


class TestStatus(str, Enum):
    """Test execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class GateStatus(str, Enum):
    """CI gate status."""
    OPEN = "open"
    CLOSED = "closed"
    BLOCKED = "blocked"
    ESCALATED = "escalated"


@dataclass
class TestCase:
    """Individual test case specification."""
    id: str
    name: str
    test_type: TestType
    command: str
    working_directory: Optional[str] = None
    timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    retry_count: int = 2
    critical: bool = False
    dependencies: List[str] = field(default_factory=list)
    
    # Runtime state
    status: TestStatus = TestStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    output: str = ""
    error_message: str = ""
    retry_attempts: int = 0


@dataclass
class TestSuite:
    """Collection of related test cases."""
    id: str
    name: str
    tests: List[TestCase] = field(default_factory=list)
    parallel_execution: bool = True
    fail_fast: bool = False
    
    def add_test(self, test: TestCase) -> None:
        """Add a test case to the suite."""
        self.tests.append(test)
    
    def get_critical_tests(self) -> List[TestCase]:
        """Get critical tests that must pass."""
        return [test for test in self.tests if test.critical]
    
    def get_test_by_id(self, test_id: str) -> Optional[TestCase]:
        """Get test case by ID."""
        return next((test for test in self.tests if test.id == test_id), None)


@dataclass
class Milestone:
    """Development milestone with associated tests."""
    id: str
    name: str
    description: str
    test_suites: List[TestSuite] = field(default_factory=list)
    required_approvals: int = 1
    auto_advance: bool = False
    
    # Gate configuration
    max_retries: int = 3
    escalation_threshold: timedelta = field(default_factory=lambda: timedelta(hours=2))
    
    def add_test_suite(self, suite: TestSuite) -> None:
        """Add a test suite to the milestone."""
        self.test_suites.append(suite)


@dataclass
class TestResult:
    """Test execution result."""
    test_id: str
    status: TestStatus
    execution_time: float
    output: str
    error_message: str = ""
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GateReport:
    """CI gate execution report."""
    milestone_id: str
    gate_status: GateStatus
    test_results: List[TestResult] = field(default_factory=list)
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    execution_time: float = 0.0
    retry_attempts: int = 0
    escalation_reason: Optional[str] = None
    generated_at: datetime = field(default_factory=datetime.now)


class TestExecutor:
    """Executes individual test cases."""
    
    def __init__(self, tool_system=None):
        self.logger = logging.getLogger(__name__)
        self.tool_system = tool_system or create_sandboxed_tool_system()
    
    async def execute_test(self, test: TestCase) -> TestResult:
        """Execute a single test case."""
        self.logger.info(f"Executing test: {test.name}")
        
        start_time = datetime.now()
        test.start_time = start_time
        test.status = TestStatus.RUNNING
        
        try:
            # Prepare execution request
            request = ExecutionRequest(
                tool_name="test",
                parameters={
                    "framework": self._detect_test_framework(test.command),
                    "command": test.command,
                    "path": test.working_directory or "."
                },
                mode=ExecutionMode.SANDBOX,
                timeout=test.timeout
            )
            
            # Execute test
            result = await self.tool_system.execute_tool(request)
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            # Determine test status
            if result.success and result.exit_code == 0:
                test.status = TestStatus.PASSED
            else:
                test.status = TestStatus.FAILED
            
            test.end_time = end_time
            test.output = result.stdout
            test.error_message = result.stderr
            
            return TestResult(
                test_id=test.id,
                status=test.status,
                execution_time=execution_time,
                output=result.stdout,
                error_message=result.stderr,
                metrics={
                    "exit_code": result.exit_code,
                    "files_created": len(result.files_created),
                    "sandbox_id": result.sandbox_id
                }
            )
            
        except asyncio.TimeoutError:
            test.status = TestStatus.ERROR
            test.error_message = "Test timed out"
            
            return TestResult(
                test_id=test.id,
                status=TestStatus.ERROR,
                execution_time=test.timeout.total_seconds(),
                output="",
                error_message="Test execution timed out"
            )
            
        except Exception as e:
            test.status = TestStatus.ERROR
            test.error_message = str(e)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return TestResult(
                test_id=test.id,
                status=TestStatus.ERROR,
                execution_time=execution_time,
                output="",
                error_message=str(e)
            )
    
    def _detect_test_framework(self, command: str) -> str:
        """Detect test framework from command."""
        if "pytest" in command:
            return "pytest"
        elif "jest" in command:
            return "jest"
        elif "mvn test" in command or "maven" in command:
            return "maven"
        elif "npm test" in command:
            return "npm"
        elif "go test" in command:
            return "go"
        else:
            return "shell"


class SuiteExecutor:
    """Executes test suites with parallelization and dependency management."""
    
    def __init__(self, test_executor: TestExecutor):
        self.test_executor = test_executor
        self.logger = logging.getLogger(__name__)
    
    async def execute_suite(self, suite: TestSuite) -> List[TestResult]:
        """Execute all tests in a suite."""
        self.logger.info(f"Executing test suite: {suite.name}")
        
        results = []
        
        if suite.parallel_execution:
            results = await self._execute_parallel(suite)
        else:
            results = await self._execute_sequential(suite)
        
        return results
    
    async def _execute_parallel(self, suite: TestSuite) -> List[TestResult]:
        """Execute tests in parallel."""
        # Group tests by dependencies
        independent_tests = [test for test in suite.tests if not test.dependencies]
        dependent_tests = [test for test in suite.tests if test.dependencies]
        
        results = []
        completed_tests = set()
        
        # Execute independent tests first
        if independent_tests:
            tasks = [self.test_executor.execute_test(test) for test in independent_tests]
            parallel_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(parallel_results):
                if isinstance(result, Exception):
                    # Handle execution exception
                    test = independent_tests[i]
                    result = TestResult(
                        test_id=test.id,
                        status=TestStatus.ERROR,
                        execution_time=0.0,
                        output="",
                        error_message=str(result)
                    )
                
                results.append(result)
                
                # Track completion for dependency resolution
                if result.status in [TestStatus.PASSED, TestStatus.FAILED]:
                    completed_tests.add(result.test_id)
                
                # Check fail-fast
                if suite.fail_fast and result.status == TestStatus.FAILED:
                    self.logger.warning(f"Failing fast due to test failure: {result.test_id}")
                    return results
        
        # Execute dependent tests in dependency order
        while dependent_tests:
            ready_tests = []
            
            for test in dependent_tests[:]:
                if all(dep in completed_tests for dep in test.dependencies):
                    ready_tests.append(test)
                    dependent_tests.remove(test)
            
            if not ready_tests:
                # Circular dependency or missing dependency
                self.logger.error("Circular dependency or missing dependency detected")
                break
            
            # Execute ready tests
            tasks = [self.test_executor.execute_test(test) for test in ready_tests]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    test = ready_tests[i]
                    result = TestResult(
                        test_id=test.id,
                        status=TestStatus.ERROR,
                        execution_time=0.0,
                        output="",
                        error_message=str(result)
                    )
                
                results.append(result)
                completed_tests.add(result.test_id)
                
                if suite.fail_fast and result.status == TestStatus.FAILED:
                    return results
        
        return results
    
    async def _execute_sequential(self, suite: TestSuite) -> List[TestResult]:
        """Execute tests sequentially."""
        results = []
        
        for test in suite.tests:
            result = await self.test_executor.execute_test(test)
            results.append(result)
            
            if suite.fail_fast and result.status == TestStatus.FAILED:
                break
        
        return results


class CIGateSystem:
    """Main CI gate system managing milestones and test execution."""
    
    def __init__(self, event_bus: Optional[EventBus] = None):
        self.logger = logging.getLogger(__name__)
        self.event_bus = event_bus or EventBus()
        
        # Executors
        self.test_executor = TestExecutor()
        self.suite_executor = SuiteExecutor(self.test_executor)
        
        # State management
        self.milestones: Dict[str, Milestone] = {}
        self.gate_reports: List[GateReport] = []
        self.active_executions: Dict[str, asyncio.Task] = {}
        
        # Configuration
        self.config = {
            "max_concurrent_suites": 3,
            "default_retry_count": 3,
            "escalation_timeout": timedelta(hours=2),
            "auto_cleanup_reports": True,
            "max_report_history": 100
        }
        
        # Setup event handlers
        self._setup_event_handlers()
    
    def _setup_event_handlers(self) -> None:
        """Setup event handlers for milestone integration."""
        
        async def handle_milestone_completed(event: Event):
            """Handle milestone completion events."""
            milestone_id = event.data.get("milestone_id")
            if milestone_id and milestone_id in self.milestones:
                await self.execute_milestone_tests(milestone_id)
        
        # Subscribe to milestone events
        self.event_bus.subscribe("milestone_completed", handle_milestone_completed)
    
    def register_milestone(self, milestone: Milestone) -> None:
        """Register a milestone with its test suites."""
        self.milestones[milestone.id] = milestone
        self.logger.info(f"Registered milestone: {milestone.name}")
    
    async def execute_milestone_tests(self, milestone_id: str) -> GateReport:
        """Execute all tests for a milestone and generate gate report."""
        
        if milestone_id not in self.milestones:
            raise ValueError(f"Milestone {milestone_id} not found")
        
        milestone = self.milestones[milestone_id]
        self.logger.info(f"Starting CI gate execution for milestone: {milestone.name}")
        
        start_time = datetime.now()
        all_results = []
        retry_attempts = 0
        
        # Execute tests with retry logic
        while retry_attempts <= milestone.max_retries:
            try:
                # Execute all test suites
                for suite in milestone.test_suites:
                    suite_results = await self.suite_executor.execute_suite(suite)
                    all_results.extend(suite_results)
                
                # Check if critical tests passed
                critical_failures = self._check_critical_failures(milestone, all_results)
                
                if not critical_failures:
                    # All critical tests passed
                    break
                
                # Retry failed tests if attempts remaining
                if retry_attempts < milestone.max_retries:
                    self.logger.warning(f"Critical test failures detected, retrying (attempt {retry_attempts + 1})")
                    retry_attempts += 1
                    
                    # Reset failed tests for retry
                    failed_test_ids = {result.test_id for result in critical_failures}
                    all_results = [r for r in all_results if r.test_id not in failed_test_ids]
                    
                    # Re-execute only failed tests
                    await self._retry_failed_tests(milestone, failed_test_ids)
                else:
                    # Max retries reached, escalate
                    break
                    
            except Exception as e:
                self.logger.error(f"Error during milestone test execution: {e}")
                retry_attempts += 1
        
        # Generate gate report
        execution_time = (datetime.now() - start_time).total_seconds()
        report = self._generate_gate_report(milestone_id, all_results, execution_time, retry_attempts)
        
        # Determine gate status
        report.gate_status = self._determine_gate_status(milestone, report)
        
        # Store report
        self.gate_reports.append(report)
        
        # Cleanup old reports
        if self.config["auto_cleanup_reports"] and len(self.gate_reports) > self.config["max_report_history"]:
            self.gate_reports = self.gate_reports[-self.config["max_report_history"]:]
        
        # Publish gate completion event
        self.event_bus.publish(Event(
            id=str(uuid.uuid4()),
            type=EventType.WORKFLOW_COMPLETED,  # Reuse existing event type
            source="ci_gate_system",
            data={
                "milestone_id": milestone_id,
                "gate_status": report.gate_status.value,
                "test_results": len(all_results),
                "passed_tests": report.passed_tests,
                "failed_tests": report.failed_tests
            }
        ))
        
        self.logger.info(f"CI gate execution completed: {report.gate_status}")
        return report
    
    def _check_critical_failures(self, milestone: Milestone, results: List[TestResult]) -> List[TestResult]:
        """Check for failures in critical tests."""
        critical_test_ids = set()
        
        for suite in milestone.test_suites:
            for test in suite.get_critical_tests():
                critical_test_ids.add(test.id)
        
        critical_failures = []
        for result in results:
            if result.test_id in critical_test_ids and result.status == TestStatus.FAILED:
                critical_failures.append(result)
        
        return critical_failures
    
    async def _retry_failed_tests(self, milestone: Milestone, failed_test_ids: set) -> None:
        """Retry specific failed tests."""
        for suite in milestone.test_suites:
            failed_tests = [test for test in suite.tests if test.id in failed_test_ids]
            
            for test in failed_tests:
                # Reset test state
                test.status = TestStatus.PENDING
                test.retry_attempts += 1
                
                # Re-execute
                await self.test_executor.execute_test(test)
    
    def _generate_gate_report(
        self, 
        milestone_id: str, 
        results: List[TestResult], 
        execution_time: float,
        retry_attempts: int
    ) -> GateReport:
        """Generate comprehensive gate report."""
        
        passed_tests = len([r for r in results if r.status == TestStatus.PASSED])
        failed_tests = len([r for r in results if r.status == TestStatus.FAILED])
        
        return GateReport(
            milestone_id=milestone_id,
            gate_status=GateStatus.OPEN,  # Will be determined later
            test_results=results,
            total_tests=len(results),
            passed_tests=passed_tests,
            failed_tests=failed_tests,
            execution_time=execution_time,
            retry_attempts=retry_attempts
        )
    
    def _determine_gate_status(self, milestone: Milestone, report: GateReport) -> GateStatus:
        """Determine the final gate status based on test results."""
        
        # Check critical test failures
        critical_failures = self._check_critical_failures(milestone, report.test_results)
        
        if critical_failures:
            if report.retry_attempts >= milestone.max_retries:
                return GateStatus.ESCALATED
            else:
                return GateStatus.BLOCKED
        
        # Check overall pass rate
        if report.failed_tests == 0:
            return GateStatus.OPEN
        
        # Check if non-critical failures are acceptable
        pass_rate = report.passed_tests / max(1, report.total_tests)
        if pass_rate >= 0.95:  # 95% pass rate threshold
            return GateStatus.OPEN
        else:
            return GateStatus.BLOCKED
    
    def get_milestone_status(self, milestone_id: str) -> Optional[GateReport]:
        """Get the latest gate report for a milestone."""
        milestone_reports = [r for r in self.gate_reports if r.milestone_id == milestone_id]
        return milestone_reports[-1] if milestone_reports else None
    
    def list_blocked_milestones(self) -> List[str]:
        """List milestones that are currently blocked."""
        blocked = []
        
        for milestone_id in self.milestones.keys():
            latest_report = self.get_milestone_status(milestone_id)
            if latest_report and latest_report.gate_status in [GateStatus.BLOCKED, GateStatus.ESCALATED]:
                blocked.append(milestone_id)
        
        return blocked
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get system-wide metrics."""
        total_reports = len(self.gate_reports)
        
        if total_reports == 0:
            return {"total_reports": 0}
        
        recent_reports = self.gate_reports[-10:]  # Last 10 reports
        
        avg_execution_time = sum(r.execution_time for r in recent_reports) / len(recent_reports)
        avg_pass_rate = sum(r.passed_tests / max(1, r.total_tests) for r in recent_reports) / len(recent_reports)
        
        status_counts = {}
        for status in GateStatus:
            status_counts[status.value] = len([r for r in recent_reports if r.gate_status == status])
        
        return {
            "total_reports": total_reports,
            "avg_execution_time": avg_execution_time,
            "avg_pass_rate": avg_pass_rate,
            "status_distribution": status_counts,
            "active_milestones": len(self.milestones),
            "blocked_milestones": len(self.list_blocked_milestones())
        }


# Factory function
def create_ci_gate_system(event_bus: Optional[EventBus] = None) -> CIGateSystem:
    """Create a new CI gate system."""
    return CIGateSystem(event_bus)


# Example usage
async def example_ci_gates():
    """Example of CI gates usage."""
    
    ci_system = create_ci_gate_system()
    
    # Create a milestone with test suites
    milestone = Milestone(
        id="feature_v1",
        name="Feature Version 1.0",
        description="Core feature implementation",
        max_retries=2,
        auto_advance=True
    )
    
    # Add unit test suite
    unit_suite = TestSuite(
        id="unit_tests",
        name="Unit Tests",
        parallel_execution=True,
        fail_fast=False
    )
    
    unit_suite.add_test(TestCase(
        id="test_providers",
        name="Provider Registry Tests",
        test_type=TestType.UNIT,
        command="python -m pytest tests/test_providers.py -v",
        critical=True,
        timeout=timedelta(minutes=2)
    ))
    
    unit_suite.add_test(TestCase(
        id="test_orchestrator",
        name="Orchestrator Tests",
        test_type=TestType.UNIT,
        command="python -m pytest tests/test_orchestrator.py -v",
        critical=True,
        timeout=timedelta(minutes=3)
    ))
    
    milestone.add_test_suite(unit_suite)
    
    # Add integration test suite
    integration_suite = TestSuite(
        id="integration_tests",
        name="Integration Tests",
        parallel_execution=False,
        fail_fast=True
    )
    
    integration_suite.add_test(TestCase(
        id="test_end_to_end",
        name="End-to-End Workflow Test",
        test_type=TestType.INTEGRATION,
        command="python test_enhanced_features.py",
        dependencies=["test_providers", "test_orchestrator"],
        critical=True,
        timeout=timedelta(minutes=5)
    ))
    
    milestone.add_test_suite(integration_suite)
    
    # Register milestone
    ci_system.register_milestone(milestone)
    
    # Execute milestone tests
    try:
        report = await ci_system.execute_milestone_tests("feature_v1")
        
        print(f"CI Gate Report:")
        print(f"  Status: {report.gate_status}")
        print(f"  Tests: {report.passed_tests}/{report.total_tests} passed")
        print(f"  Execution time: {report.execution_time:.2f}s")
        print(f"  Retry attempts: {report.retry_attempts}")
        
        if report.gate_status == GateStatus.OPEN:
            print("✅ Milestone ready for advancement")
        else:
            print("❌ Milestone blocked - manual review required")
        
        # Show system metrics
        metrics = ci_system.get_system_metrics()
        print(f"\nSystem Metrics:")
        print(f"  Average pass rate: {metrics['avg_pass_rate']:.1%}")
        print(f"  Blocked milestones: {metrics['blocked_milestones']}")
        
    except Exception as e:
        print(f"CI execution failed: {e}")


if __name__ == "__main__":
    asyncio.run(example_ci_gates())