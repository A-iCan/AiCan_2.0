#!/usr/bin/env python3
"""
TAA Code Review System Test
This file tests the TAA1co automated code review workflow.
"""


def greet(name: str) -> str:
    """
    Simple greeting function to test TAA code review.

    Args:
        name: Name of the person to greet

    Returns:
        Greeting message
    """
    if not name:
        raise ValueError("Name cannot be empty")

    return f"Hello, {name}! TAA code review is active."


def calculate_quality_score(issue_count: int, critical_count: int) -> float:
    """
    Calculate code quality score based on issues found.

    Args:
        issue_count: Total number of issues
        critical_count: Number of critical issues

    Returns:
        Quality score from 0.0 to 1.0
    """
    # Base score from issue count
    if issue_count == 0:
        base_score = 1.0
    elif issue_count <= 5:
        base_score = 0.9
    elif issue_count <= 10:
        base_score = 0.8
    elif issue_count <= 20:
        base_score = 0.7
    else:
        base_score = 0.6

    # Apply penalty for critical issues
    if critical_count > 0:
        base_score -= 0.2

    return max(0.0, base_score)


if __name__ == "__main__":
    print(greet("TAA System"))

    # Test quality score calculation
    test_cases = [
        (0, 0, 1.0),
        (5, 0, 0.9),
        (10, 0, 0.8),
        (20, 0, 0.7),
        (25, 0, 0.6),
        (5, 1, 0.7),  # With critical issue
    ]

    for num_issues, num_critical, expected_score in test_cases:
        actual_score = calculate_quality_score(num_issues, num_critical)
        status = "✓" if actual_score == expected_score else "✗"
        print(
            f"{status} Issues: {num_issues}, Critical: {num_critical}, "
            f"Score: {actual_score} (expected: {expected_score})"
        )
