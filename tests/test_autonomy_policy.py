#!/usr/bin/env python3
"""
Test script for autonomy policy
Validates that the policy and scoring functions work correctly
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aican.policies.autonomy_policy import (
    CONFIG,
    compute_autonomy_score,
    compute_path_risk,
    is_safe_for_automerge,
    meets_thresholds,
    paths_allowed_for_automerge,
)


def test_paths_allowed():
    """Test path whitelist/blacklist logic"""
    print("Testing paths_allowed_for_automerge...")
    
    # Should allow docs
    assert paths_allowed_for_automerge(["docs/README.md"])
    print("  ✓ Allows docs/")
    
    # Should allow tests
    assert paths_allowed_for_automerge(["tests/test_feature.py"])
    print("  ✓ Allows tests/")
    
    # Should reject .github/
    assert not paths_allowed_for_automerge([".github/workflows/test.yml"])
    print("  ✓ Rejects .github/")
    
    # Should reject secrets/
    assert not paths_allowed_for_automerge(["secrets/api_key.txt"])
    print("  ✓ Rejects secrets/")
    
    # Should reject mixed (one forbidden)
    assert not paths_allowed_for_automerge(["docs/README.md", ".github/workflows/test.yml"])
    print("  ✓ Rejects mixed with forbidden")


def test_thresholds():
    """Test threshold checks"""
    print("\nTesting meets_thresholds...")
    
    # Should pass with high confidence and low lines
    assert meets_thresholds({"confidence": 0.99, "lines_changed": 50})
    print("  ✓ Passes high confidence, low lines")
    
    # Should fail with low confidence
    assert not meets_thresholds({"confidence": 0.80, "lines_changed": 50})
    print("  ✓ Fails low confidence")
    
    # Should fail with too many lines
    assert not meets_thresholds({"confidence": 0.99, "lines_changed": 500})
    print("  ✓ Fails too many lines")


def test_scoring():
    """Test autonomy score computation"""
    print("\nTesting compute_autonomy_score...")
    
    # High confidence, few lines, safe paths, green checks
    score1 = compute_autonomy_score(
        ["docs/README.md"], {"confidence": 0.99, "lines_changed": 20}, 1.0
    )
    print(f"  Score (high quality): {score1:.3f}")
    assert score1 >= 0.90
    
    # Medium confidence, medium lines
    score2 = compute_autonomy_score(
        ["docs/README.md"], {"confidence": 0.85, "lines_changed": 100}, 1.0
    )
    print(f"  Score (medium quality): {score2:.3f}")
    assert score2 < score1
    
    # Low confidence
    score3 = compute_autonomy_score(
        ["docs/README.md"], {"confidence": 0.50, "lines_changed": 20}, 1.0
    )
    print(f"  Score (low quality): {score3:.3f}")
    assert score3 < score2


def test_safe_for_automerge():
    """Test overall safety check"""
    print("\nTesting is_safe_for_automerge...")
    
    # Should be safe: docs, high confidence, few lines
    assert is_safe_for_automerge(
        ["docs/README.md"], {"confidence": 0.99, "lines_changed": 20}, 1.0
    )
    print("  ✓ Safe: docs, high confidence, few lines")
    
    # Should be unsafe: forbidden path
    assert not is_safe_for_automerge(
        [".github/workflows/test.yml"], {"confidence": 0.99, "lines_changed": 20}, 1.0
    )
    print("  ✓ Unsafe: forbidden path")
    
    # Should be unsafe: low confidence
    assert not is_safe_for_automerge(
        ["docs/README.md"], {"confidence": 0.80, "lines_changed": 20}, 1.0
    )
    print("  ✓ Unsafe: low confidence")
    
    # Should be unsafe: too many lines
    assert not is_safe_for_automerge(
        ["docs/README.md"], {"confidence": 0.99, "lines_changed": 500}, 1.0
    )
    print("  ✓ Unsafe: too many lines")
    
    # Fallback mode: small change without metadata
    assert is_safe_for_automerge(["docs/README.md"], {"lines_changed": 10}, 1.0)
    print("  ✓ Safe: fallback mode, small change")


def test_config_loading():
    """Test config is loaded"""
    print("\nTesting config loading...")
    assert CONFIG is not None
    assert "whitelist_prefixes" in CONFIG
    assert "auto_approve_threshold" in CONFIG
    print(f"  ✓ Config loaded with {len(CONFIG['whitelist_prefixes'])} whitelist prefixes")
    print(f"  ✓ Auto-approve threshold: {CONFIG['auto_approve_threshold']}")


def main():
    print("=" * 60)
    print("Autonomy Policy Test Suite")
    print("=" * 60)
    
    try:
        test_config_loading()
        test_paths_allowed()
        test_thresholds()
        test_scoring()
        test_safe_for_automerge()
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        return 0
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
