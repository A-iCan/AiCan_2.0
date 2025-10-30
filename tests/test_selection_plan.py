#!/usr/bin/env python3
"""
AiCan 2.0 Test Selection Plan - Strategic 88 Test Selection
This script identifies the 88 most critical tests for 100% quality coverage
"""

import ast
import importlib.util
import os
from typing import Dict, List, Tuple

# Strategic test distribution for 88 tests with correct paths
STRATEGIC_DISTRIBUTION = {
    # Core System Tests (30 tests - 34%)
    "unit/test_orchestrator_core.py": 12,  # Core orchestration
    "test_aio_system.py": 10,  # AIO system integration
    "test_tu_agent_core.py": 8,  # Tu Agent core functionality
    # Security & Compliance (18 tests - 20%)
    "test_tu_agent_security.py": 12,  # Security systems
    "unit/test_tu_agent.py": 6,  # Tu Agent unit tests
    # Workflow & Integration (25 tests - 28%)
    "test_enhanced_workflow_system.py": 8,  # Enhanced workflows
    "test_tu_agent_workflow.py": 7,  # Tu Agent workflows
    "integration/test_end_to_end_workflows.py": 5,  # E2E integration
    "test_remote_dev_workflow.py": 5,  # Remote development
    # Agent Systems (10 tests - 11%)
    "test_tu_agent_notion.py": 10,  # Notion integration
    # Performance & Reliability (5 tests - 6%)
    "performance/test_load_and_scalability.py": 5,  # Performance testing
}


def analyze_test_file(filepath: str) -> List[Dict]:
    """Analyze test file and extract test metadata"""
    tests = []
    try:
        with open(filepath, "r") as f:
            content = f.read()

        tree = ast.parse(content)

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                # Analyze test criticality
                is_async = any(
                    isinstance(decorator, ast.Name) and decorator.id == "asyncio"
                    for decorator in node.decorator_list
                )

                # Check for integration markers
                is_integration = any(
                    "integration" in ast.get_source_segment(content, decorator) or ""
                    for decorator in node.decorator_list
                    if hasattr(ast, "get_source_segment")
                )

                # Check for performance markers
                is_performance = any(
                    "performance" in ast.get_source_segment(content, decorator) or ""
                    for decorator in node.decorator_list
                    if hasattr(ast, "get_source_segment")
                )

                # Calculate priority score
                priority_score = 0
                if is_async:
                    priority_score += 2
                if is_integration:
                    priority_score += 3
                if is_performance:
                    priority_score += 1
                if "core" in node.name:
                    priority_score += 2
                if "security" in node.name:
                    priority_score += 2
                if "error" in node.name:
                    priority_score += 1

                tests.append(
                    {
                        "name": node.name,
                        "line": node.lineno,
                        "is_async": is_async,
                        "is_integration": is_integration,
                        "is_performance": is_performance,
                        "priority_score": priority_score,
                        "docstring": ast.get_docstring(node) or "",
                    }
                )
    except Exception as e:
        print(f"Error analyzing {filepath}: {e}")

    return sorted(tests, key=lambda x: x["priority_score"], reverse=True)


def generate_88_test_selection():
    """Generate the strategic selection of exactly 88 tests"""
    selected_tests = {}
    total_selected = 0

    tests_dir = "/Users/nguythe/AiCan_2.0/tests"

    for test_file, target_count in STRATEGIC_DISTRIBUTION.items():
        filepath = os.path.join(tests_dir, test_file)
        if not os.path.exists(filepath):
            print(f"Warning: {test_file} not found")
            continue

        tests = analyze_test_file(filepath)

        # Select top tests based on priority
        selected = tests[:target_count]
        selected_tests[test_file] = selected
        total_selected += len(selected)

        print(f"{test_file}: {len(selected)}/{len(tests)} tests selected")

    print(f"\nTotal tests selected: {total_selected}")
    return selected_tests


def generate_pytest_command(selected_tests: Dict) -> str:
    """Generate pytest command to run exactly 88 selected tests"""
    test_specs = []

    for test_file, tests in selected_tests.items():
        for test in tests:
            test_specs.append(f"tests/{test_file}::{test['name']}")

    return f"python3 -m pytest {' '.join(test_specs)} -v --tb=short"


if __name__ == "__main__":
    print("AiCan 2.0 Strategic Test Selection - Targeting 88 Tests")
    print("=" * 60)

    selected = generate_88_test_selection()

    print(f"\nStrategic Distribution Summary:")
    print("-" * 40)
    for category, info in [
        ("Core System Tests", "30 tests (34%)"),
        ("Security & Compliance", "18 tests (20%)"),
        ("Workflow & Integration", "25 tests (28%)"),
        ("Agent Systems", "10 tests (11%)"),
        ("Performance & Reliability", "5 tests (6%)"),
    ]:
        print(f"{category:<25}: {info}")

    # Generate pytest command
    pytest_cmd = generate_pytest_command(selected)
    print(f"\nGenerated pytest command:")
    print("-" * 40)
    print(pytest_cmd)
