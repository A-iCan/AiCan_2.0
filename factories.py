#!/usr/bin/env python3
"""
SOLID-Compliant Service Factory
Implements Dependency Injection and Factory Pattern
"""

import logging
import os
from typing import Optional, Dict
from interfaces import (
    ServiceFactory,
    ServiceConfiguration,
    ContentAnalysisService,
    SummaryService, 
    NotionApiClient,
    PageCreationService,
    BlockBuilderService
)
from services.content_analysis_service import ContentAnalyzer
from services.summary_service import AISummarizer
from services.notion_client_service import NotionClient
from services.page_creation_service import NotionPageCreator
from services.block_builder_service import NotionBlockBuilder

logger = logging.getLogger(__name__)

class DefaultServiceConfiguration(ServiceConfiguration):
    """Default configuration implementation using environment variables"""
    
    def __init__(self):
        # Load from environment
        self._notion_api_key = os.getenv('NOTION_API_KEY')
        self._database_id = os.getenv('LULLABY_DATABASE_ID')
        self._openai_api_key = os.getenv('OPENAI_API_KEY')
        
        if not self._notion_api_key:
            logger.warning("NOTION_API_KEY not found in environment")
        
        logger.info(f"Configuration loaded: "
                   f"Notion={'configured' if self._notion_api_key else 'missing'}, "
                   f"OpenAI={'configured' if self._openai_api_key else 'missing'}")
    
    @property
    def notion_api_key(self) -> str:
        if not self._notion_api_key:
            raise ValueError("NOTION_API_KEY not configured")
        return self._notion_api_key
    
    @property 
    def database_id(self) -> Optional[str]:
        return self._database_id
    
    @property
    def openai_api_key(self) -> Optional[str]:
        return self._openai_api_key

class VietnameseLullabyServiceFactory(ServiceFactory):
    """
    Service factory for Vietnamese Lullaby system.
    
    Implements Dependency Injection pattern
    Single Responsibility: Service creation only
    Open/Closed: Can be extended with new service types
    """
    
    def __init__(self, config: Optional[ServiceConfiguration] = None):
        """
        Initialize service factory.
        
        Args:
            config: Service configuration. If None, uses default environment config.
        """
        self._config = config or DefaultServiceConfiguration()
        
        # Cache for singleton services
        self._notion_client_cache: Optional[NotionApiClient] = None
        self._block_builder_cache: Optional[BlockBuilderService] = None
        
        logger.info("VietnameseLullabyServiceFactory initialized")
    
    def create_content_analyzer(self) -> ContentAnalysisService:
        """Create content analysis service with default strategies"""
        logger.info("Creating ContentAnalysisService")
        return ContentAnalyzer()  # Uses default strategies
    
    def create_summary_service(self) -> SummaryService:
        """Create AI summary service with configuration"""
        logger.info("Creating SummaryService")
        return AISummarizer(
            openai_api_key=self._config.openai_api_key
        )
    
    def create_notion_client(self) -> NotionApiClient:
        """Create Notion API client (singleton)"""
        if self._notion_client_cache is None:
            logger.info("Creating NotionApiClient")
            self._notion_client_cache = NotionClient(
                api_key=self._config.notion_api_key
            )
        return self._notion_client_cache
    
    def create_block_builder(self) -> BlockBuilderService:
        """Create block builder service (singleton)"""
        if self._block_builder_cache is None:
            logger.info("Creating BlockBuilderService")  
            self._block_builder_cache = NotionBlockBuilder()
        return self._block_builder_cache
    
    def create_page_creator(self) -> PageCreationService:
        """Create page creation service with dependencies"""
        logger.info("Creating PageCreationService")
        
        notion_client = self.create_notion_client()
        block_builder = self.create_block_builder()
        
        return NotionPageCreator(
            notion_client=notion_client,
            block_builder=block_builder
        )
    
    def create_complete_system(self) -> 'ContentOrganizationSystem':
        """
        Create complete system with all dependencies injected.
        
        Returns:
            Fully configured content organization system
        """
        logger.info("Creating complete Vietnamese Lullaby system")
        
        # Create all services
        analyzer = self.create_content_analyzer()
        summarizer = self.create_summary_service()
        page_creator = self.create_page_creator()
        
        # Assemble complete system
        from content_organizer import ContentOrganizationSystem
        return ContentOrganizationSystem(
            analyzer=analyzer,
            summarizer=summarizer, 
            page_creator=page_creator
        )
    
    async def test_all_services(self) -> Dict[str, bool]:
        """
        Test all services for functionality.
        
        Returns:
            Dictionary of service test results
        """
        logger.info("Testing all services")
        
        results = {}
        
        # Test content analyzer
        try:
            analyzer = self.create_content_analyzer()
            test_analysis = await analyzer.analyze_content(
                "Test Vietnamese lullaby content for analysis",
                "Test Title"
            )
            results['content_analyzer'] = test_analysis.content_type is not None
        except Exception as e:
            logger.error(f"Content analyzer test failed: {e}")
            results['content_analyzer'] = False
        
        # Test summary service
        try:
            summarizer = self.create_summary_service()
            connectivity = await summarizer.test_ai_connectivity()
            results['summary_service'] = True  # Service created successfully
            results['ai_connectivity'] = connectivity
        except Exception as e:
            logger.error(f"Summary service test failed: {e}")
            results['summary_service'] = False
            results['ai_connectivity'] = False
        
        # Test Notion client
        try:
            notion_client = self.create_notion_client()
            connectivity = await notion_client.test_connection()
            results['notion_client'] = connectivity
        except Exception as e:
            logger.error(f"Notion client test failed: {e}")
            results['notion_client'] = False
        
        # Test block builder
        try:
            block_builder = self.create_block_builder()
            results['block_builder'] = block_builder is not None
        except Exception as e:
            logger.error(f"Block builder test failed: {e}")
            results['block_builder'] = False
        
        # Test page creator
        try:
            page_creator = self.create_page_creator()
            results['page_creator'] = page_creator is not None
        except Exception as e:
            logger.error(f"Page creator test failed: {e}")
            results['page_creator'] = False
        
        logger.info(f"Service test results: {results}")
        return results