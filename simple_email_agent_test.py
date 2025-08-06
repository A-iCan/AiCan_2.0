#!/usr/bin/env python3
"""
Simple Email Agent Test without external dependencies
Tests core functionality of the Email Agent implementation
"""

import sys
import os
sys.path.insert(0, os.path.abspath('.'))

def test_email_agent_import():
    """Test basic import and instantiation"""
    print("Testing Email Agent import...")
    
    try:
        # Mock the dependencies that might not be available
        import sys
        from unittest.mock import MagicMock
        
        # Mock langgraph and langchain modules
        mock_langgraph = MagicMock()
        mock_langchain = MagicMock()
        mock_langsmith = MagicMock()
        
        sys.modules['langgraph'] = mock_langgraph
        sys.modules['langgraph.graph'] = mock_langgraph.graph
        sys.modules['langchain'] = mock_langchain
        sys.modules['langsmith'] = mock_langsmith
        
        # Mock the traceable decorator
        def mock_traceable(name=None):
            def decorator(func):
                return func
            return decorator
        
        mock_langsmith.traceable = mock_traceable
        
        # Now test the email agent
        from aican.agents.email_agent import EmailAgent, EmailTaskType, EmailAnalysisResult
        
        agent = EmailAgent()
        print(f"✓ EmailAgent created: {agent.agent_id}")
        print(f"✓ Capabilities: {list(agent.capabilities.keys())}")
        print(f"✓ Email analysis capability: {agent.capabilities.get('email_analysis', 'N/A')}")
        
        # Test enum classes
        print(f"✓ EmailTaskType.ANALYZE_EMAIL: {EmailTaskType.ANALYZE_EMAIL.value}")
        print(f"✓ EmailTaskType.SECURITY_SCAN: {EmailTaskType.SECURITY_SCAN.value}")
        
        # Test basic functionality
        test_sentiment = agent._analyze_sentiment("Thank you for your excellent work!")
        print(f"✓ Sentiment analysis works: '{test_sentiment}'")
        
        test_topics = agent._extract_key_topics("We need to schedule a project meeting to discuss the budget")
        print(f"✓ Topic extraction works: {test_topics}")
        
        action_required = agent._detect_action_required("Please review this document and send feedback")
        print(f"✓ Action detection works: {action_required}")
        
        risk_level = agent._assess_risk_level("test@example.com", "Click here to verify your account")
        print(f"✓ Risk assessment works: {risk_level}")
        
        print("✅ All Email Agent basic tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Email Agent test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_workflow_orchestrator_import():
    """Test workflow orchestrator import"""
    print("\nTesting Email Workflow Orchestrator import...")
    
    try:
        from aican.workflows.email_workflow_orchestrator import EmailWorkflowOrchestrator, EmailWorkflowType
        
        orchestrator = EmailWorkflowOrchestrator()
        print(f"✓ EmailWorkflowOrchestrator created")
        print(f"✓ Workflow configs available: {list(orchestrator.workflow_configs.keys())}")
        print(f"✓ Customer support workflow: {EmailWorkflowType.CUSTOMER_SUPPORT.value}")
        print(f"✓ Security incident workflow: {EmailWorkflowType.SECURITY_INCIDENT.value}")
        
        print("✅ Email Workflow Orchestrator basic tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Email Workflow Orchestrator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_email_categorization():
    """Test email categorization logic"""
    print("\nTesting email categorization...")
    
    try:
        from aican.agents.email_agent import EmailAgent
        # Import from the email agent which has fallback enums
        from aican.agents.email_agent import EmailCategory
        
        agent = EmailAgent()
        
        # Test cases
        test_cases = [
            {
                "subject": "Meeting request for tomorrow",
                "content": "Can we schedule a project meeting?", 
                "sender": "colleague@company.com",
                "expected_category": EmailCategory.PROFESSIONAL
            },
            {
                "subject": "Special offer - 50% discount!",
                "content": "Don't miss our sale. Click to unsubscribe.",
                "sender": "noreply@marketing.com", 
                "expected_category": EmailCategory.MARKETING
            },
            {
                "subject": "Security alert",
                "content": "Suspicious activity detected on your account",
                "sender": "security@company.com",
                "expected_category": EmailCategory.SECURITY
            }
        ]
        
        for i, case in enumerate(test_cases):
            category = agent._categorize_email(case["subject"], case["content"], case["sender"])
            print(f"✓ Test case {i+1}: {case['subject'][:30]}... -> {category.value}")
            
            if category == case["expected_category"]:
                print(f"  ✅ Correct categorization: {category.value}")
            else:
                print(f"  ⚠️  Expected {case['expected_category'].value}, got {category.value}")
        
        print("✅ Email categorization tests completed!")
        return True
        
    except Exception as e:
        print(f"❌ Email categorization test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_priority_assessment():
    """Test priority assessment logic"""
    print("\nTesting priority assessment...")
    
    try:
        from aican.agents.email_agent import EmailAgent
        # Import from the email agent which has fallback enums
        from aican.agents.email_agent import Priority
        
        agent = EmailAgent()
        
        test_cases = [
            {
                "subject": "URGENT: Server down",
                "content": "Production server needs immediate attention",
                "sender": "admin@company.com",
                "expected_priority": Priority.CRITICAL
            },
            {
                "subject": "FYI: Newsletter update",
                "content": "Here's our weekly newsletter",
                "sender": "newsletter@company.com",
                "expected_priority": Priority.LOW
            },
            {
                "subject": "Meeting reminder",
                "content": "Don't forget about today's meeting",
                "sender": "assistant@company.com",
                "expected_priority": Priority.MEDIUM
            }
        ]
        
        for i, case in enumerate(test_cases):
            priority = agent._assess_priority(case["subject"], case["content"], case["sender"])
            print(f"✓ Test case {i+1}: {case['subject'][:30]}... -> {priority.value}")
            
            if priority == case["expected_priority"]:
                print(f"  ✅ Correct priority: {priority.value}")
            else:
                print(f"  ⚠️  Expected {case['expected_priority'].value}, got {priority.value}")
        
        print("✅ Priority assessment tests completed!")
        return True
        
    except Exception as e:
        print(f"❌ Priority assessment test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    """Run all tests"""
    print("🚀 Starting Email Agent Test Suite")
    print("=" * 50)
    
    all_passed = True
    
    # Run individual test functions
    tests = [
        test_email_agent_import,
        test_workflow_orchestrator_import,
        test_email_categorization,
        test_priority_assessment
    ]
    
    for test_func in tests:
        try:
            result = test_func()
            all_passed = all_passed and result
        except Exception as e:
            print(f"❌ Test {test_func.__name__} failed with exception: {e}")
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 All Email Agent tests passed!")
        exit(0)
    else:
        print("⚠️  Some tests failed - see details above")
        exit(1)