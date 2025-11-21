#!/usr/bin/env python3
"""
SOLID-Compliant Page Creation Service
Single responsibility: Page creation and organization logic
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from interfaces import (
    PageCreationService, 
    PageCreationResult, 
    ContentRequest, 
    ContentAnalysis,
    NotionApiClient,
    BlockBuilderService,
    NotionApiError
)

logger = logging.getLogger(__name__)

class NotionPageCreator(PageCreationService):
    """
    Page creation service for Notion integration.
    
    Single Responsibility: Page creation logic only
    Dependency Inversion: Depends on abstractions (NotionApiClient, BlockBuilderService)
    Open/Closed: Can be extended with new creation strategies
    """
    
    def __init__(self, 
                 notion_client: NotionApiClient,
                 block_builder: BlockBuilderService):
        """
        Initialize page creator with dependencies.
        
        Args:
            notion_client: Notion API client for communication
            block_builder: Block builder for content formatting
        """
        self._notion_client = notion_client
        self._block_builder = block_builder
        
        logger.info("NotionPageCreator initialized with injected dependencies")
    
    async def create_organized_page(self, 
                                   request: ContentRequest,
                                   analysis: ContentAnalysis, 
                                   summary: str) -> PageCreationResult:
        """
        Create organized page based on content analysis.
        
        Args:
            request: Content organization request
            analysis: Content analysis results
            summary: Generated summary
            
        Returns:
            Page creation result with IDs and status
        """
        logger.info(f"Creating organized page for '{request.title}' "
                   f"({analysis.content_type}, {analysis.word_count} words)")
        
        try:
            if analysis.requires_subpage:
                return await self._create_with_subpage(request, analysis, summary)
            else:
                return await self._create_with_toggle_only(request, analysis, summary)
                
        except Exception as e:
            error_msg = f"Failed to create organized page: {e}"
            logger.error(error_msg)
            return PageCreationResult(
                success=False,
                error_message=error_msg
            )
    
    async def _create_with_subpage(self, 
                                  request: ContentRequest,
                                  analysis: ContentAnalysis,
                                  summary: str) -> PageCreationResult:
        """
        Create subpage with toggle summary on main page.
        
        Args:
            request: Content request
            analysis: Content analysis
            summary: Generated summary
            
        Returns:
            Page creation result
        """
        logger.info(f"Creating subpage for long content: {request.title}")
        
        try:
            # Step 1: Create the subpage
            subpage_data = await self._build_subpage_data(request, analysis)
            subpage_response = await self._notion_client.create_page(subpage_data)
            
            subpage_id = subpage_response.get('id')
            subpage_url = subpage_response.get('url')
            
            if not subpage_id:
                raise NotionApiError("Subpage creation failed - no ID returned")
            
            # Step 2: Add content blocks to subpage
            content_blocks = await self._block_builder.build_subpage_blocks(
                request.content, analysis
            )
            
            await self._notion_client.add_blocks_to_page(subpage_id, content_blocks)
            
            # Step 3: Create toggle summary on main page
            toggle_blocks = await self._block_builder.build_toggle_blocks(
                request.content, summary, analysis, subpage_url
            )
            
            toggle_response = await self._notion_client.add_blocks_to_page(
                request.main_page_id, toggle_blocks
            )
            
            toggle_block_id = self._extract_block_id(toggle_response)
            
            logger.info(f"Successfully created subpage {subpage_id} with toggle on main page")
            
            return PageCreationResult(
                success=True,
                main_page_id=request.main_page_id,
                subpage_id=subpage_id,
                toggle_block_id=toggle_block_id,
                summary=summary
            )
            
        except Exception as e:
            error_msg = f"Subpage creation failed: {e}"
            logger.error(error_msg)
            return PageCreationResult(
                success=False,
                error_message=error_msg
            )
    
    async def _create_with_toggle_only(self, 
                                      request: ContentRequest,
                                      analysis: ContentAnalysis,
                                      summary: str) -> PageCreationResult:
        """
        Create toggle block directly on main page for short content.
        
        Args:
            request: Content request
            analysis: Content analysis
            summary: Generated summary
            
        Returns:
            Page creation result
        """
        logger.info(f"Creating toggle-only for short content: {request.title}")
        
        try:
            # Create toggle blocks with full content
            toggle_blocks = await self._block_builder.build_toggle_blocks(
                request.content, summary, analysis, subpage_url=None
            )
            
            toggle_response = await self._notion_client.add_blocks_to_page(
                request.main_page_id, toggle_blocks
            )
            
            toggle_block_id = self._extract_block_id(toggle_response)
            
            logger.info(f"Successfully created toggle block on main page")
            
            return PageCreationResult(
                success=True,
                main_page_id=request.main_page_id,
                subpage_id=None,
                toggle_block_id=toggle_block_id,
                summary=summary
            )
            
        except Exception as e:
            error_msg = f"Toggle creation failed: {e}"
            logger.error(error_msg)
            return PageCreationResult(
                success=False,
                error_message=error_msg
            )
    
    async def _build_subpage_data(self, 
                                 request: ContentRequest, 
                                 analysis: ContentAnalysis) -> Dict[str, Any]:
        """
        Build subpage creation data.
        
        Args:
            request: Content request
            analysis: Content analysis
            
        Returns:
            Subpage creation data for Notion API
        """
        # Determine appropriate emoji based on content type
        emoji_map = {
            'cultural': '🎵',
            'technical': '⚙️', 
            'research': '📊',
            'general': '📖'
        }
        
        emoji = emoji_map.get(analysis.content_type, '📄')
        subpage_title = f"{emoji} {request.title}"
        
        # Build metadata callout content
        author = request.author or "AI Research Assistant"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        metadata_content = (
            f"📊 **Analysis Metrics**\\n"
            f"• **Word Count:** {analysis.word_count:,} words\\n"
            f"• **Reading Time:** ~{analysis.reading_time_minutes} minutes\\n"
            f"• **Content Type:** {analysis.content_type.title()}\\n"
            f"• **Complexity Score:** {analysis.complexity_score:.1f}/1.0\\n"
            f"• **Generated:** {timestamp}\\n"
            f"• **Author:** {author}"
        )
        
        # Initial blocks for subpage
        initial_blocks = [
            {
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{"type": "text", "text": {"content": metadata_content}}],
                    "icon": {"emoji": "📊"},
                    "color": "blue_background"
                }
            },
            {
                "object": "block",
                "type": "divider",
                "divider": {}
            }
        ]
        
        # Add key topics if available
        if analysis.key_topics:
            topics_text = " • ".join(analysis.key_topics[:5])
            topics_block = {
                "object": "block",
                "type": "callout", 
                "callout": {
                    "rich_text": [{"type": "text", "text": {"content": f"🏷️ **Key Topics:** {topics_text}"}}],
                    "icon": {"emoji": "🏷️"},
                    "color": "yellow_background"
                }
            }
            initial_blocks.append(topics_block)
            initial_blocks.append({
                "object": "block",
                "type": "divider",
                "divider": {}
            })
        
        return {
            "parent": {"page_id": request.main_page_id},
            "properties": {
                "title": {
                    "title": [{"text": {"content": subpage_title}}]
                }
            },
            "children": initial_blocks
        }
    
    def _extract_block_id(self, response: Dict[str, Any]) -> Optional[str]:
        """
        Extract block ID from API response.
        
        Args:
            response: API response data
            
        Returns:
            Block ID if found, None otherwise
        """
        results = response.get('results', [])
        if results and len(results) > 0:
            return results[0].get('id')
        return None