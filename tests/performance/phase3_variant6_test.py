import json
import asyncio
import statistics
import time
import pytest
from tests.performance.test_load_and_scalability import LoadTestExecutor
from workflows.aican_workflow_templates import template_library

@pytest.mark.performance
class TestPhase3Variant6:
    """
    Phase 3 Variant 6: Low Penetration Test
    Run all Phase 3 suites with 50% penetration. Compare to baseline 75%.
    """

    @pytest.mark.asyncio
    async def test_phase3_variant6_low_penetration(self, orchestrator):
        """
        Executes the Phase 3 Variant 6 performance test with 50% penetration.
        """
        load_executor = LoadTestExecutor()

        # Baseline is 75%, this variant is 50%
        penetration_percentage = 0.50
        baseline_concurrent_users = 30  # Assuming a baseline of 30 for 75%
        concurrent_users = int(baseline_concurrent_users * (penetration_percentage / 0.75))
        duration_seconds = 60  # 1 minute duration for the test run

        # Define the test operation
        async def benchmark_operation():
            # These workflows represent the "Phase 3 suites"
            phase3_workflows = [
                template_library.get_template("system_health_check"),
                template_library.get_template("data_backup"),
                template_library.get_template("log_rotation"),
            ]

            for workflow_config in phase3_workflows:
                workflow_config["workflow_id"] = f"benchmark_{time.time()}"
                await orchestrator.execute(workflow_config)

        # Run the test
        results = await load_executor.execute_constant_load_test(
            target_function=benchmark_operation,
            concurrent_users=concurrent_users,
            duration_seconds=duration_seconds
        )

        # Structure the output
        output_data = {
            "test_name": "Phase 3 Variant 6 (Low Penetration)",
            "penetration": penetration_percentage,
            "concurrent_users": concurrent_users,
            "duration_seconds": duration_seconds,
            "results": {
                "operations_per_second": results.operations_per_second,
                "average_response_time": results.average_response_time,
                "p95_response_time": results.p95_response_time,
                "p99_response_time": results.p99_response_time,
                "error_rate": results.error_rate,
                "memory_usage_mb": results.memory_usage_mb,
                "cpu_usage_percent": results.cpu_usage_percent,
            }
        }

        # Save the results to a JSON file
        with open("phase3-results-variant-50pct-penet.json", "w") as f:
            json.dump(output_data, f, indent=4)

        # Assertions to ensure the test ran correctly
        assert results.error_rate < 0.1, f"Error rate too high: {results.error_rate * 100}%"
        assert results.operations_per_second > 0, "Throughput should be greater than 0"
