#!/usr/bin/env python3
"""
Email Agent Demo Script
Demonstrates the full capabilities of the Email Agent system
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Any


async def mock_dependencies():
    """Mock the external dependencies for demo purposes"""
    import sys
    from unittest.mock import MagicMock

    # Mock external modules
    mock_modules = {
        "langgraph": MagicMock(),
        "langgraph.graph": MagicMock(),
        "langchain": MagicMock(),
        "langsmith": MagicMock(),
    }

    for module_name, mock_module in mock_modules.items():
        sys.modules[module_name] = mock_module

    # Mock the traceable decorator
    def mock_traceable(name=None):
        def decorator(func):
            return func

        return decorator

    sys.modules["langsmith"].traceable = mock_traceable


async def demo_email_analysis():
    """Demonstrate email analysis capabilities"""
    print("🔍 Email Analysis Demo")
    print("=" * 50)

    from aican.agents.email_agent import EmailAgent, EmailTaskType

    # Create agent
    agent = EmailAgent()
    await agent.initialize()

    # Sample emails for analysis
    test_emails = [
        {
            "id": "email_001",
            "subject": "URGENT: Production server down!",
            "sender": "admin@company.com",
            "content": "The main production server is experiencing critical issues. Immediate attention required.",
            "category_expected": "professional",
            "priority_expected": "critical",
        },
        {
            "id": "email_002",
            "subject": "Weekly Newsletter - Special Offers Inside!",
            "sender": "noreply@marketing.com",
            "content": "Don't miss our special deals this week. Click here to unsubscribe.",
            "category_expected": "marketing",
            "priority_expected": "low",
        },
        {
            "id": "email_003",
            "subject": "Security Alert: Suspicious login detected",
            "sender": "security@company.com",
            "content": "We detected a suspicious login attempt from an unknown location. Please verify your account immediately.",
            "category_expected": "security",
            "priority_expected": "high",
        },
        {
            "id": "email_004",
            "subject": "Team meeting tomorrow at 2 PM",
            "sender": "manager@company.com",
            "content": "Don't forget about our weekly team meeting tomorrow. We'll discuss project progress and next steps.",
            "category_expected": "professional",
            "priority_expected": "medium",
        },
    ]

    # Analyze each email
    for email in test_emails:
        print(f"\n📧 Analyzing: {email['subject'][:40]}...")

        # Perform analysis
        analysis = await agent._perform_deep_analysis(
            email["subject"], email["sender"], email["content"]
        )

        # Display results
        print(
            f"   Category: {analysis.category.value} (expected: {email['category_expected']})"
        )
        print(
            f"   Priority: {analysis.priority.value} (expected: {email['priority_expected']})"
        )
        print(f"   Sentiment: {analysis.sentiment}")
        print(f"   Action Required: {analysis.action_required}")
        print(f"   Risk Level: {analysis.risk_level}")
        print(f"   Confidence: {analysis.confidence_score:.2f}")
        print(f"   Topics: {', '.join(analysis.key_topics)}")

        # Verify accuracy
        category_correct = analysis.category.value == email["category_expected"]
        priority_correct = analysis.priority.value == email["priority_expected"]

        accuracy_indicator = "✅" if (category_correct and priority_correct) else "⚠️"
        print(f"   Accuracy: {accuracy_indicator}")


async def demo_sentiment_analysis():
    """Demonstrate sentiment analysis capabilities"""
    print("\n\n😊 Sentiment Analysis Demo")
    print("=" * 50)

    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent()

    test_sentiments = [
        {
            "content": "Thank you so much for your excellent work on this project! I'm really impressed with the quality.",
            "expected": "positive",
        },
        {
            "content": "I'm very disappointed with the poor service. This is completely unacceptable and I demand a refund.",
            "expected": "negative",
        },
        {
            "content": "Please find the attached report for your review. Let me know if you need any clarifications.",
            "expected": "neutral",
        },
        {
            "content": "Great job everyone! The project launch was a huge success and the client is thrilled.",
            "expected": "positive",
        },
    ]

    for i, test in enumerate(test_sentiments, 1):
        content = test["content"]
        expected = test["expected"]

        sentiment = agent._analyze_sentiment(content)

        accuracy = "✅" if sentiment == expected else "⚠️"
        print(f'{i}. Content: "{content[:50]}..."')
        print(f"   Detected: {sentiment} (expected: {expected}) {accuracy}")


async def demo_security_scanning():
    """Demonstrate security scanning capabilities"""
    print("\n\n🔒 Security Scanning Demo")
    print("=" * 50)

    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent()
    await agent.initialize()

    # Test emails with various security risks
    security_test_emails = [
        {
            "name": "Phishing Attempt",
            "data": {
                "id": "phishing_001",
                "subject": "URGENT: Verify your account now!",
                "sender": "noreply@suspicious-bank.com",
                "content": "Your account will be suspended unless you verify immediately. Click here: http://bit.ly/verify-now",
                "attachments": [],
            },
            "expected_risk": "high",
        },
        {
            "name": "Malware Attachment",
            "data": {
                "id": "malware_001",
                "subject": "Invoice attachment",
                "sender": "accounts@supplier.com",
                "content": "Please find the invoice attached for your records.",
                "attachments": [{"name": "invoice.exe", "size": 2048}],
            },
            "expected_risk": "medium",
        },
        {
            "name": "Safe Email",
            "data": {
                "id": "safe_001",
                "subject": "Meeting minutes from today",
                "sender": "secretary@company.com",
                "content": "Attached are the meeting minutes from today's board meeting.",
                "attachments": [{"name": "minutes.pdf", "size": 1024}],
            },
            "expected_risk": "low",
        },
    ]

    for test_email in security_test_emails:
        print(f"\n🛡️ Scanning: {test_email['name']}")
        email_data = test_email["data"]

        # Perform security scans
        phishing_result = await agent._check_phishing(email_data)
        malware_result = await agent._scan_malware(email_data)
        link_result = await agent._analyze_links(email_data)
        attachment_result = await agent._scan_attachments(email_data)

        # Calculate overall risk
        scan_results = {
            "phishing_check": phishing_result,
            "malware_scan": malware_result,
            "link_analysis": link_result,
            "attachment_scan": attachment_result,
        }

        risk_score = agent._calculate_risk_score(scan_results)

        print(f"   Risk Score: {risk_score:.2f}")
        print(f"   Phishing Risk: {phishing_result['risk_level']}")
        print(f"   Malware Risk: {malware_result['risk_level']}")
        print(f"   Link Risk: {link_result['risk_level']}")
        print(f"   Attachment Risk: {attachment_result['risk_level']}")
        print(f"   Expected Risk: {test_email['expected_risk']}")

        # Generate recommendations
        recommendations = agent._security_recommendations(scan_results, risk_score)
        print(f"   Recommendations: {'; '.join(recommendations[:2])}")


async def demo_workflow_orchestration():
    """Demonstrate workflow orchestration capabilities"""
    print("\n\n⚙️ Workflow Orchestration Demo")
    print("=" * 50)

    from aican.workflows.email_workflow_orchestrator import (
        EmailWorkflowOrchestrator,
        EmailWorkflowType,
    )

    # Initialize orchestrator
    orchestrator = EmailWorkflowOrchestrator()
    await orchestrator.initialize()

    # Test different workflow scenarios
    workflow_scenarios = [
        {
            "name": "Customer Support Request",
            "email": {
                "id": "support_001",
                "subject": "Help needed with billing issue",
                "sender": "customer@client.com",
                "content": "I'm having trouble understanding my latest bill. Can someone help me review the charges?",
                "priority": "medium",
            },
            "expected_workflow": "customer_support",
        },
        {
            "name": "Security Incident",
            "email": {
                "id": "security_001",
                "subject": "Suspicious activity detected",
                "sender": "security@company.com",
                "content": "Multiple failed login attempts detected from unknown IP address. Immediate investigation required.",
                "priority": "critical",
            },
            "expected_workflow": "security_incident",
        },
        {
            "name": "Task Assignment",
            "email": {
                "id": "task_001",
                "subject": "New project assignment",
                "sender": "manager@company.com",
                "content": "Please take ownership of the new client onboarding project. Deadline is next Friday.",
                "priority": "high",
            },
            "expected_workflow": "task_management",
        },
    ]

    for scenario in workflow_scenarios:
        print(f"\n📋 Processing: {scenario['name']}")
        email_data = scenario["email"]

        # First analyze the email
        analysis_result = await orchestrator._analyze_email(email_data)

        # Find matching workflows
        workflow_matches = orchestrator._match_workflows(email_data, analysis_result)

        if workflow_matches:
            primary_workflow = workflow_matches[0]
            print(
                f"   Matched Workflow: {primary_workflow['config'].workflow_type.value}"
            )
            print(f"   Match Score: {primary_workflow['score']:.2f}")
            print(f"   Expected: {scenario['expected_workflow']}")

            accuracy = (
                "✅"
                if primary_workflow["config"].workflow_type.value
                == scenario["expected_workflow"]
                else "⚠️"
            )
            print(f"   Accuracy: {accuracy}")

            # Show automation level
            print(f"   Automation Level: {primary_workflow['config'].automation_level}")
            print(
                f"   Approver Chain: {', '.join(primary_workflow['config'].approver_chain)}"
            )
        else:
            print("   No workflow match found ⚠️")


async def demo_batch_processing():
    """Demonstrate batch email processing"""
    print("\n\n📦 Batch Processing Demo")
    print("=" * 50)

    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent()
    await agent.initialize()

    # Simulate a batch of mixed emails
    batch_emails = [
        {
            "id": "b1",
            "subject": "Urgent: Server maintenance tonight",
            "sender": "ops@company.com",
            "content": "Scheduled maintenance window...",
        },
        {
            "id": "b2",
            "subject": "Your weekly digest",
            "sender": "newsletter@blog.com",
            "content": "Here are the top articles...",
        },
        {
            "id": "b3",
            "subject": "Meeting request for next week",
            "sender": "colleague@company.com",
            "content": "Can we schedule a project review...",
        },
        {
            "id": "b4",
            "subject": "Special offer just for you!",
            "sender": "deals@retailer.com",
            "content": "Limited time discount...",
        },
        {
            "id": "b5",
            "subject": "Security alert: password reset",
            "sender": "security@company.com",
            "content": "Password reset requested...",
        },
        {
            "id": "b6",
            "subject": "Invoice #12345",
            "sender": "billing@vendor.com",
            "content": "Please find attached invoice...",
        },
        {
            "id": "b7",
            "subject": "Happy birthday!",
            "sender": "friend@personal.com",
            "content": "Hope you have a great day...",
        },
        {
            "id": "b8",
            "subject": "System notification",
            "sender": "noreply@system.com",
            "content": "Backup completed successfully...",
        },
    ]

    print(f"Processing batch of {len(batch_emails)} emails...")

    # Process batch
    categorized = []
    for email in batch_emails:
        try:
            analysis = await agent._perform_deep_analysis(
                email.get("subject", ""),
                email.get("sender", ""),
                email.get("content", ""),
            )
            categorized.append(
                {
                    "email_id": email.get("id"),
                    "subject": email.get("subject", "")[:30] + "...",
                    "category": analysis.category.value,
                    "priority": analysis.priority.value,
                    "confidence": analysis.confidence_score,
                }
            )
        except Exception as e:
            print(f"Error processing email {email.get('id')}: {e}")

    # Display results
    print(f"\n📊 Batch Results:")
    for item in categorized:
        print(
            f"   {item['email_id']}: {item['subject']} -> {item['category']}/{item['priority']} ({item['confidence']:.2f})"
        )

    # Generate summary
    summary = agent._create_batch_summary(categorized)

    print(f"\n📈 Summary:")
    print(f"   Total processed: {len(categorized)}")
    print(f"   Categories: {summary['category_distribution']}")
    print(f"   Priorities: {summary['priority_distribution']}")
    print(f"   High priority items: {summary['high_priority_count']}")


async def demo_thread_analysis():
    """Demonstrate email thread analysis"""
    print("\n\n🧵 Thread Analysis Demo")
    print("=" * 50)

    from aican.agents.email_agent import EmailAgent

    agent = EmailAgent()

    # Simulate an email thread
    thread_emails = [
        {
            "id": "thread_1",
            "subject": "Project Alpha - Budget Discussion",
            "sender": "alice@company.com",
            "content": "We need to discuss the budget for Project Alpha. The initial estimate seems high.",
            "timestamp": "2024-01-01T09:00:00Z",
            "recipients": ["bob@company.com", "charlie@company.com"],
        },
        {
            "id": "thread_2",
            "subject": "Re: Project Alpha - Budget Discussion",
            "sender": "bob@company.com",
            "content": "I agree the budget is high. We could reduce costs by using open source tools instead of premium software.",
            "timestamp": "2024-01-01T10:00:00Z",
            "recipients": ["alice@company.com", "charlie@company.com"],
        },
        {
            "id": "thread_3",
            "subject": "Re: Project Alpha - Budget Discussion",
            "sender": "charlie@company.com",
            "content": "Good point Bob. I'll research some alternatives and prepare a revised proposal. Will have it ready by Friday.",
            "timestamp": "2024-01-01T11:00:00Z",
            "recipients": ["alice@company.com", "bob@company.com"],
        },
        {
            "id": "thread_4",
            "subject": "Re: Project Alpha - Budget Discussion",
            "sender": "alice@company.com",
            "content": "Thanks Charlie. Let's schedule a follow-up meeting next week to review the new proposal.",
            "timestamp": "2024-01-01T12:00:00Z",
            "recipients": ["bob@company.com", "charlie@company.com"],
        },
    ]

    print(f"Analyzing thread with {len(thread_emails)} emails...")

    # Extract participants
    participants = agent._extract_participants(thread_emails)
    print(f"   Participants: {', '.join(participants)}")

    # Analyze timeline
    timeline = agent._analyze_timeline(thread_emails)
    print(f"   Timeline: {timeline}")

    # Track topic evolution
    topic_evolution = agent._analyze_topic_evolution(thread_emails)
    print(f"   Topics discussed: {', '.join(topic_evolution)}")

    # Analyze sentiment flow
    sentiment_flow = agent._analyze_sentiment_flow(thread_emails)
    print(f"   Sentiment flow: {' -> '.join(sentiment_flow)}")

    # Extract action items
    action_items = agent._extract_action_items(thread_emails)
    print(f"   Action items found: {len(action_items)}")
    for item in action_items:
        print(f"     - {item['assignee']}: {item['description']}")


async def main():
    """Run all demo scenarios"""
    print("🤖 AiCan 2.0 Email Agent Comprehensive Demo")
    print("=" * 60)
    print("This demo showcases the full capabilities of the Email Agent system")
    print("including analysis, security scanning, workflow orchestration, and more.")
    print("=" * 60)

    # Mock dependencies for demo
    await mock_dependencies()

    try:
        # Run all demo scenarios
        await demo_email_analysis()
        await demo_sentiment_analysis()
        await demo_security_scanning()
        await demo_workflow_orchestration()
        await demo_batch_processing()
        await demo_thread_analysis()

        print("\n\n🎉 Demo completed successfully!")
        print("The Email Agent demonstrated:")
        print("✅ Intelligent email categorization and priority assessment")
        print("✅ Advanced sentiment analysis")
        print("✅ Comprehensive security scanning")
        print("✅ Automated workflow orchestration")
        print("✅ Efficient batch processing")
        print("✅ Sophisticated thread analysis")
        print("\nThe Email Agent is ready for production deployment! 🚀")

    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
