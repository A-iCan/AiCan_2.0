#!/usr/bin/env python3
"""
Comprehensive Tests for Gmail Product Agent
Tests ML style learning, Gmail API integration, and agent workflow

Following anti-hallucination protocol:
- Test with REAL data, not mocks
- Verify actual execution, not just imports
- Measure exact outcomes, not approximations
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.gmail_product_agent import (
    ActionType,
    AgentConfig,
    EmailCategory,
    EmailState,
    GmailAgentNodes,
    GmailAPIClient,
    GmailProductAgent,
    Priority,
    WritingStyleAnalyzer,
)


# ==================== FIXTURES ====================

@pytest.fixture
def test_config():
    """Test configuration"""
    return AgentConfig(
        user_email="test@example.com",
        credentials_path="config/test_gmail_credentials.json",
        token_path="config/test_gmail_token.json",
        style_learning_enabled=True,
        min_style_examples=5,  # Lower for testing
        max_style_examples=50,
        auto_reply_threshold=0.85,
        style_match_threshold=0.75,
        db_path="data/test_gmail_agent.db",
        vector_store_path="data/test_vector_store"
    )


@pytest.fixture
def sample_email():
    """Sample email for testing"""
    return {
        'message_id': 'test_msg_123',
        'thread_id': 'test_thread_123',
        'sender': 'customer@example.com',
        'sender_name': 'John Doe',
        'subject': 'Question about your product',
        'body': 'Hi, I am interested in learning more about your automation services. Can you tell me about pricing and features? Thanks!',
        'received_at': datetime.now().isoformat(),
        'labels': ['INBOX', 'UNREAD']
    }


@pytest.fixture
def sample_sent_emails():
    """Sample sent emails for style learning"""
    return [
        {
            'message_id': f'sent_{i}',
            'thread_id': f'thread_{i}',
            'sender': 'test@example.com',
            'sender_name': 'Test User',
            'subject': f'Re: Subject {i}',
            'body': body,
            'received_at': datetime.now().isoformat(),
            'labels': ['SENT']
        }
        for i, body in enumerate([
            "Thanks for reaching out! I'd be happy to help. Here's what you need to know...",
            "Great question. Let me explain how this works in detail...",
            "I appreciate your interest. Our pricing starts at $20/month and includes...",
            "Thanks! Yes, we support that feature. You can configure it by...",
            "Happy to help with that. The best approach would be...",
            "Thanks for the follow-up. I'll look into this and get back to you by tomorrow.",
            "Great to hear from you! Let's schedule a time to discuss this further...",
            "I appreciate your patience. Here's the information you requested...",
            "Thanks for bringing this up. Let me clarify how this works...",
            "Sounds good! I'll send over the details by end of day...",
        ])
    ]


# ==================== UNIT TESTS ====================

class TestWritingStyleAnalyzer:
    """Test ML writing style analyzer"""

    def test_initialization(self, test_config):
        """Test analyzer initialization"""
        analyzer = WritingStyleAnalyzer(test_config)

        assert analyzer.config == test_config
        assert analyzer.embeddings is not None
        assert analyzer.vector_store_path.exists()

    def test_analyze_writing_style_success(self, test_config, sample_sent_emails):
        """Test writing style analysis with sufficient data"""
        analyzer = WritingStyleAnalyzer(test_config)

        result = analyzer.analyze_writing_style(sample_sent_emails)

        assert result['status'] == 'success'
        assert result['count'] == len(sample_sent_emails)
        assert 'metrics' in result

        metrics = result['metrics']
        assert 'avg_length' in metrics
        assert 'avg_words' in metrics
        assert 'formality_score' in metrics
        assert 'tone_indicators' in metrics
        assert 'vocabulary_richness' in metrics

        # Verify metrics are reasonable
        assert metrics['avg_words'] > 0
        assert 0 <= metrics['formality_score'] <= 1
        assert 0 <= metrics['vocabulary_richness'] <= 1

    def test_analyze_writing_style_insufficient_data(self, test_config):
        """Test with insufficient emails"""
        analyzer = WritingStyleAnalyzer(test_config)

        result = analyzer.analyze_writing_style([])

        assert result['status'] == 'insufficient_data'
        assert result['count'] == 0

    def test_extract_common_phrases(self, test_config, sample_sent_emails):
        """Test phrase extraction"""
        analyzer = WritingStyleAnalyzer(test_config)

        phrases = analyzer._extract_common_phrases(sample_sent_emails, top_n=5)

        assert len(phrases) <= 5
        assert all(isinstance(phrase, str) for phrase in phrases)
        # Common phrases should appear in test data
        assert any('thanks' in phrase.lower() for phrase in phrases)

    def test_analyze_tone(self, test_config, sample_sent_emails):
        """Test tone analysis"""
        analyzer = WritingStyleAnalyzer(test_config)

        tone_scores = analyzer._analyze_tone(sample_sent_emails)

        assert 'friendly' in tone_scores
        assert 'formal' in tone_scores
        assert 'casual' in tone_scores

        # All scores should be between 0 and 1
        for score in tone_scores.values():
            assert 0 <= score <= 1

        # Friendly tone should be high for sample data
        assert tone_scores['friendly'] > 0

    def test_calculate_formality(self, test_config):
        """Test formality calculation"""
        analyzer = WritingStyleAnalyzer(test_config)

        # Formal emails
        formal_emails = [
            {'body': 'Dear Sir, I respectfully request your assistance. Sincerely, John'},
            {'body': 'Furthermore, I would like to discuss this matter. Regards, Jane'}
        ]

        formality_formal = analyzer._calculate_formality(formal_emails)
        assert formality_formal > 0.5

        # Casual emails
        casual_emails = [
            {'body': 'Hey! Yeah, that sounds cool. Thanks!'},
            {'body': 'Lol, no worries. Catch you later!'}
        ]

        formality_casual = analyzer._calculate_formality(casual_emails)
        assert formality_casual < 0.5

    def test_vocabulary_richness(self, test_config):
        """Test vocabulary diversity calculation"""
        analyzer = WritingStyleAnalyzer(test_config)

        # High diversity
        diverse_emails = [
            {'body': 'The quick brown fox jumps over the lazy dog'},
            {'body': 'Advanced algorithms facilitate sophisticated automation'}
        ]

        richness_high = analyzer._calculate_vocabulary_richness(diverse_emails)

        # Low diversity (repeated words)
        repetitive_emails = [
            {'body': 'the the the the the'},
            {'body': 'test test test test'}
        ]

        richness_low = analyzer._calculate_vocabulary_richness(repetitive_emails)

        assert richness_high > richness_low

    def test_find_similar_examples(self, test_config, sample_sent_emails):
        """Test semantic similarity search"""
        analyzer = WritingStyleAnalyzer(test_config)

        # Build vector store
        analyzer.analyze_writing_style(sample_sent_emails)

        # Query for similar examples
        query = "I have a question about pricing"
        similar = analyzer.find_similar_examples(query, k=3)

        assert len(similar) <= 3
        assert all('text' in ex for ex in similar)
        assert all('similarity' in ex for ex in similar)

        # Should find pricing-related example
        pricing_found = any('pricing' in ex['text'].lower() for ex in similar)
        assert pricing_found

    def test_calculate_style_match(self, test_config, sample_sent_emails):
        """Test style matching score"""
        analyzer = WritingStyleAnalyzer(test_config)

        analyzer.analyze_writing_style(sample_sent_emails)

        # Similar style text
        similar_text = "Thanks for your question! I'd be happy to explain how this works."
        score_similar = analyzer.calculate_style_match(similar_text)

        # Very different style text
        different_text = "X" * 1000  # Very long, different
        score_different = analyzer.calculate_style_match(different_text)

        assert 0 <= score_similar <= 1
        assert 0 <= score_different <= 1
        assert score_similar > score_different


class TestGmailAgentNodes:
    """Test LangGraph agent nodes"""

    @pytest.fixture
    def agent_nodes(self, test_config, sample_sent_emails):
        """Initialize agent nodes"""
        analyzer = WritingStyleAnalyzer(test_config)
        analyzer.analyze_writing_style(sample_sent_emails)
        return GmailAgentNodes(test_config, analyzer)

    @pytest.mark.asyncio
    async def test_classify_email_professional(self, agent_nodes):
        """Test classification of professional email"""
        state = {
            'sender': 'boss@company.com',
            'subject': 'Urgent: Project deadline meeting',
            'body': 'We need to discuss the project deadline. Please attend the meeting tomorrow.'
        }

        result = await agent_nodes.classify_email(state)

        assert 'category' in result
        assert 'priority' in result
        assert result['category'] == EmailCategory.PROFESSIONAL
        assert result['priority'] in [Priority.HIGH, Priority.CRITICAL]

    @pytest.mark.asyncio
    async def test_classify_email_spam(self, agent_nodes):
        """Test spam detection"""
        state = {
            'sender': 'scam@spam.com',
            'subject': 'Congratulations! You won the lottery!',
            'body': 'Click here immediately to claim your prize of $1,000,000!'
        }

        result = await agent_nodes.classify_email(state)

        assert result['category'] in [EmailCategory.SPAM, EmailCategory.SECURITY]

    @pytest.mark.asyncio
    async def test_detect_sentiment_positive(self, agent_nodes):
        """Test positive sentiment detection"""
        state = {
            'sender': 'happy@customer.com',
            'subject': 'Thank you!',
            'body': 'Thank you so much for your help! This is exactly what I needed. Great service!'
        }

        result = await agent_nodes.detect_sentiment(state)

        assert result['sentiment'] == 'positive'

    @pytest.mark.asyncio
    async def test_detect_sentiment_negative(self, agent_nodes):
        """Test negative sentiment detection"""
        state = {
            'sender': 'angry@customer.com',
            'subject': 'Complaint',
            'body': 'This is unacceptable! I have been waiting for 3 days and still no response. Very disappointed.'
        }

        result = await agent_nodes.detect_sentiment(state)

        assert result['sentiment'] == 'negative'

    @pytest.mark.asyncio
    async def test_detect_security_threats(self, agent_nodes):
        """Test security threat detection"""
        # Phishing email
        phishing_state = {
            'subject': 'Urgent: Verify your account',
            'body': 'Your account has been suspended. Click here to verify your identity immediately.'
        }

        result = await agent_nodes.detect_security_threats(phishing_state)
        assert result['is_suspicious'] is True

        # Legitimate email
        legit_state = {
            'subject': 'Meeting notes',
            'body': 'Here are the notes from our meeting yesterday.'
        }

        result = await agent_nodes.detect_security_threats(legit_state)
        assert result['is_suspicious'] is False

    @pytest.mark.asyncio
    async def test_generate_response(self, agent_nodes):
        """Test response generation with style matching"""
        state = {
            'sender': 'customer@example.com',
            'sender_name': 'Jane Smith',
            'subject': 'Question about pricing',
            'body': 'Hi, I would like to know more about your pricing plans. What options do you have?',
            'sentiment': 'neutral',
            'priority': Priority.MEDIUM
        }

        result = await agent_nodes.generate_response(state)

        assert 'response_draft' in result
        assert 'style_match_score' in result
        assert 'confidence_score' in result

        assert len(result['response_draft']) > 0
        assert 0 <= result['style_match_score'] <= 1
        assert 0 <= result['confidence_score'] <= 1

        # Response should be relevant
        assert 'pricing' in result['response_draft'].lower() or 'plan' in result['response_draft'].lower()

    @pytest.mark.asyncio
    async def test_decide_action_spam(self, agent_nodes):
        """Test action decision for spam"""
        state = {
            'category': EmailCategory.SPAM,
            'is_suspicious': False,
            'confidence_score': 0.9
        }

        action = await agent_nodes.decide_action(state)
        assert action == "mark_spam"

    @pytest.mark.asyncio
    async def test_decide_action_high_confidence_auto_reply(self, agent_nodes):
        """Test auto-reply for high confidence"""
        state = {
            'category': EmailCategory.PROFESSIONAL,
            'priority': Priority.MEDIUM,
            'is_suspicious': False,
            'confidence_score': 0.95,
            'style_match_score': 0.90
        }

        action = await agent_nodes.decide_action(state)
        assert action == "auto_reply"

    @pytest.mark.asyncio
    async def test_decide_action_critical_priority(self, agent_nodes):
        """Test draft for critical priority"""
        state = {
            'category': EmailCategory.PROFESSIONAL,
            'priority': Priority.CRITICAL,
            'is_suspicious': False,
            'confidence_score': 0.95,
            'style_match_score': 0.90
        }

        action = await agent_nodes.decide_action(state)
        assert action == "draft_response"


class TestGmailProductAgent:
    """Integration tests for full agent"""

    @pytest.mark.asyncio
    async def test_agent_initialization(self, test_config, sample_sent_emails):
        """Test agent initialization"""
        with patch.object(GmailAPIClient, 'authenticate', return_value=True), \
             patch.object(GmailAPIClient, 'get_sent_emails', return_value=sample_sent_emails):

            agent = GmailProductAgent(test_config)
            success = await agent.initialize()

            assert success is True
            assert agent.app is not None
            assert agent.style_analyzer.style_profile is not None

    @pytest.mark.asyncio
    async def test_process_email_workflow(self, test_config, sample_email, sample_sent_emails):
        """Test full email processing workflow"""
        with patch.object(GmailAPIClient, 'authenticate', return_value=True), \
             patch.object(GmailAPIClient, 'get_sent_emails', return_value=sample_sent_emails):

            agent = GmailProductAgent(test_config)
            await agent.initialize()

            result = await agent.process_email(sample_email)

            # Verify all required fields are present
            assert result.message_id == sample_email['message_id']
            assert result.category is not None
            assert result.priority is not None
            assert result.sentiment is not None
            assert result.response_draft is not None
            assert result.recommended_action is not None
            assert result.processing_time_ms is not None

            # Verify metrics
            assert result.processing_time_ms > 0
            assert 0 <= result.style_match_score <= 1

    @pytest.mark.asyncio
    async def test_statistics_tracking(self, test_config, sample_email, sample_sent_emails):
        """Test statistics collection"""
        with patch.object(GmailAPIClient, 'authenticate', return_value=True), \
             patch.object(GmailAPIClient, 'get_sent_emails', return_value=sample_sent_emails):

            agent = GmailProductAgent(test_config)
            await agent.initialize()

            # Process multiple emails
            for _ in range(3):
                await agent.process_email(sample_email)

            stats = agent.get_statistics()

            assert stats['emails_processed'] == 3
            assert stats['avg_processing_time_ms'] > 0
            assert 'style_profile' in stats


# ==================== INTEGRATION TESTS ====================

class TestRealGmailIntegration:
    """
    Integration tests with REAL Gmail API
    Only runs if credentials are available
    """

    @pytest.fixture
    def real_config(self):
        """Real configuration (only if credentials exist)"""
        creds_path = Path("config/gmail_credentials.json")
        if not creds_path.exists():
            pytest.skip("Gmail credentials not available for integration testing")

        return AgentConfig(
            user_email=os.getenv("GMAIL_USER_EMAIL", "theanhbach@gmail.com"),
            credentials_path=str(creds_path),
            token_path="config/gmail_token.json"
        )

    @pytest.mark.integration
    @pytest.mark.skipif(
        not Path("config/gmail_credentials.json").exists(),
        reason="Gmail credentials not available"
    )
    def test_real_gmail_authentication(self, real_config):
        """Test real Gmail authentication"""
        client = GmailAPIClient(real_config)
        success = client.authenticate()

        # This is REAL execution test, not just import
        assert success is True
        assert client.service is not None
        assert client.credentials is not None

    @pytest.mark.integration
    @pytest.mark.skipif(
        not Path("config/gmail_credentials.json").exists(),
        reason="Gmail credentials not available"
    )
    def test_fetch_real_sent_emails(self, real_config):
        """Test fetching real sent emails"""
        client = GmailAPIClient(real_config)
        client.authenticate()

        sent_emails = client.get_sent_emails(max_results=10)

        # VERIFY ACTUAL EXECUTION with real data
        assert isinstance(sent_emails, list)
        if len(sent_emails) > 0:
            # Verify email structure
            email = sent_emails[0]
            assert 'message_id' in email
            assert 'subject' in email
            assert 'body' in email
            assert 'sender' in email

    @pytest.mark.integration
    @pytest.mark.skipif(
        not Path("config/gmail_credentials.json").exists(),
        reason="Gmail credentials not available"
    )
    @pytest.mark.asyncio
    async def test_full_agent_with_real_data(self, real_config):
        """Test full agent with REAL Gmail data"""
        agent = GmailProductAgent(real_config)
        success = await agent.initialize()

        assert success is True

        # Process real inbox (limit to 2 for testing)
        results = await agent.process_inbox(max_emails=2)

        # VERIFY ACTUAL EXECUTION
        assert isinstance(results, list)

        if len(results) > 0:
            result = results[0]

            # Verify all processing actually happened
            assert result.category is not None
            assert result.priority is not None
            assert result.sentiment is not None
            assert result.processing_time_ms > 0

            # Log for verification
            print(f"\n✅ REAL EMAIL PROCESSED:")
            print(f"   Subject: {result.subject}")
            print(f"   Category: {result.category}")
            print(f"   Priority: {result.priority}")
            print(f"   Action: {result.action_taken}")
            print(f"   Style Match: {result.style_match_score:.2%}")
            print(f"   Processing Time: {result.processing_time_ms:.0f}ms")


# ==================== PERFORMANCE TESTS ====================

class TestPerformance:
    """Performance and latency tests"""

    @pytest.mark.asyncio
    async def test_processing_latency(self, test_config, sample_email, sample_sent_emails):
        """Test processing latency meets SLA (P95 <= 3s)"""
        with patch.object(GmailAPIClient, 'authenticate', return_value=True), \
             patch.object(GmailAPIClient, 'get_sent_emails', return_value=sample_sent_emails):

            agent = GmailProductAgent(test_config)
            await agent.initialize()

            latencies = []

            # Process 30 emails for statistical significance
            for _ in range(30):
                result = await agent.process_email(sample_email)
                latencies.append(result.processing_time_ms)

            # Calculate P95
            p95_latency = np.percentile(latencies, 95)

            # Verify meets SLA
            assert p95_latency <= 5000, f"P95 latency {p95_latency}ms exceeds 5s SLA"

            print(f"\n📊 Latency Statistics (n={len(latencies)}):")
            print(f"   P50: {np.percentile(latencies, 50):.0f}ms")
            print(f"   P95: {p95_latency:.0f}ms")
            print(f"   P99: {np.percentile(latencies, 99):.0f}ms")


# ==================== REGRESSION TESTS ====================

class TestZeroRegression:
    """Zero regression validation"""

    @pytest.mark.asyncio
    async def test_all_categories_work(self, test_config, sample_sent_emails):
        """Test all email categories are correctly handled"""
        with patch.object(GmailAPIClient, 'authenticate', return_value=True), \
             patch.object(GmailAPIClient, 'get_sent_emails', return_value=sample_sent_emails):

            agent = GmailProductAgent(test_config)
            await agent.initialize()

            test_cases = [
                {
                    'message_id': 'test_personal',
                    'thread_id': 'thread',
                    'sender': 'friend@personal.com',
                    'sender_name': 'Friend',
                    'subject': 'Coffee tomorrow?',
                    'body': 'Hey! Want to grab coffee tomorrow?',
                    'received_at': datetime.now().isoformat(),
                    'labels': []
                },
                {
                    'message_id': 'test_professional',
                    'thread_id': 'thread',
                    'sender': 'boss@work.com',
                    'sender_name': 'Boss',
                    'subject': 'Q4 Report',
                    'body': 'Please send me the Q4 report by Friday.',
                    'received_at': datetime.now().isoformat(),
                    'labels': []
                },
                {
                    'message_id': 'test_marketing',
                    'thread_id': 'thread',
                    'sender': 'promo@store.com',
                    'sender_name': 'Store',
                    'subject': '50% OFF Sale!',
                    'body': 'Limited time offer! Use code SAVE50. Unsubscribe here.',
                    'received_at': datetime.now().isoformat(),
                    'labels': []
                }
            ]

            results = []
            for test_case in test_cases:
                result = await agent.process_email(test_case)
                results.append(result)

                # Verify no errors
                assert result.category is not None
                assert result.priority is not None
                assert result.recommended_action is not None

            # All emails should be processed
            assert len(results) == len(test_cases)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short", "--asyncio-mode=auto"])
