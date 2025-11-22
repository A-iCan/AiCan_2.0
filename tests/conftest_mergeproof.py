"""
Pytest configuration for MergeProof SaaS tests.

Disables Flask plugin interference with FastAPI tests.
"""

import pytest


def pytest_configure(config):
    """Configure pytest to work with FastAPI (not Flask)."""
    # Register custom marker
    config.addinivalue_line(
        "markers", "fastapi: mark test as FastAPI integration test"
    )
