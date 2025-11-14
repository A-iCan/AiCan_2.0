#!/usr/bin/env python3
"""
Comprehensive test suite for Email Agent
Tests all functionality including analysis, research, and workflow integration
"""

import pytest
import asyncio
import json
from datetime import datetime
from typing import Dict, Any

# Import the Email Agent and related components
from aican.agents.email_agent import EmailAgent, EmailTaskType, EmailAnalysisResult
from aican.agents.registry import create_agent
from aican.state.models import AiCanAgentState


class TestEmailAgent:
    """Test suite for Email Agent functionality"""
    
    @pytest.fixture
    async def email_agent(self):
        """Create and initialize Email Agent for testing"""
        agent = EmailAgent()
        await agent.initialize()
        return agent
    
    @pytest.fixture
    def sample_email_data(self):
        """Sample email data for testing"""
        return {
            "id": "test_email_001",
            "subject": "Urgent: Project deadline approaching",
            "sender": "manager@company.com",
            "content": "Hi team, we need to review the project status as the deadline is approaching this Friday. Please prepare your reports.",
            "recipients": ["team@company.com"],
            "timestamp": datetime.now().isoformat(),
            "attachments": [{"name": "report.pdf", "size": 1024}]
        }
    
    @pytest.fixture
    def sample_state(self, sample_email_data):
        """Sample AiCan state for testing"""
        return AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.ANALYZE_EMAIL.value,
                "email_data": sample_email_data,
                "description": "Analyze incoming email for priority and action requirements"
            }]
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, email_agent):
        """Test Email Agent initialization"""
        assert email_agent.agent_id == "email_agent"
        assert email_agent.is_active
        assert email_agent.email_engine is not None
        
        # Test capabilities
        capabilities = email_agent.capabilities
        assert "email_analysis" in capabilities
        assert "content_research" in capabilities
        assert "response_generation" in capabilities
        assert capabilities["email_analysis"] > 0.9  # High capability score
    
    @pytest.mark.asyncio
    async def test_email_analysis(self, email_agent, sample_state):
        """Test basic email analysis functionality"""
        result = await email_agent.execute(sample_state)
        
        assert result["success"] is True
        assert "artifact" in result
        assert "analysis" in result
        assert "confidence" in result
        
        # Verify analysis content
        analysis = result["analysis"]
        assert "category" in analysis
        assert "priority" in analysis
        assert "sentiment" in analysis
        assert "key_topics" in analysis
        assert "action_required" in analysis
        assert "confidence_score" in analysis
        
        # Verify artifact structure
        artifact = result["artifact"]
        assert artifact.type.value == "analysis"
        assert artifact.created_by == "email_agent"
        assert "email_analysis" in artifact.content
    
    @pytest.mark.asyncio
    async def test_email_categorization(self, email_agent):
        """Test email categorization logic"""
        # Test professional email
        professional_email = {
            "subject": "Meeting scheduled for tomorrow",
            "sender": "colleague@company.com",
            "content": "We have a project meeting scheduled for tomorrow at 2 PM."
        }
        
        analysis = await email_agent._perform_deep_analysis(
            professional_email["subject"],
            professional_email["sender"],
            professional_email["content"]
        )
        
        assert analysis.category.value == "professional"
        assert analysis.priority.value in ["medium", "high"]
        assert analysis.action_required is True
        
        # Test marketing email
        marketing_email = {
            "subject": "Special offer - 50% discount!",
            "sender": "noreply@marketing.com",
            "content": "Don't miss our special sale. Click here to unsubscribe."
        }
        
        analysis = await email_agent._perform_deep_analysis(
            marketing_email["subject"],
            marketing_email["sender"],
            marketing_email["content"]
        )
        
        assert analysis.category.value == "marketing"
        assert analysis.priority.value == "low"
    
    @pytest.mark.asyncio
    async def test_priority_assessment(self, email_agent):
        """Test email priority assessment"""
        # Critical priority email
        critical_email = {
            "subject": "URGENT: Server down - immediate action required",
            "content": "The production server is down and needs immediate attention.",
            "sender": "admin@company.com"
        }
        
        analysis = await email_agent._perform_deep_analysis(
            critical_email["subject"],
            critical_email["sender"],
            critical_email["content"]
        )
        
        assert analysis.priority.value == "critical"
        assert analysis.action_required is True
        
        # Low priority email
        low_priority_email = {
            "subject": "FYI: Newsletter update",
            "content": "Here's our weekly newsletter with updates.",
            "sender": "newsletter@company.com"
        }
        
        analysis = await email_agent._perform_deep_analysis(
            low_priority_email["subject"],
            low_priority_email["sender"],
            low_priority_email["content"]
        )
        
        assert analysis.priority.value == "low"
    
    @pytest.mark.asyncio
    async def test_sender_research(self, email_agent):
        """Test sender research functionality"""
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.RESEARCH_SENDER.value,
                "sender": "test@example.com",
                "description": "Research sender background and reputation"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        assert "research_data" in result
        assert "artifact" in result
        
        research_data = result["research_data"]
        assert "sender" in research_data
        assert "domain_analysis" in research_data
        assert "reputation_check" in research_data
        assert "interaction_history" in research_data
        
        # Verify artifact
        artifact = result["artifact"]
        assert artifact.type.value == "research"
    
    @pytest.mark.asyncio
    async def test_response_generation(self, email_agent, sample_email_data):
        """Test email response generation"""
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.GENERATE_RESPONSE.value,
                "email_data": sample_email_data,
                "response_type": "professional",
                "description": "Generate professional response to email"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        assert "response" in result
        assert "artifact" in result
        
        # Verify response
        response = result["response"]
        assert isinstance(response, str)
        assert len(response) > 10  # Basic length check
        
        # Verify artifact
        artifact = result["artifact"]
        assert artifact.type.value == "draft"
        assert "response_text" in artifact.content
        assert "subject" in artifact.content
    
    @pytest.mark.asyncio
    async def test_batch_categorization(self, email_agent):
        """Test batch email categorization"""
        batch_emails = [
            {
                "id": "email_1",
                "subject": "Meeting request",
                "sender": "colleague@company.com",
                "content": "Can we schedule a meeting for next week?"
            },
            {
                "id": "email_2", 
                "subject": "Special offer just for you!",
                "sender": "noreply@deals.com",
                "content": "Limited time offer - click now!"
            },
            {
                "id": "email_3",
                "subject": "Security alert",
                "sender": "security@company.com",
                "content": "Please verify your account immediately."
            }
        ]
        
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.CATEGORIZE_BATCH.value,
                "emails": batch_emails,
                "description": "Categorize batch of emails"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        assert "categorized_emails" in result
        assert "artifact" in result
        
        categorized = result["categorized_emails"]
        assert len(categorized) == 3
        
        # Verify each email was categorized
        for item in categorized:
            assert "email_id" in item
            assert "category" in item
            assert "priority" in item
            assert "confidence" in item
    
    @pytest.mark.asyncio
    async def test_security_scan(self, email_agent):
        """Test email security scanning"""
        suspicious_email = {
            "id": "suspicious_001",
            "subject": "Urgent: Verify your account now!",
            "sender": "phishing@suspicious.com",
            "content": "Click here immediately to verify your account: http://bit.ly/suspicious-link",
            "attachments": [{"name": "update.exe", "size": 2048}]
        }
        
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.SECURITY_SCAN.value,
                "email_data": suspicious_email,
                "description": "Perform security scan on suspicious email"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        assert "risk_score" in result
        assert "scan_results" in result
        assert "artifact" in result
        
        # Verify risk assessment
        risk_score = result["risk_score"]
        assert isinstance(risk_score, float)
        assert 0 <= risk_score <= 1
        
        # Should detect high risk due to suspicious content
        assert risk_score > 0.5  # Suspicious email should have high risk
        
        # Verify scan results
        scan_results = result["scan_results"]
        assert "phishing_check" in scan_results
        assert "malware_scan" in scan_results
        assert "link_analysis" in scan_results
        assert "attachment_scan" in scan_results
    
    @pytest.mark.asyncio
    async def test_workflow_processing(self, email_agent, sample_email_data):
        """Test email workflow processing"""
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.PROCESS_WORKFLOW.value,
                "workflow_type": "task_creation",
                "email_data": sample_email_data,
                "description": "Process task creation workflow from email"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        assert "workflow_result" in result
        assert "artifact" in result
        
        workflow_result = result["workflow_result"]
        assert "workflow_type" in workflow_result
        assert workflow_result["workflow_type"] == "task_creation"
        
        # Verify artifact
        artifact = result["artifact"]
        assert artifact.type.value == "workflow"
    
    @pytest.mark.asyncio
    async def test_thread_analysis(self, email_agent):
        """Test email thread analysis"""
        thread_emails = [
            {
                "id": "thread_1",
                "subject": "Project discussion",
                "sender": "alice@company.com",
                "content": "Let's discuss the project timeline.",
                "timestamp": "2024-01-01T10:00:00Z",
                "recipients": ["bob@company.com"]
            },
            {
                "id": "thread_2",
                "subject": "Re: Project discussion",
                "sender": "bob@company.com",
                "content": "I think we should extend the deadline.",
                "timestamp": "2024-01-01T11:00:00Z",
                "recipients": ["alice@company.com"]
            },
            {
                "id": "thread_3",
                "subject": "Re: Project discussion",
                "sender": "alice@company.com",
                "content": "Agreed. I'll update the timeline.",
                "timestamp": "2024-01-01T12:00:00Z",
                "recipients": ["bob@company.com"]
            }
        ]
        
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.THREAD_ANALYSIS.value,
                "thread_emails": thread_emails,
                "thread_id": "project_discussion_thread",
                "description": "Analyze email thread patterns"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        assert "thread_analysis" in result
        assert "artifact" in result
        
        thread_analysis = result["thread_analysis"]
        assert "thread_length" in thread_analysis
        assert "participants" in thread_analysis
        assert "timeline" in thread_analysis
        assert "topic_evolution" in thread_analysis
        assert "sentiment_flow" in thread_analysis
        
        # Verify analysis accuracy
        assert thread_analysis["thread_length"] == 3
        assert len(thread_analysis["participants"]) == 2
        assert "alice@company.com" in thread_analysis["participants"]
        assert "bob@company.com" in thread_analysis["participants"]
    
    def test_sentiment_analysis(self, email_agent):
        """Test sentiment analysis functionality"""
        # Positive sentiment
        positive_content = "Thank you so much for your excellent work on this project. I really appreciate your help."
        sentiment = email_agent._analyze_sentiment(positive_content)
        assert sentiment == "positive"
        
        # Negative sentiment
        negative_content = "I'm very disappointed with the poor quality of this work. This is a serious problem."
        sentiment = email_agent._analyze_sentiment(negative_content)
        assert sentiment == "negative"
        
        # Neutral sentiment
        neutral_content = "Please find the attached report for your review."
        sentiment = email_agent._analyze_sentiment(neutral_content)
        assert sentiment == "neutral"
    
    def test_topic_extraction(self, email_agent):
        """Test topic extraction from email content"""
        content = "We need to schedule a project meeting to discuss the budget and upcoming deadline."
        topics = email_agent._extract_key_topics(content)
        
        assert isinstance(topics, list)
        assert "meeting" in topics
        assert "project" in topics
        assert "deadline" in topics
    
    def test_action_detection(self, email_agent):
        """Test action requirement detection"""
        # Action required content
        action_content = "Please review this document and send me your feedback by Friday."
        action_required = email_agent._detect_action_required(action_content)
        assert action_required is True
        
        # No action required content
        no_action_content = "Here is the report you requested. No further action needed."
        action_required = email_agent._detect_action_required(no_action_content)
        assert action_required is False
    
    def test_risk_assessment(self, email_agent):
        """Test security risk assessment"""
        # High risk content
        high_risk_content = "Verify your account immediately by clicking here: http://suspicious.com/verify"
        risk_level = email_agent._assess_risk_level("unknown@suspicious.com", high_risk_content)
        assert risk_level == "high"
        
        # Low risk content
        low_risk_content = "Here is the weekly report as requested."
        risk_level = email_agent._assess_risk_level("colleague@company.com", low_risk_content)
        assert risk_level == "low"
    
    @pytest.mark.asyncio
    async def test_agent_registry_integration(self):
        """Test that Email Agent can be created via registry"""
        agent = create_agent("email")
        assert isinstance(agent, EmailAgent)
        assert agent.agent_id == "email_agent"
    
    def test_confidence_scoring(self, email_agent):
        """Test confidence score calculation"""
        from aican.email_maintenance_engine import EmailCategory, Priority
        
        # High confidence scenario
        confidence = email_agent._calculate_confidence_score(
            EmailCategory.MARKETING, 
            Priority.LOW, 
            "positive"
        )
        assert 0.8 <= confidence <= 0.95
        
        # Lower confidence scenario
        confidence = email_agent._calculate_confidence_score(
            EmailCategory.PERSONAL, 
            Priority.MEDIUM, 
            "neutral"
        )
        assert 0.7 <= confidence <= 0.9


class TestEmailAgentIntegration:
    """Integration tests for Email Agent with other system components"""
    
    @pytest.mark.asyncio
    async def test_workflow_integration(self):
        """Test Email Agent integration with workflow system"""
        email_agent = EmailAgent()
        await email_agent.initialize()
        
        # Simulate workflow trigger from email
        sample_email = {
            "id": "workflow_test",
            "subject": "Approval needed for budget increase",
            "sender": "finance@company.com",
            "content": "Please approve the budget increase for Q2. Urgent response needed.",
            "priority": "high"
        }
        
        state = AiCanAgentState(
            tasks=[{
                "type": EmailTaskType.PROCESS_WORKFLOW.value,
                "workflow_type": "approval_request",
                "email_data": sample_email,
                "description": "Process approval workflow"
            }]
        )
        
        result = await email_agent.execute(state)
        
        assert result["success"] is True
        workflow_result = result["workflow_result"]
        assert workflow_result["workflow_type"] == "approval_request"
        assert "status" in workflow_result
        assert "approver" in workflow_result
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test Email Agent error handling"""
        email_agent = EmailAgent()
        # Don't initialize to test error handling
        
        # Test with invalid state
        invalid_state = AiCanAgentState(tasks=[{"invalid": "data"}])
        
        result = await email_agent.execute(invalid_state)
        
        # Should handle gracefully and return error
        assert "success" in result
        assert "error" in result or result["success"] is True  # Graceful degradation


if __name__ == "__main__":
    """Run tests directly"""
    pytest.main([__file__, "-v"])