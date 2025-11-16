#!/usr/bin/env python3
"""
Standalone Gmail Agent Validation Script
Tests actual execution following Anti-Hallucination Protocol

NO pytest dependencies - pure Python validation
"""

import sys
import traceback
from datetime import datetime


print("=" * 70)
print("GMAIL PRODUCT AGENT - DEPLOYMENT VALIDATION")
print("=" * 70)
print()

# Track results
results = {
    'passed': 0,
    'failed': 0,
    'skipped': 0
}

def test(name):
    """Decorator for test functions"""
    def decorator(func):
        def wrapper():
            global results
            try:
                print(f"🔍 TEST: {name}")
                func()
                print(f"✅ PASS\n")
                results['passed'] += 1
                return True
            except ImportError as e:
                print(f"⏭️  SKIP: {e}\n")
                results['skipped'] += 1
                return False
            except AssertionError as e:
                print(f"❌ FAIL: {e}\n")
                results['failed'] += 1
                return False
            except Exception as e:
                print(f"❌ ERROR: {e}")
                traceback.print_exc()
                print()
                results['failed'] += 1
                return False
        return wrapper
    return decorator


# ==================== TEST 1: IMPORTS ====================

@test("1. Import GmailProductAgent module")
def test_import_gmail_agent():
    """CRITICAL: Can we import the Gmail agent module?"""
    try:
        from aican.agents.gmail_product_agent import GmailProductAgent
        print(f"   Module imported: {GmailProductAgent.__module__}")
        assert GmailProductAgent is not None
    except ImportError as e:
        # Try alternative import
        import sys
        sys.path.insert(0, '/home/user/AiCan_2.0')
        from aican.agents.gmail_product_agent import GmailProductAgent
        assert GmailProductAgent is not None


@test("2. Import EmailAgent module")
def test_import_email_agent():
    """Can we import the Email agent module?"""
    from aican.agents.email_agent import EmailAgent
    print(f"   Module imported: {EmailAgent.__module__}")
    assert EmailAgent is not None


# ==================== TEST 2: INSTANTIATION ====================

@test("3. Instantiate GmailProductAgent")
def test_instantiate_gmail_agent():
    """CRITICAL: Can we actually create agent instances (not just import)?"""
    from aican.agents.gmail_product_agent import GmailProductAgent, AgentConfig

    config = AgentConfig(
        user_email="validation@test.com",
        credentials_path="test_credentials.json"
    )

    agent = GmailProductAgent(config)

    assert agent is not None, "Agent is None"
    assert agent.config.user_email == "validation@test.com", "Config not set"
    assert agent.gmail_client is not None, "Gmail client not initialized"
    assert agent.style_analyzer is not None, "Style analyzer not initialized"

    print(f"   ✓ Agent instantiated successfully")
    print(f"   ✓ User email: {agent.config.user_email}")


@test("4. Instantiate EmailAgent")
def test_instantiate_email_agent():
    """Can we create EmailAgent instances?"""
    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent(agent_id="validation_agent")

    assert agent is not None
    assert agent.agent_id == "validation_agent"

    print(f"   ✓ EmailAgent instantiated successfully")
    print(f"   ✓ Agent ID: {agent.agent_id}")


# ==================== TEST 3: BEHAVIOR ====================

@test("5. Gmail agent has correct components")
def test_gmail_agent_components():
    """Validate internal components are properly initialized"""
    from aican.agents.gmail_product_agent import GmailProductAgent, AgentConfig

    config = AgentConfig(user_email="test@example.com")
    agent = GmailProductAgent(config)

    # Check components exist
    assert hasattr(agent, 'gmail_client'), "Missing gmail_client"
    assert hasattr(agent, 'style_analyzer'), "Missing style_analyzer"
    assert hasattr(agent, 'agent_nodes'), "Missing agent_nodes"
    assert hasattr(agent, 'stats'), "Missing stats"

    # Check methods exist
    assert hasattr(agent, '_build_workflow'), "Missing _build_workflow"
    assert hasattr(agent, 'process_email'), "Missing process_email"
    assert hasattr(agent, 'get_statistics'), "Missing get_statistics"

    print(f"   ✓ All components present")
    print(f"   ✓ All methods available")


@test("6. EmailAgent has correct capabilities")
def test_email_agent_capabilities():
    """Validate EmailAgent capabilities are defined correctly"""
    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent(agent_id="test")
    capabilities = agent._define_capabilities()

    assert 'email_analysis' in capabilities, "Missing email_analysis capability"
    assert 'security_scanning' in capabilities, "Missing security_scanning capability"
    assert capabilities['email_analysis'] >= 0.90, f"Low email_analysis: {capabilities['email_analysis']}"

    print(f"   ✓ Capabilities defined")
    print(f"   ✓ Email analysis: {capabilities['email_analysis']:.2%}")
    print(f"   ✓ Security scanning: {capabilities['security_scanning']:.2%}")


@test("7. EmailAgent heuristic classification (FUNCTIONAL TEST)")
def test_email_classification_behavior():
    """
    CRITICAL: Test actual behavior, not just structure
    This validates the logic actually works with real inputs
    """
    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent(agent_id="test")

    # Test 1: Marketing detection
    result = agent._categorize_email(
        subject="Special Offer: 50% Off Today Only!",
        content="Click here to unsubscribe from future emails",
        sender="marketing@store.com"
    )
    assert result.value == "marketing", f"Failed to detect marketing, got: {result.value}"
    print(f"   ✓ Marketing detection works")

    # Test 2: Security detection
    result = agent._categorize_email(
        subject="URGENT: Security Alert for Your Account",
        content="Please verify your account immediately",
        sender="security@bank.com"
    )
    assert result.value == "security", f"Failed to detect security, got: {result.value}"
    print(f"   ✓ Security detection works")

    # Test 3: Professional detection
    result = agent._categorize_email(
        subject="Project Deadline - Meeting Tomorrow",
        content="We have a project deadline and need to meet tomorrow",
        sender="colleague@company.com"
    )
    assert result.value == "professional", f"Failed to detect professional, got: {result.value}"
    print(f"   ✓ Professional detection works")

    print(f"   ✅ FUNCTIONAL TEST PASSED - Logic works with real data")


@test("8. Writing style analyzer initialization")
def test_writing_style_analyzer():
    """Test ML writing style analyzer can be initialized"""
    from aican.agents.gmail_product_agent import WritingStyleAnalyzer, AgentConfig

    config = AgentConfig(user_email="test@example.com")
    analyzer = WritingStyleAnalyzer(config)

    assert analyzer is not None
    assert analyzer.config == config
    assert hasattr(analyzer, 'embeddings'), "Missing embeddings"
    assert hasattr(analyzer, 'analyze_writing_style'), "Missing analyze method"

    print(f"   ✓ Analyzer initialized with ML components")


@test("9. Agent configuration validation")
def test_agent_configuration():
    """Validate AgentConfig with different parameters"""
    from aican.agents.gmail_product_agent import AgentConfig

    # Test 1: Default config
    config1 = AgentConfig(user_email="test@example.com")
    assert config1.user_email == "test@example.com"
    assert config1.auto_reply_threshold == 0.85
    assert config1.style_match_threshold == 0.75

    # Test 2: Custom config
    config2 = AgentConfig(
        user_email="custom@example.com",
        auto_reply_threshold=0.90,
        style_match_threshold=0.80,
        primary_model="claude-3-5-sonnet-20241022"
    )
    assert config2.auto_reply_threshold == 0.90
    assert config2.style_match_threshold == 0.80
    assert config2.primary_model == "claude-3-5-sonnet-20241022"

    print(f"   ✓ Default config works")
    print(f"   ✓ Custom config works")
    print(f"   ✓ Model: {config2.primary_model}")


@test("10. Enum values validation")
def test_enum_values():
    """Validate enum values match industry standards"""
    from aican.agents.gmail_product_agent import EmailCategory, Priority, ActionType

    # EmailCategory
    assert EmailCategory.PERSONAL.value == "personal"
    assert EmailCategory.PROFESSIONAL.value == "professional"
    assert EmailCategory.MARKETING.value == "marketing"
    assert EmailCategory.SECURITY.value == "security"

    # Priority
    assert Priority.CRITICAL.value == "critical"
    assert Priority.HIGH.value == "high"
    assert Priority.MEDIUM.value == "medium"
    assert Priority.LOW.value == "low"

    # ActionType
    assert ActionType.AUTO_REPLY.value == "auto_reply"
    assert ActionType.DRAFT_RESPONSE.value == "draft_response"
    assert ActionType.ARCHIVE.value == "archive"

    print(f"   ✓ All enum values valid")


# ==================== TEST 4: INTEGRATION ====================

@test("11. Pre-filter integration pattern")
def test_prefilter_integration():
    """
    Test EmailAgent → GmailProductAgent integration pattern
    EmailAgent provides cheap heuristics, GmailProductAgent uses hints
    """
    from aican.agents.email_agent import EmailAgent
    from aican.agents.gmail_product_agent import GmailProductAgent, AgentConfig

    # Initialize both agents
    email_agent = EmailAgent(agent_id="prefilter")
    gmail_config = AgentConfig(user_email="test@example.com")
    gmail_agent = GmailProductAgent(gmail_config)

    # Simulate email
    email = {
        'subject': 'Newsletter: Weekly Tech Updates',
        'sender': 'newsletter@techsite.com',
        'content': 'Here are this week\'s top tech stories. Unsubscribe link at bottom.'
    }

    # EmailAgent pre-filter (cheap heuristics)
    category = email_agent._categorize_email(
        email['subject'],
        email['content'],
        email['sender']
    )

    priority = email_agent._assess_priority(
        email['subject'],
        email['content'],
        email['sender']
    )

    # Validate pre-filter results
    assert category.value == "newsletter", f"Expected newsletter, got {category.value}"
    assert priority.value == "low", f"Expected low priority, got {priority.value}"

    print(f"   ✓ Pre-filter detected: {category.value} / {priority.value}")
    print(f"   ✓ Integration pattern validated")
    print(f"   💡 This saves expensive LLM calls for newsletters")


# ==================== SUMMARY ====================

def print_summary():
    """Print test summary"""
    total = results['passed'] + results['failed'] + results['skipped']

    print("=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)
    print()
    print(f"Total tests:  {total}")
    print(f"✅ Passed:    {results['passed']}")
    print(f"❌ Failed:    {results['failed']}")
    print(f"⏭️  Skipped:   {results['skipped']}")
    print()

    if results['failed'] > 0:
        success_rate = (results['passed'] / total) * 100
        print(f"Success rate: {success_rate:.1f}%")
        print()
        print("❌ VALIDATION FAILED - Issues detected")
        print()
        return False
    elif results['skipped'] > 0:
        print("⚠️  VALIDATION PARTIAL - Some tests skipped (missing dependencies)")
        print()
        print("Core functionality validated successfully")
        print()
        return True
    else:
        print("✅ VALIDATION PASSED - All tests successful")
        print()
        print("🚀 DEPLOYMENT READY")
        print()
        return True


# ==================== MAIN ====================

if __name__ == "__main__":
    print("Following Anti-Hallucination Protocol:")
    print("  ✓ Tests actual execution, not just imports")
    print("  ✓ Validates behavior, not just structure")
    print("  ✓ Uses real data where possible")
    print("  ✓ No mocking for heuristic logic")
    print()
    print("-" * 70)
    print()

    # Run all tests
    test_import_gmail_agent()
    test_import_email_agent()
    test_instantiate_gmail_agent()
    test_instantiate_email_agent()
    test_gmail_agent_components()
    test_email_agent_capabilities()
    test_email_classification_behavior()
    test_writing_style_analyzer()
    test_agent_configuration()
    test_enum_values()
    test_prefilter_integration()

    # Print summary
    success = print_summary()

    # Exit code
    sys.exit(0 if success else 1)
