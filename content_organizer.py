#!/usr/bin/env python3
"""
SOLID-Compliant Content Organization System
Main orchestrator implementing all SOLID principles
"""

import asyncio
import logging
from typing import Dict, Any
from interfaces import (
    ContentOrganizer,
    ContentRequest,
    PageCreationResult, 
    ContentAnalysisService,
    SummaryService,
    PageCreationService,
    SummaryRequest,
    ValidationError
)

logger = logging.getLogger(__name__)

class ContentOrganizationSystem(ContentOrganizer):
    """
    Main content organization orchestrator.
    
    SOLID Compliance:
    - Single Responsibility: Orchestrates content organization workflow only
    - Open/Closed: Extensible via strategy injection 
    - Liskov Substitution: All dependencies are substitutable via interfaces
    - Interface Segregation: Uses focused service interfaces
    - Dependency Inversion: Depends only on abstractions, not concrete classes
    """
    
    def __init__(self,
                 analyzer: ContentAnalysisService,
                 summarizer: SummaryService,
                 page_creator: PageCreationService):
        """
        Initialize with dependency injection.
        
        Args:
            analyzer: Content analysis service
            summarizer: AI summary service  
            page_creator: Page creation service
        """
        # Dependency Inversion: All dependencies are interfaces/protocols
        self._analyzer = analyzer
        self._summarizer = summarizer
        self._page_creator = page_creator
        
        logger.info("ContentOrganizationSystem initialized with injected dependencies")
    
    async def organize_content(self, request: ContentRequest) -> PageCreationResult:
        """
        Organize content into appropriate Notion structure.
        
        This is the main orchestration method that coordinates all services
        to analyze, summarize, and organize content appropriately.
        
        Args:
            request: Content organization request
            
        Returns:
            Page creation result with success status and IDs
            
        Raises:
            ValidationError: If request validation fails
        """
        # Validate request
        self._validate_request(request)
        
        logger.info(f"Organizing content: '{request.title}' ({len(request.content)} chars)")
        
        try:
            # Step 1: Analyze content to determine organization strategy
            logger.info("Step 1: Analyzing content")
            analysis = await self._analyzer.analyze_content(request.content, request.title)
            
            logger.info(f"Analysis complete: {analysis.content_type} content, "
                       f"{analysis.word_count} words, "
                       f"subpage required: {analysis.requires_subpage}")
            
            # Step 2: Generate appropriate summary
            logger.info("Step 2: Generating summary")
            summary_request = SummaryRequest(
                content=request.content,
                prompt_type=analysis.summary_prompt_type,
                title=request.title,
                metadata=request.metadata
            )
            
            summary = await self._summarizer.generate_summary(summary_request)
            logger.info(f"Summary generated: {len(summary)} characters")
            
            # Step 3: Create organized page structure
            logger.info("Step 3: Creating organized page")
            result = await self._page_creator.create_organized_page(
                request, analysis, summary
            )
            
            if result.success:
                logger.info(f"Content organization successful: "
                           f"main_page={result.main_page_id}, "
                           f"subpage={result.subpage_id}, "
                           f"toggle={result.toggle_block_id}")
            else:
                logger.error(f"Content organization failed: {result.error_message}")
            
            return result
            
        except Exception as e:
            error_msg = f"Content organization failed: {e}"
            logger.error(error_msg)
            
            return PageCreationResult(
                success=False,
                error_message=error_msg
            )
    
    def _validate_request(self, request: ContentRequest) -> None:
        """
        Validate content organization request.
        
        Args:
            request: Request to validate
            
        Raises:
            ValidationError: If validation fails
        """
        if not request.content or not request.content.strip():
            raise ValidationError("Content cannot be empty")
        
        if not request.title or not request.title.strip():
            raise ValidationError("Title cannot be empty")
        
        if not request.main_page_id or not request.main_page_id.strip():
            raise ValidationError("Main page ID cannot be empty")
        
        # Content length validation
        if len(request.content) < 50:
            raise ValidationError("Content too short (minimum 50 characters)")
        
        if len(request.content) > 50000:
            raise ValidationError("Content too long (maximum 50,000 characters)")
        
        # Title length validation
        if len(request.title) > 200:
            raise ValidationError("Title too long (maximum 200 characters)")
        
        logger.debug(f"Request validation passed for '{request.title}'")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """
        Get status of all system components.
        
        Returns:
            Dictionary with component status information
        """
        logger.info("Checking system status")
        
        status = {
            "system": "Vietnamese Lullaby Content Organization System",
            "components": {},
            "overall_health": "unknown"
        }
        
        try:
            # Test content analyzer
            test_analysis = await self._analyzer.analyze_content(
                "Test content for system status check", 
                "Status Check"
            )
            status["components"]["content_analyzer"] = {
                "status": "healthy",
                "supported_types": getattr(self._analyzer, 'get_supported_types', lambda: ["unknown"])()
            }
        except Exception as e:
            status["components"]["content_analyzer"] = {
                "status": "error",
                "error": str(e)
            }
        
        try:
            # Test summary service
            if hasattr(self._summarizer, 'test_ai_connectivity'):
                ai_available = await self._summarizer.test_ai_connectivity()
                status["components"]["summary_service"] = {
                    "status": "healthy",
                    "ai_connectivity": ai_available,
                    "supported_prompts": getattr(self._summarizer, 'get_supported_prompt_types', lambda: ["unknown"])()
                }
            else:
                status["components"]["summary_service"] = {
                    "status": "healthy",
                    "note": "Basic functionality available"
                }
        except Exception as e:
            status["components"]["summary_service"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Page creator is harder to test without making actual API calls
        # So we just check if it's initialized
        status["components"]["page_creator"] = {
            "status": "initialized",
            "note": "Page creator ready (requires Notion API for full testing)"
        }
        
        # Determine overall health
        component_statuses = [comp.get("status") for comp in status["components"].values()]
        if all(s in ["healthy", "initialized"] for s in component_statuses):
            status["overall_health"] = "healthy"
        elif any(s == "error" for s in component_statuses):
            status["overall_health"] = "degraded"
        else:
            status["overall_health"] = "unknown"
        
        logger.info(f"System status: {status['overall_health']}")
        return status