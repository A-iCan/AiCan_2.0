#!/usr/bin/env python3
"""
SOLID-Compliant System Test Suite
Tests the refactored Vietnamese Lullaby system with proper dependency injection
"""

import asyncio
import pytest
import logging
import os
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

# Test the SOLID-compliant system
from interfaces import (
    ContentRequest, 
    ContentAnalysis,
    SummaryRequest,
    PageCreationResult
)
from factories import VietnameseLullabyServiceFactory, DefaultServiceConfiguration
from content_organizer import ContentOrganizationSystem

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestSOLIDCompliantSystem:
    """Test suite for SOLID-compliant Vietnamese Lullaby system"""
    
    def setup_method(self):
        """Set up test environment"""
        # Mock environment variables
        self.test_env = {
            'NOTION_API_KEY': 'test_notion_key_12345',
            'LULLABY_DATABASE_ID': 'test_database_id_67890', 
            'OPENAI_API_KEY': 'test_openai_key_abcde'
        }
        
        # Apply environment patches
        self.env_patch = patch.dict(os.environ, self.test_env)
        self.env_patch.start()
        
        # Create factory
        self.factory = VietnameseLullabyServiceFactory()
        
    def teardown_method(self):
        """Clean up test environment"""
        self.env_patch.stop()
    
    @pytest.mark.asyncio
    async def test_content_analysis_service(self):
        """Test 1: Content Analysis Service"""
        analyzer = self.factory.create_content_analyzer()
        
        # Test cultural content
        cultural_content = """
        Vietnamese lullabies are traditional songs that have been passed down through 
        generations in Vietnamese families. These musical traditions serve dual purposes: 
        helping children fall asleep while transmitting cultural knowledge and values.
        The regional variations in Northern, Southern, and Central Vietnam each bring 
        unique characteristics to these ancestral musical practices.
        """ * 20  # Make it substantial
        
        analysis = await analyzer.analyze_content(cultural_content, "Vietnamese Lullaby Study")
        
        assert analysis.content_type == 'cultural'
        assert analysis.word_count > 1000
        assert analysis.requires_subpage == True
        assert 'vietnamese' in [topic.lower() for topic in analysis.key_topics]
        assert analysis.summary_prompt_type == 'vietnamese_cultural'
        
        logger.info("✅ Test 1 passed: Content Analysis Service")
    
    @pytest.mark.asyncio 
    async def test_summary_service_with_fallback(self):
        """Test 2: Summary Service with Fallback"""
        summarizer = self.factory.create_summary_service()
        
        # Test with invalid API key (should use fallback)
        summarizer.openai_api_key = None
        
        request = SummaryRequest(
            content="Vietnamese lullabies represent rich cultural traditions with historical significance.",
            prompt_type="vietnamese_cultural",
            title="Cultural Analysis"
        )
        
        summary = await summarizer.generate_summary(request)
        
        assert isinstance(summary, str)
        assert len(summary) > 50
        assert 'cultural' in summary.lower()
        
        logger.info("✅ Test 2 passed: Summary Service with Fallback")
    
    @pytest.mark.asyncio
    async def test_notion_client_mock_integration(self):
        """Test 3: Notion Client Mock Integration"""
        notion_client = self.factory.create_notion_client()
        
        # Mock the HTTP requests
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful response
            mock_response = Mock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                'name': 'Test User',
                'id': 'test_user_123'
            })
            mock_response.text = AsyncMock(return_value='{"name": "Test User"}')
            
            mock_session.return_value.__aenter__.return_value.request.return_value.__aenter__.return_value = mock_response
            
            # Test connection
            result = await notion_client.test_connection()
            assert result == True
            
        logger.info("✅ Test 3 passed: Notion Client Mock Integration")
    
    @pytest.mark.asyncio
    async def test_block_builder_service(self):
        """Test 4: Block Builder Service"""
        block_builder = self.factory.create_block_builder()
        
        # Test subpage blocks
        analysis = ContentAnalysis(
            word_count=2000,
            reading_time_minutes=10,
            content_type='cultural',
            complexity_score=0.8,
            requires_subpage=True,
            key_topics=['Vietnamese Lullaby', 'Cultural Heritage'],
            summary_prompt_type='vietnamese_cultural'
        )
        
        content = """
        # Vietnamese Lullaby Analysis
        
        This section examines traditional lullaby practices.
        
        ## Historical Context
        
        Lullabies trace their origins back centuries.
        """
        
        blocks = await block_builder.build_subpage_blocks(content, analysis)
        
        assert len(blocks) > 0
        assert any(block['type'] == 'heading_1' for block in blocks)
        assert any(block['type'] == 'callout' for block in blocks)
        
        # Test toggle blocks
        toggle_blocks = await block_builder.build_toggle_blocks(
            content, "Test summary", analysis, subpage_url="https://notion.so/test"
        )
        
        assert len(toggle_blocks) == 1
        assert toggle_blocks[0]['type'] == 'toggle'
        
        logger.info("✅ Test 4 passed: Block Builder Service")
    
    @pytest.mark.asyncio
    async def test_page_creation_service_mock(self):
        """Test 5: Page Creation Service with Mocks"""
        # Create mocked dependencies
        mock_notion_client = Mock()
        mock_block_builder = Mock()
        
        # Configure mocks
        mock_notion_client.create_page = AsyncMock(return_value={
            'id': 'test_subpage_123',
            'url': 'https://notion.so/test_subpage_123'
        })
        mock_notion_client.add_blocks_to_page = AsyncMock(return_value={
            'results': [{'id': 'test_block_123'}]
        })
        
        mock_block_builder.build_subpage_blocks = AsyncMock(return_value=[
            {'type': 'paragraph', 'paragraph': {'rich_text': [{'type': 'text', 'text': {'content': 'Test'}}]}}
        ])
        mock_block_builder.build_toggle_blocks = AsyncMock(return_value=[
            {'type': 'toggle', 'toggle': {'rich_text': [{'type': 'text', 'text': {'content': 'Test Toggle'}}]}}
        ])
        
        # Create service with mocks
        from services.page_creation_service import NotionPageCreator
        page_creator = NotionPageCreator(mock_notion_client, mock_block_builder)
        
        # Test request
        request = ContentRequest(
            content="Long Vietnamese lullaby content analysis " * 200,
            title="Test Analysis",
            main_page_id="main_page_123"
        )
        
        analysis = ContentAnalysis(
            word_count=2000,
            reading_time_minutes=10,
            content_type='cultural',
            complexity_score=0.8,
            requires_subpage=True,
            key_topics=['Vietnamese Lullaby'],
            summary_prompt_type='vietnamese_cultural'
        )
        
        result = await page_creator.create_organized_page(request, analysis, "Test summary")
        
        assert result.success == True
        assert result.subpage_id == 'test_subpage_123'
        assert result.toggle_block_id == 'test_block_123'
        
        logger.info("✅ Test 5 passed: Page Creation Service")
    
    @pytest.mark.asyncio
    async def test_complete_system_integration(self):
        """Test 6: Complete System Integration"""
        # Create system with factory
        system = self.factory.create_complete_system()
        
        # Mock external dependencies
        with patch.object(system._summarizer, 'generate_summary', 
                         return_value="Comprehensive AI summary of Vietnamese lullaby traditions") as mock_summary:
            with patch.object(system._page_creator, 'create_organized_page',
                            return_value=PageCreationResult(
                                success=True,
                                main_page_id="main_123",
                                subpage_id="sub_456", 
                                toggle_block_id="toggle_789",
                                summary="Test summary"
                            )) as mock_create:
                
                # Test request
                request = ContentRequest(
                    content="Vietnamese lullabies are traditional songs with rich cultural heritage. " * 100,
                    title="Vietnamese Lullaby Cultural Analysis",
                    main_page_id="main_page_id_123"
                )
                
                result = await system.organize_content(request)
                
                assert result.success == True
                assert result.subpage_id == "sub_456"
                assert result.toggle_block_id == "toggle_789"
                
                # Verify mocks were called
                mock_summary.assert_called_once()
                mock_create.assert_called_once()
        
        logger.info("✅ Test 6 passed: Complete System Integration")
    
    @pytest.mark.asyncio
    async def test_system_status_check(self):
        """Test 7: System Status Check"""
        system = self.factory.create_complete_system()
        
        status = await system.get_system_status()
        
        assert 'system' in status
        assert 'components' in status
        assert 'overall_health' in status
        assert 'content_analyzer' in status['components']
        assert 'summary_service' in status['components']
        assert 'page_creator' in status['components']
        
        logger.info("✅ Test 7 passed: System Status Check")
    
    def test_factory_service_creation(self):
        """Test 8: Factory Service Creation"""
        # Test individual service creation
        analyzer = self.factory.create_content_analyzer()
        assert analyzer is not None
        
        summarizer = self.factory.create_summary_service()
        assert summarizer is not None
        
        notion_client = self.factory.create_notion_client()
        assert notion_client is not None
        
        block_builder = self.factory.create_block_builder()
        assert block_builder is not None
        
        page_creator = self.factory.create_page_creator()
        assert page_creator is not None
        
        logger.info("✅ Test 8 passed: Factory Service Creation")
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test 9: Error Handling"""
        system = self.factory.create_complete_system()
        
        # Test with invalid request
        invalid_request = ContentRequest(
            content="",  # Empty content should fail
            title="Test",
            main_page_id="test_123"
        )
        
        result = await system.organize_content(invalid_request)
        
        assert result.success == False
        assert result.error_message is not None
        
        logger.info("✅ Test 9 passed: Error Handling")
    
    def test_configuration_handling(self):
        """Test 10: Configuration Handling"""
        # Test with missing environment variables
        with patch.dict(os.environ, {}, clear=True):
            try:
                config = DefaultServiceConfiguration()
                # Should not raise exception during initialization
                assert config is not None
                
                # Should raise exception when accessing missing key
                try:
                    _ = config.notion_api_key
                    assert False, "Should have raised ValueError"
                except ValueError:
                    pass  # Expected
                    
            except Exception as e:
                assert False, f"Unexpected exception: {e}"
        
        logger.info("✅ Test 10 passed: Configuration Handling")

# Comprehensive test suite runner
async def run_comprehensive_tests():
    """Run all SOLID compliance tests"""
    print("🧪 SOLID-COMPLIANT SYSTEM TEST SUITE")
    print("=" * 60)
    
    test_instance = TestSOLIDCompliantSystem()
    
    # Test results tracking
    passed = 0
    failed = 0
    
    # List of test methods
    test_methods = [
        ("Content Analysis Service", test_instance.test_content_analysis_service),
        ("Summary Service Fallback", test_instance.test_summary_service_with_fallback),
        ("Notion Client Mock", test_instance.test_notion_client_mock_integration),
        ("Block Builder Service", test_instance.test_block_builder_service),
        ("Page Creation Service", test_instance.test_page_creation_service_mock),
        ("Complete System Integration", test_instance.test_complete_system_integration),
        ("System Status Check", test_instance.test_system_status_check),
        ("Error Handling", test_instance.test_error_handling),
    ]
    
    # Sync test methods
    sync_tests = [
        ("Factory Service Creation", test_instance.test_factory_service_creation),
        ("Configuration Handling", test_instance.test_configuration_handling),
    ]
    
    # Set up test environment
    test_instance.setup_method()
    
    try:
        # Run async tests
        for test_name, test_method in test_methods:
            try:
                print(f"Running: {test_name}")
                await test_method()
                passed += 1
            except Exception as e:
                print(f"❌ FAILED: {test_name} - {e}")
                failed += 1
        
        # Run sync tests  
        for test_name, test_method in sync_tests:
            try:
                print(f"Running: {test_name}")
                test_method()
                passed += 1
            except Exception as e:
                print(f"❌ FAILED: {test_name} - {e}")
                failed += 1
                
    finally:
        test_instance.teardown_method()
    
    # Results
    total = passed + failed
    print(f"\n" + "=" * 60)
    print(f"SOLID SYSTEM TEST RESULTS")
    print(f"=" * 60)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Pass Rate: {(passed/total*100):.1f}%" if total > 0 else "N/A")
    
    if failed == 0:
        print("🎉 ALL TESTS PASSED - SOLID COMPLIANCE VERIFIED")
        return True
    else:
        print(f"⚠️  {failed} TESTS FAILED - REQUIRES FIXES")
        return False

if __name__ == "__main__":
    success = asyncio.run(run_comprehensive_tests())