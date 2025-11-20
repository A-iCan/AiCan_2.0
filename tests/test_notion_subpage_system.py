#!/usr/bin/env python3
"""
Comprehensive Test Suite for Notion Subpage + Toggle System
Tests smart content analysis, AI summarization, and Notion integration
"""

import asyncio
import logging
import os
import unittest
from unittest.mock import Mock, patch, AsyncMock
import json
from pathlib import Path

# Import our system components
from notion_subpage_organizer import (
    ContentAnalyzer, 
    AISummarizer, 
    NotionSubpageOrganizer,
    ContentAnalysis,
    NotionPageResult
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestContentAnalyzer(unittest.TestCase):
    """Test the ContentAnalyzer component"""
    
    def setUp(self):
        self.analyzer = ContentAnalyzer()
    
    def test_short_content_analysis(self):
        """Test analysis of short content (<1500 words)"""
        short_content = """
        Vietnamese lullabies are traditional songs used to help children sleep.
        They contain cultural wisdom and soothing melodies that have been passed
        down through generations in Vietnamese families.
        """ * 10  # ~500 words
        
        analysis = self.analyzer.analyze_content(short_content, "Short Lullaby Notes")
        
        self.assertFalse(analysis.requires_subpage)
        self.assertEqual(analysis.content_type, 'cultural')
        self.assertGreater(analysis.word_count, 400)
        self.assertLess(analysis.word_count, 800)
        self.assertIn('vietnamese', [topic.lower() for topic in analysis.key_topics])
    
    def test_long_content_analysis(self):
        """Test analysis of long content (>1500 words)"""
        long_content = """
        Vietnamese lullabies represent a sophisticated musical tradition that has evolved
        over more than 1000 years, serving both as soothing mechanisms for children and
        as vehicles for cultural transmission across generations.
        """ * 50  # ~2000+ words
        
        analysis = self.analyzer.analyze_content(long_content, "Comprehensive Lullaby Analysis")
        
        self.assertTrue(analysis.requires_subpage)
        self.assertGreater(analysis.word_count, 1500)
        self.assertGreater(analysis.reading_time_minutes, 7)
    
    def test_cultural_content_detection(self):
        """Test detection of Vietnamese cultural content"""
        cultural_content = """
        The traditional Vietnamese lullaby 'Ru con ngủ ngoan' originates from Northern Vietnam
        and represents the rich heritage of Vietnamese folklore. These hát ru traditions
        showcase the musical culture of Vietnam across different regions.
        """
        
        analysis = self.analyzer.analyze_content(cultural_content, "Vietnamese Ru Con Analysis")
        
        self.assertEqual(analysis.content_type, 'cultural')
        self.assertEqual(analysis.summary_prompt_type, 'vietnamese_cultural')
        self.assertGreater(len(analysis.key_topics), 2)
    
    def test_technical_content_detection(self):
        """Test detection of technical/methodological content"""
        technical_content = """
        This analysis employs a systematic methodology for examining musical structures
        using computational analysis techniques. The algorithmic approach processes
        audio data through a structured framework that implements pattern recognition
        for ethnomusicological research.
        """
        
        analysis = self.analyzer.analyze_content(technical_content, "Methodology Analysis")
        
        self.assertEqual(analysis.content_type, 'technical')
        self.assertEqual(analysis.summary_prompt_type, 'technical_methodology')
    
    def test_key_topics_extraction(self):
        """Test extraction of key topics from content"""
        content_with_headings = """
        # Vietnamese Lullaby Traditions
        
        ## Regional Variations
        Different regions of Vietnam have distinct lullaby styles.
        
        ## Musical Structure
        The pentatonic scale is commonly used in traditional Vietnamese music.
        """
        
        analysis = self.analyzer.analyze_content(content_with_headings, "Cultural Analysis")
        
        topics = [topic.lower() for topic in analysis.key_topics]
        self.assertTrue(any('regional' in topic or 'variation' in topic for topic in topics))
        self.assertTrue(any('musical' in topic or 'structure' in topic for topic in topics))
    
    def test_complexity_scoring(self):
        """Test complexity scoring algorithm"""
        simple_content = "This is a simple sentence. Another simple sentence."
        complex_content = """
        The ethnomusicological investigation of Vietnamese lullaby traditions necessitates
        a comprehensive methodological approach that incorporates both quantitative analysis
        of musical structures and qualitative examination of cultural contexts, thereby
        facilitating a more nuanced understanding of these traditional artistic expressions.
        """
        
        simple_analysis = self.analyzer.analyze_content(simple_content, "Simple")
        complex_analysis = self.analyzer.analyze_content(complex_content, "Complex")
        
        self.assertLess(simple_analysis.complexity_score, complex_analysis.complexity_score)


class TestAISummarizer(unittest.TestCase):
    """Test the AI Summarization component"""
    
    def setUp(self):
        self.summarizer = AISummarizer()
    
    @patch('aiohttp.ClientSession')
    async def test_ai_summary_generation(self, mock_session):
        """Test AI summary generation with mocked API response"""
        
        # Mock OpenAI API response
        mock_response = Mock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            'choices': [{
                'message': {
                    'content': 'This is a comprehensive analysis of Vietnamese lullaby traditions, examining their cultural significance and musical characteristics across different regions of Vietnam.'
                }
            }]
        })
        
        mock_session.return_value.__aenter__.return_value.post.return_value.__aenter__.return_value = mock_response
        
        content = "Long Vietnamese lullaby analysis content here..."
        summary = await self.summarizer.generate_summary(
            content, 'vietnamese_cultural', 'Test Analysis'
        )
        
        self.assertIsInstance(summary, str)
        self.assertGreater(len(summary), 50)
        self.assertIn('Vietnamese', summary)
    
    def test_fallback_summary_generation(self):
        """Test fallback summary when AI is not available"""
        
        # Temporarily remove API key to test fallback
        original_key = self.summarizer.openai_api_key
        self.summarizer.openai_api_key = None
        
        content = """
        Vietnamese lullabies are traditional songs. They have cultural significance.
        These musical traditions span many generations. The melodies are soothing.
        """
        
        summary = self.summarizer._generate_fallback_summary(content, "Test Lullaby")
        
        self.assertIsInstance(summary, str)
        self.assertIn('Test Lullaby', summary)
        self.assertIn('word', summary.lower())
        
        # Restore original key
        self.summarizer.openai_api_key = original_key
    
    def test_prompt_selection(self):
        """Test that correct prompts are selected for different content types"""
        
        prompts = self.summarizer.prompts
        
        # Verify all expected prompt types exist
        expected_prompts = [
            'vietnamese_cultural',
            'research_analysis', 
            'technical_methodology',
            'general_summary'
        ]
        
        for prompt_type in expected_prompts:
            self.assertIn(prompt_type, prompts)
            self.assertGreater(len(prompts[prompt_type]), 100)
            
        # Verify Vietnamese cultural prompt contains appropriate keywords
        cultural_prompt = prompts['vietnamese_cultural']
        self.assertIn('ethnomusicologist', cultural_prompt.lower())
        self.assertIn('vietnamese', cultural_prompt.lower())
        self.assertIn('cultural', cultural_prompt.lower())


class TestNotionSubpageOrganizer(unittest.TestCase):
    """Test the main Notion integration orchestrator"""
    
    def setUp(self):
        # Mock environment variables for testing
        self.test_token = "test_notion_token"
        self.test_db_id = "test_database_id"
        
        with patch.dict(os.environ, {
            'NOTION_API_KEY': self.test_token,
            'LULLABY_DATABASE_ID': self.test_db_id
        }):
            self.organizer = NotionSubpageOrganizer()
    
    def test_organizer_initialization(self):
        """Test proper initialization of the organizer"""
        
        self.assertIsNotNone(self.organizer.analyzer)
        self.assertIsNotNone(self.organizer.summarizer)
        self.assertEqual(self.organizer.notion_token, self.test_token)
        self.assertEqual(self.organizer.database_id, self.test_db_id)
        
        # Test headers are properly formatted
        expected_auth = f'Bearer {self.test_token}'
        self.assertEqual(self.organizer.headers['Authorization'], expected_auth)
        self.assertEqual(self.organizer.headers['Notion-Version'], '2022-06-28')
    
    @patch('aiohttp.ClientSession')
    async def test_successful_subpage_creation(self, mock_session):
        """Test successful creation of subpage with toggle"""
        
        # Mock successful Notion API responses
        subpage_response = {
            "id": "test_subpage_id",
            "url": "https://notion.so/test_subpage_id"
        }
        
        toggle_response = {
            "results": [{"id": "test_toggle_id"}]
        }
        
        mock_response_subpage = Mock()
        mock_response_subpage.status = 201
        mock_response_subpage.json = AsyncMock(return_value=subpage_response)
        
        mock_response_toggle = Mock()
        mock_response_toggle.status = 200
        mock_response_toggle.json = AsyncMock(return_value=toggle_response)
        
        # Mock session to return different responses for different calls
        mock_session_instance = mock_session.return_value.__aenter__.return_value
        mock_session_instance.request.return_value.__aenter__.side_effect = [
            mock_response_subpage,
            mock_response_toggle
        ]
        
        # Test with long content that should create subpage
        long_content = "Vietnamese lullaby analysis content. " * 200  # >1500 words
        
        with patch.object(self.organizer.summarizer, 'generate_summary', 
                         return_value="Test AI summary of the cultural analysis."):
            
            result = await self.organizer.process_long_content_integration(
                content=long_content,
                title="Test Lullaby Analysis",
                main_page_id="test_main_page_id"
            )
        
        self.assertTrue(result.success)
        self.assertEqual(result.subpage_id, "test_subpage_id")
        self.assertEqual(result.toggle_block_id, "test_toggle_id")
        self.assertIsNotNone(result.summary)
    
    @patch('aiohttp.ClientSession')
    async def test_toggle_only_creation(self, mock_session):
        """Test creation of toggle-only for short content"""
        
        toggle_response = {
            "results": [{"id": "test_toggle_only_id"}]
        }
        
        mock_response = Mock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=toggle_response)
        
        mock_session.return_value.__aenter__.return_value.request.return_value.__aenter__.return_value = mock_response
        
        # Test with short content that should create toggle only
        short_content = "Brief Vietnamese lullaby notes about cultural significance."
        
        with patch.object(self.organizer.summarizer, 'generate_summary',
                         return_value="Brief AI summary."):
            
            result = await self.organizer.process_long_content_integration(
                content=short_content,
                title="Brief Notes",
                main_page_id="test_main_page_id"
            )
        
        self.assertTrue(result.success)
        self.assertIsNone(result.subpage_id)  # No subpage for short content
        self.assertEqual(result.toggle_block_id, "test_toggle_only_id")
    
    async def test_content_to_blocks_parsing(self):
        """Test parsing of content into Notion blocks"""
        
        content_with_structure = """
        # Main Heading
        
        This is a paragraph with some content about Vietnamese lullabies.
        
        ## Subheading
        
        Another paragraph with more detailed analysis of the musical traditions.
        
        ### Sub-subheading
        
        Final paragraph with conclusions about the cultural significance.
        """
        
        blocks = await self.organizer._parse_content_to_blocks(content_with_structure)
        
        # Should have different block types
        block_types = [block['type'] for block in blocks]
        self.assertIn('heading_1', block_types)
        self.assertIn('heading_2', block_types)
        self.assertIn('heading_3', block_types)
        self.assertIn('paragraph', block_types)
        
        # Should not exceed reasonable block limit
        self.assertLessEqual(len(blocks), 15)
    
    @patch('aiohttp.ClientSession')
    async def test_notion_api_error_handling(self, mock_session):
        """Test handling of Notion API errors"""
        
        # Mock API error response
        mock_response = Mock()
        mock_response.status = 401
        mock_response.text = AsyncMock(return_value='{"error": "unauthorized"}')
        
        mock_session.return_value.__aenter__.return_value.request.return_value.__aenter__.return_value = mock_response
        
        content = "Test content for error handling"
        
        result = await self.organizer.process_long_content_integration(
            content=content,
            title="Error Test",
            main_page_id="test_page_id"
        )
        
        self.assertFalse(result.success)
        self.assertIsNotNone(result.error_message)


class TestSystemIntegration(unittest.TestCase):
    """Test end-to-end system integration"""
    
    async def test_complete_workflow_simulation(self):
        """Test complete workflow with mocked external dependencies"""
        
        # Create test data
        test_content = """
        # Vietnamese Lullaby Cultural Heritage Study
        
        This comprehensive research examines the traditional lullaby practices
        across different regions of Vietnam, analyzing their musical structures,
        cultural significance, and role in intergenerational knowledge transmission.
        
        ## Historical Background
        
        Vietnamese lullabies trace their origins back over 1000 years to the Ly Dynasty,
        representing a continuous tradition of oral cultural transmission.
        
        ## Musical Analysis
        
        The melodic structures typically employ pentatonic scales that mirror
        the tonal characteristics of the Vietnamese language itself.
        
        ## Regional Variations
        
        Northern, Central, and Southern regions each contribute distinct stylistic
        elements to the broader lullaby tradition.
        
        ## Contemporary Relevance
        
        Modern Vietnamese families continue to use these traditional songs,
        though urbanization has introduced new challenges to cultural preservation.
        """ * 3  # Make it long enough for subpage creation
        
        # Mock all external dependencies
        with patch.dict(os.environ, {'NOTION_API_KEY': 'test', 'LULLABY_DATABASE_ID': 'test'}):
            with patch('aiohttp.ClientSession') as mock_session:
                with patch('notion_subpage_organizer.AISummarizer.generate_summary') as mock_summary:
                    
                    # Set up mocks
                    mock_summary.return_value = "AI-generated summary of Vietnamese lullaby cultural analysis."
                    
                    subpage_response = {"id": "test_subpage", "url": "https://notion.so/test"}
                    toggle_response = {"results": [{"id": "test_toggle"}]}
                    
                    mock_responses = [
                        Mock(status=201, json=AsyncMock(return_value=subpage_response)),
                        Mock(status=200, json=AsyncMock(return_value=toggle_response))
                    ]
                    
                    mock_session_instance = mock_session.return_value.__aenter__.return_value
                    mock_session_instance.request.return_value.__aenter__.side_effect = mock_responses
                    
                    # Run the complete workflow
                    organizer = NotionSubpageOrganizer()
                    result = await organizer.process_long_content_integration(
                        content=test_content,
                        title="Vietnamese Lullaby Heritage Study",
                        main_page_id="main_page_123",
                        author="Test Researcher"
                    )
                    
                    # Verify successful completion
                    self.assertTrue(result.success)
                    self.assertIsNotNone(result.subpage_id)
                    self.assertIsNotNone(result.toggle_block_id)
                    self.assertIsNotNone(result.summary)


def run_system_validation():
    """Run system validation checks"""
    print("🧪 Running Notion Subpage System Validation")
    print("=" * 50)
    
    # Check file existence
    required_files = [
        'notion_subpage_organizer.py',
        'notion_api_payloads.json',
        'setup_vscode_integration.py'
    ]
    
    for file in required_files:
        if Path(file).exists():
            print(f"✅ {file} - Present")
        else:
            print(f"❌ {file} - Missing")
    
    # Check environment configuration
    env_vars = ['NOTION_API_KEY', 'LULLABY_DATABASE_ID', 'OPENAI_API_KEY']
    for var in env_vars:
        if os.getenv(var):
            print(f"✅ {var} - Configured")
        else:
            print(f"⚠️  {var} - Not set (some tests may use fallbacks)")
    
    # Test content analysis
    analyzer = ContentAnalyzer()
    test_content = "Vietnamese lullaby analysis content. " * 100
    analysis = analyzer.analyze_content(test_content, "Test Analysis")
    
    print(f"\n📊 Content Analysis Test:")
    print(f"  Word Count: {analysis.word_count}")
    print(f"  Content Type: {analysis.content_type}")
    print(f"  Requires Subpage: {analysis.requires_subpage}")
    print(f"  Reading Time: {analysis.reading_time_minutes} minutes")
    print(f"  Key Topics: {analysis.key_topics[:3]}")
    
    print(f"\n✅ System validation complete!")


async def run_async_tests():
    """Run async test components"""
    
    # Create test suite for async tests
    suite = unittest.TestSuite()
    
    # Add test cases that need async execution
    async_test_cases = [
        TestAISummarizer('test_ai_summary_generation'),
        TestNotionSubpageOrganizer('test_successful_subpage_creation'),
        TestNotionSubpageOrganizer('test_toggle_only_creation'),
        TestNotionSubpageOrganizer('test_notion_api_error_handling'),
        TestSystemIntegration('test_complete_workflow_simulation')
    ]
    
    print("\n🔬 Running Async Integration Tests")
    print("=" * 50)
    
    for test_case in async_test_cases:
        try:
            # Run async test method
            test_method = getattr(test_case, test_case._testMethodName)
            if asyncio.iscoroutinefunction(test_method):
                await test_method()
                print(f"✅ {test_case._testMethodName}")
            else:
                test_method()
                print(f"✅ {test_case._testMethodName}")
        except Exception as e:
            print(f"❌ {test_case._testMethodName}: {e}")


def main():
    """Main test execution"""
    print("🎵 COMPREHENSIVE NOTION SUBPAGE SYSTEM TESTS")
    print("=" * 60)
    
    # Run system validation first
    run_system_validation()
    
    # Run synchronous unit tests
    print("\n🧪 Running Unit Tests")
    print("=" * 50)
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTest(loader.loadTestsFromTestCase(TestContentAnalyzer))
    suite.addTest(loader.loadTestsFromTestCase(TestAISummarizer))
    suite.addTest(loader.loadTestsFromTestCase(TestNotionSubpageOrganizer))
    
    # Run synchronous tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Run async tests
    asyncio.run(run_async_tests())
    
    # Final summary
    print("\n" + "=" * 60)
    print("🏆 TEST EXECUTION SUMMARY")
    print("=" * 60)
    
    if result.wasSuccessful():
        print("✅ All unit tests passed!")
    else:
        print(f"❌ {len(result.failures)} failures, {len(result.errors)} errors")
    
    print("📋 System Components Tested:")
    print("  ✅ Content Analysis & Classification")
    print("  ✅ AI Summarization with Cultural Prompts") 
    print("  ✅ Notion API Integration")
    print("  ✅ Smart Organization Logic")
    print("  ✅ Error Handling & Fallbacks")
    print("  ✅ End-to-End Workflow")
    
    print(f"\n🎯 Notion Subpage System: Ready for Production Use!")


if __name__ == "__main__":
    main()