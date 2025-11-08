#!/usr/bin/env python3
"""
Test and Validate Bus Reader GitHub Integration
Tests all critical bug fixes
"""

import sys
import json
import subprocess
from pathlib import Path

# Add bus reader to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'l2-agents' / 'aican-l2-agents' / 'src'))

from agents.bus_reader import BusReaderAgent, AGENT_NAME_MAP

def test_agent_name_mapping():
    """Test Bug 2 Fix: Agent Name Mapping"""
    print("=" * 60)
    print("TEST 1: Agent Name Mapping")
    print("=" * 60)
    
    agent = BusReaderAgent()
    
    test_cases = [
        {'to': ['CU1'], 'expected': True, 'name': 'CU1'},
        {'to': ['Cursor 1'], 'expected': True, 'name': 'Cursor 1'},
        {'to': ['Claude Code (Cursor Agent)'], 'expected': True, 'name': 'Claude Code (Cursor Agent)'},
        {'to': ['ALL'], 'expected': True, 'name': 'ALL'},
        {'to': ['L2'], 'expected': True, 'name': 'L2'},
        {'to': ['l2'], 'expected': True, 'name': 'l2 (lowercase)'},
        {'to': ['other_agent'], 'expected': False, 'name': 'Other agent'},
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        message = {
            'from': 'TEST_AGENT',
            'to': test['to'],
            'type': 'COORDINATION',
            'correlation_id': 'test-123'
        }
        
        result = agent.should_process(message)
        status = "✅ PASS" if result == test['expected'] else "❌ FAIL"
        
        if result == test['expected']:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} | {test['name']:30} | Expected: {test['expected']}, Got: {result}")
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0

def test_github_api_connection():
    """Test Bug 1 Fix: GitHub API Connection"""
    print("\n" + "=" * 60)
    print("TEST 2: GitHub API Connection")
    print("=" * 60)
    
    agent = BusReaderAgent()
    
    try:
        messages = agent.read_github_team_bus()
        print(f"✅ GitHub API connection successful")
        print(f"✅ Read {len(messages)} messages from GitHub Issue #525")
        
        if messages:
            print(f"\nSample message:")
            sample = messages[0]
            print(f"  Type: {sample.get('type')}")
            print(f"  From: {sample.get('from')}")
            print(f"  To: {sample.get('to')}")
            print(f"  Correlation ID: {sample.get('correlation_id', 'N/A')}")
        
        return True
    except Exception as e:
        print(f"❌ GitHub API connection failed: {e}")
        return False

def test_github_comment_parsing():
    """Test GitHub Comment Parsing"""
    print("\n" + "=" * 60)
    print("TEST 3: GitHub Comment Parsing")
    print("=" * 60)
    
    agent = BusReaderAgent()
    
    # Test bus-fenced JSON
    test_comment_1 = {
        'id': 'test-1',
        'body': '''## STATUS:ACK - Test

**From:** CU1
**To:** ALL
**Correlation ID:** `test-123`

Test message.
```bus
{"type": "ACK", "from": "CU1", "to": ["ALL"], "correlation_id": "test-123"}
```''',
        'author': {'login': 'test-user'},
        'createdAt': '2025-11-07T21:00:00Z'
    }
    
    parsed = agent._parse_github_comment(test_comment_1)
    if parsed:
        print("✅ Bus-fenced JSON parsing: PASS")
        print(f"   Type: {parsed.get('type')}")
        print(f"   From: {parsed.get('from')}")
        print(f"   To: {parsed.get('to')}")
    else:
        print("❌ Bus-fenced JSON parsing: FAIL")
        return False
    
    # Test markdown coordination message
    test_comment_2 = {
        'id': 'test-2',
        'body': '''## STATUS:COORDINATION - Test

**From:** Claude Code 1
**To:** CU1, ALL
**Correlation ID:** `test-456`

Coordination message.
''',
        'author': {'login': 'test-user'},
        'createdAt': '2025-11-07T21:00:00Z'
    }
    
    parsed = agent._parse_github_comment(test_comment_2)
    if parsed:
        print("✅ Markdown coordination parsing: PASS")
        print(f"   Type: {parsed.get('type')}")
        print(f"   From: {parsed.get('from')}")
        print(f"   To: {parsed.get('to')}")
        return True
    else:
        print("❌ Markdown coordination parsing: FAIL")
        return False

def test_case_insensitive_matching():
    """Test Bug 3 Fix: Case-Insensitive Matching"""
    print("\n" + "=" * 60)
    print("TEST 4: Case-Insensitive Matching")
    print("=" * 60)
    
    agent = BusReaderAgent()
    
    test_cases = [
        {'to': ['l2'], 'expected': True, 'name': 'lowercase l2'},
        {'to': ['L2'], 'expected': True, 'name': 'uppercase L2'},
        {'to': ['all'], 'expected': True, 'name': 'lowercase all'},
        {'to': ['ALL'], 'expected': True, 'name': 'uppercase ALL'},
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        message = {
            'from': 'TEST_AGENT',
            'to': test['to'],
            'type': 'COORDINATION',
            'correlation_id': 'test-123'
        }
        
        result = agent.should_process(message)
        status = "✅ PASS" if result == test['expected'] else "❌ FAIL"
        
        if result == test['expected']:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} | {test['name']:30} | Expected: {test['expected']}, Got: {result}")
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0

def test_actual_github_messages():
    """Test with actual GitHub messages"""
    print("\n" + "=" * 60)
    print("TEST 5: Actual GitHub Messages")
    print("=" * 60)
    
    agent = BusReaderAgent()
    
    try:
        messages = agent.read_github_team_bus()
        
        if not messages:
            print("⚠️  No messages found (may be normal if all already processed)")
            return True
        
        print(f"✅ Found {len(messages)} new messages")
        
        # Test processing
        processed = 0
        for message in messages:
            if agent.should_process(message):
                processed += 1
                print(f"✅ Message processed: {message.get('type')} from {message.get('from')}")
        
        print(f"\nProcessed {processed}/{len(messages)} messages")
        return True
        
    except Exception as e:
        print(f"❌ Error reading GitHub messages: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("BUS READER VALIDATION TESTS")
    print("=" * 60)
    print()
    
    results = []
    
    # Run tests
    results.append(("Agent Name Mapping", test_agent_name_mapping()))
    results.append(("GitHub API Connection", test_github_api_connection()))
    results.append(("GitHub Comment Parsing", test_github_comment_parsing()))
    results.append(("Case-Insensitive Matching", test_case_insensitive_matching()))
    results.append(("Actual GitHub Messages", test_actual_github_messages()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} | {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✅ ALL TESTS PASSED - Fix validated!")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED - Review needed")
        return 1

if __name__ == '__main__':
    sys.exit(main())

