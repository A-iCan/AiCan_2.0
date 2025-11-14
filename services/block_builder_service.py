#!/usr/bin/env python3
"""
SOLID-Compliant Block Builder Service
Single responsibility: Building Notion block structures
"""

import re
import logging
from typing import List, Dict, Any, Optional
from interfaces import BlockBuilderService, ContentAnalysis

logger = logging.getLogger(__name__)

class NotionBlockBuilder(BlockBuilderService):
    """
    Service for building Notion block structures.
    
    Single Responsibility: Block structure creation only
    Open/Closed: Can be extended with new block types
    Interface Segregation: Focused on block building operations
    """
    
    def __init__(self):
        """Initialize block builder"""
        logger.info("NotionBlockBuilder initialized")
        
        # Block type limits for API compliance
        self.max_blocks_per_request = 100
        self.max_text_length = 2000
        
        # Common block patterns
        self.heading_patterns = {
            1: re.compile(r'^# (.+)$', re.MULTILINE),
            2: re.compile(r'^## (.+)$', re.MULTILINE), 
            3: re.compile(r'^### (.+)$', re.MULTILINE)
        }
    
    async def build_subpage_blocks(self, content: str, analysis: ContentAnalysis) -> List[Dict[str, Any]]:
        """
        Build blocks for subpage content.
        
        Args:
            content: Raw content to convert to blocks
            analysis: Content analysis for formatting hints
            
        Returns:
            List of Notion block objects
        """
        logger.info(f"Building subpage blocks for {analysis.content_type} content "
                   f"({len(content)} chars)")
        
        blocks = []
        
        # Add cultural context header for Vietnamese content
        if analysis.content_type == 'cultural':
            blocks.extend(self._build_cultural_header())
        
        # Parse content into structured blocks
        content_blocks = await self._parse_content_to_blocks(content)
        blocks.extend(content_blocks)
        
        # Ensure we don't exceed API limits
        if len(blocks) > self.max_blocks_per_request:
            logger.warning(f"Truncating {len(blocks)} blocks to {self.max_blocks_per_request}")
            blocks = blocks[:self.max_blocks_per_request]
        
        logger.info(f"Generated {len(blocks)} blocks for subpage")
        return blocks
    
    async def build_toggle_blocks(self, content: str, summary: str, 
                                 analysis: ContentAnalysis,
                                 subpage_url: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Build toggle blocks for main page.
        
        Args:
            content: Original content
            summary: Generated summary
            analysis: Content analysis
            subpage_url: Optional URL to subpage for linking
            
        Returns:
            List of toggle block objects
        """
        logger.info(f"Building toggle blocks, subpage_url: {subpage_url is not None}")
        
        # Determine toggle title with appropriate emoji
        emoji_map = {
            'cultural': '🎵',
            'technical': '⚙️',
            'research': '📊', 
            'general': '📝'
        }
        
        emoji = emoji_map.get(analysis.content_type, '📄')
        toggle_title = f"{emoji} {analysis.content_type.title()} Analysis"
        
        # Build toggle children blocks
        toggle_children = []
        
        # Add summary block
        summary_block = {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": summary}}]
            }
        }
        toggle_children.append(summary_block)
        
        # Add divider
        toggle_children.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })
        
        # Add action callout (link to subpage or show full content)
        if subpage_url:
            action_callout = self._build_subpage_link_callout(analysis, subpage_url)
        else:
            action_callout = self._build_content_display_blocks(content, analysis)
            toggle_children.extend(action_callout)
            
        if subpage_url:
            toggle_children.append(action_callout)
        
        # Build main toggle block
        toggle_block = {
            "object": "block",
            "type": "toggle",
            "toggle": {
                "rich_text": [{"type": "text", "text": {"content": toggle_title}}],
                "children": toggle_children
            }
        }
        
        return [toggle_block]
    
    def _build_cultural_header(self) -> List[Dict[str, Any]]:
        """Build header blocks for Vietnamese cultural content"""
        return [
            {
                "object": "block",
                "type": "heading_1",
                "heading_1": {
                    "rich_text": [{"type": "text", "text": {"content": "🎵 Vietnamese Lullaby Analysis"}}]
                }
            },
            {
                "object": "block", 
                "type": "callout",
                "callout": {
                    "rich_text": [{
                        "type": "text", 
                        "text": {
                            "content": "🇻🇳 **Cultural Context**\\n\\nThis analysis examines traditional Vietnamese lullaby practices within their historical and regional contexts, drawing from ethnomusicological research and cultural preservation efforts."
                        }
                    }],
                    "icon": {"emoji": "🇻🇳"},
                    "color": "blue_background"
                }
            }
        ]
    
    async def _parse_content_to_blocks(self, content: str) -> List[Dict[str, Any]]:
        """
        Parse content into Notion blocks.
        
        Args:
            content: Raw content to parse
            
        Returns:
            List of block objects
        """
        blocks = []
        remaining_content = content
        
        # Process headings first
        for level, pattern in self.heading_patterns.items():
            matches = list(pattern.finditer(remaining_content))
            
            for match in matches:
                heading_text = match.group(1).strip()
                
                if heading_text:
                    block_type = f"heading_{level}"
                    heading_block = {
                        "object": "block",
                        "type": block_type,
                        block_type: {
                            "rich_text": [{"type": "text", "text": {"content": heading_text}}]
                        }
                    }
                    blocks.append(heading_block)
                
                # Remove processed heading from content
                remaining_content = remaining_content.replace(match.group(0), "")
        
        # Process remaining content as paragraphs
        paragraphs = self._split_into_paragraphs(remaining_content)
        
        for paragraph in paragraphs:
            if paragraph.strip():
                # Split long paragraphs to respect API limits
                if len(paragraph) > self.max_text_length:
                    chunks = self._split_long_text(paragraph, self.max_text_length)
                    for chunk in chunks:
                        blocks.append(self._create_paragraph_block(chunk))
                else:
                    blocks.append(self._create_paragraph_block(paragraph))
        
        # Limit total blocks
        return blocks[:self.max_blocks_per_request]
    
    def _split_into_paragraphs(self, content: str) -> List[str]:
        """Split content into logical paragraphs"""
        # Split on double newlines (standard paragraph breaks)
        paragraphs = content.split('\n\n')
        
        # Clean up paragraphs
        cleaned = []
        for para in paragraphs:
            # Remove extra whitespace and single newlines
            clean_para = ' '.join(para.split())
            if clean_para and len(clean_para.strip()) > 10:  # Ignore very short fragments
                cleaned.append(clean_para)
        
        return cleaned
    
    def _split_long_text(self, text: str, max_length: int) -> List[str]:
        """Split long text into chunks respecting sentence boundaries"""
        if len(text) <= max_length:
            return [text]
        
        chunks = []
        remaining = text
        
        while len(remaining) > max_length:
            # Find a good break point (sentence end)
            break_point = max_length
            
            # Look for sentence endings near the break point
            for i in range(max_length - 100, max_length):
                if i < len(remaining) and remaining[i] in '.!?':
                    break_point = i + 1
                    break
            
            chunks.append(remaining[:break_point].strip())
            remaining = remaining[break_point:].strip()
        
        if remaining:
            chunks.append(remaining)
        
        return chunks
    
    def _create_paragraph_block(self, text: str) -> Dict[str, Any]:
        """Create a paragraph block from text"""
        return {
            "object": "block",
            "type": "paragraph", 
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            }
        }
    
    def _build_subpage_link_callout(self, analysis: ContentAnalysis, 
                                   subpage_url: str) -> Dict[str, Any]:
        """Build callout with link to subpage"""
        link_text = (
            f"📖 **Read Full Analysis** ({analysis.word_count:,} words • "
            f"~{analysis.reading_time_minutes} min read)\\n\\n"
            f"[Open Detailed Analysis →]({subpage_url})"
        )
        
        return {
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [{"type": "text", "text": {"content": link_text}}],
                "icon": {"emoji": "📖"},
                "color": "green_background"
            }
        }
    
    def _build_content_display_blocks(self, content: str, 
                                     analysis: ContentAnalysis) -> List[Dict[str, Any]]:
        """Build blocks to display full content in toggle"""
        blocks = []
        
        # Add metadata first
        metadata_text = (
            f"📊 {analysis.word_count:,} words • {analysis.reading_time_minutes} min read • "
            f"{analysis.content_type} • AI Research Assistant"
        )
        
        metadata_block = {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{
                    "type": "text", 
                    "text": {"content": metadata_text},
                    "annotations": {"italic": True}
                }]
            }
        }
        blocks.append(metadata_block)
        
        # Add divider
        blocks.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })
        
        # Add content blocks (simplified for toggle display)
        content_blocks = self._create_simplified_content_blocks(content)
        blocks.extend(content_blocks)
        
        return blocks
    
    def _create_simplified_content_blocks(self, content: str) -> List[Dict[str, Any]]:
        """Create simplified content blocks for toggle display"""
        # For toggle display, we simplify the content structure
        # Split into paragraphs and create basic blocks
        
        paragraphs = self._split_into_paragraphs(content)
        blocks = []
        
        # Limit to first few paragraphs to keep toggle manageable
        max_paragraphs = 5
        
        for i, paragraph in enumerate(paragraphs[:max_paragraphs]):
            if paragraph.strip():
                # Truncate very long paragraphs for toggle
                if len(paragraph) > 800:
                    paragraph = paragraph[:800] + "..."
                
                blocks.append(self._create_paragraph_block(paragraph))
        
        if len(paragraphs) > max_paragraphs:
            # Add indication that content was truncated
            truncation_note = f"... ({len(paragraphs) - max_paragraphs} more paragraphs)"
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{
                        "type": "text",
                        "text": {"content": truncation_note},
                        "annotations": {"italic": True, "color": "gray"}
                    }]
                }
            })
        
        return blocks