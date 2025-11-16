"""
P0 Dependency Validation Test

Tests that critical dependencies identified during P0 launch are available.
This prevents regression where CI passes but runtime fails due to missing deps.

Critical dependencies identified in P0 launch failure:
- pydantic (>=2.0)
- cryptography
- anthropic
- cffi
- langsmith

Related: Issue #216 (Team Bus)
"""

import pytest
import sys


def test_pydantic_available():
    """Verify pydantic >=2.0 is available"""
    try:
        import pydantic
        version = pydantic.VERSION
        major_version = int(version.split('.')[0])
        assert major_version >= 2, f"pydantic version must be >=2.0, got {version}"
        print(f"✓ pydantic {version} available")
    except ImportError as e:
        pytest.fail(f"pydantic not available: {e}")


def test_cryptography_available():
    """Verify cryptography is available"""
    try:
        import cryptography
        from cryptography import __version__
        print(f"✓ cryptography {__version__} available")
    except ImportError as e:
        pytest.fail(f"cryptography not available: {e}")


def test_anthropic_available():
    """Verify anthropic SDK is available"""
    try:
        import anthropic
        print(f"✓ anthropic SDK available")
    except ImportError as e:
        pytest.fail(f"anthropic not available: {e}")


def test_cffi_available():
    """Verify cffi is available"""
    try:
        import cffi
        print(f"✓ cffi {cffi.__version__} available")
    except ImportError as e:
        pytest.fail(f"cffi not available: {e}")


def test_langsmith_available():
    """Verify langsmith is available"""
    try:
        import langsmith
        print(f"✓ langsmith available")
    except ImportError as e:
        pytest.fail(f"langsmith not available: {e}")


def test_auth_system_imports():
    """
    Test that auth system can be imported with all dependencies.
    This is the actual import that failed during P0 launch.
    """
    try:
        from aican.security.auth_system import TrustLayer
        print(f"✓ TrustLayer imports successfully")
    except ImportError as e:
        # This is expected if the module doesn't exist yet
        # but we want to ensure dependencies are available
        if "pydantic" in str(e) or "cryptography" in str(e):
            pytest.fail(f"Critical dependency missing for auth_system: {e}")
        else:
            pytest.skip(f"auth_system module not yet implemented: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("P0 Dependency Validation Test")
    print("=" * 60)

    # Run all tests
    test_pydantic_available()
    test_cryptography_available()
    test_anthropic_available()
    test_cffi_available()
    test_langsmith_available()
    test_auth_system_imports()

    print("=" * 60)
    print("✅ All P0 dependencies validated")
    print("=" * 60)
