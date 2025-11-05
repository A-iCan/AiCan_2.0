#!/usr/bin/env python3
"""
Test that the quota manager has the new API quotas configured correctly
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def test_quota_manager_api_limits():
    """Verify API quotas are configured in QuotaManager"""
    from aican.services.quota_manager import QuotaManager
    
    qm = QuotaManager()
    
    # Check that API quotas exist
    expected_quotas = {
        'gemini_api_calls': 5000,
        'anthropic_api_calls': 5000,
        'openai_api_calls': 5000,
    }
    
    for quota_key, expected_limit in expected_quotas.items():
        if quota_key not in qm.limits:
            print(f"❌ FAIL: {quota_key} not found in quota limits")
            return False
        
        actual_limit = qm.limits[quota_key]
        if actual_limit != expected_limit:
            print(f"❌ FAIL: {quota_key} limit mismatch. Expected: {expected_limit}, Got: {actual_limit}")
            return False
        
        print(f"✅ PASS: {quota_key} = {actual_limit}")
    
    # Verify legacy quotas still exist (for backward compatibility)
    legacy_quotas = ['jules_tasks', 'gemini_deep_think', 'opus_emergency']
    for quota_key in legacy_quotas:
        if quota_key not in qm.limits:
            print(f"❌ FAIL: Legacy quota {quota_key} not found")
            return False
        print(f"✅ PASS: Legacy quota {quota_key} = {qm.limits[quota_key]}")
    
    print("\n✅ All quota manager API limits configured correctly")
    return True

def test_central_router_api_policy():
    """Verify Central Router uses API-first policy"""
    from aican.orchestration.central_router import CentralRouter
    
    router = CentralRouter()
    policy = router.policy
    
    # Check strategy_and_research uses API
    strategy_primary = policy.get('strategy_and_research', {}).get('primary', {})
    if strategy_primary.get('service') != 'gemini_api':
        print(f"❌ FAIL: strategy_and_research primary should use gemini_api, got {strategy_primary.get('service')}")
        return False
    print(f"✅ PASS: strategy_and_research uses gemini_api")
    
    # Check code_operation uses API
    code_primary = policy.get('code_operation', {}).get('primary', {})
    if code_primary.get('service') != 'anthropic_api':
        print(f"❌ FAIL: code_operation primary should use anthropic_api, got {code_primary.get('service')}")
        return False
    print(f"✅ PASS: code_operation uses anthropic_api")
    
    # Check all routes use quota_key (for tracking)
    for task_type, config in policy.items():
        if 'primary' in config:
            if 'quota_key' not in config['primary']:
                print(f"⚠️  WARNING: {task_type} primary route missing quota_key")
    
    print("\n✅ Central Router API-first policy configured correctly")
    return True

if __name__ == "__main__":
    print("=== Testing API-First Configuration ===\n")
    
    test1 = test_quota_manager_api_limits()
    print()
    test2 = test_central_router_api_policy()
    
    if test1 and test2:
        print("\n🎉 All API-first configuration tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed")
        sys.exit(1)
