#!/usr/bin/env python3
"""
Notion Subpage + Toggle Organizer
Smart content analyzer that automatically creates subpages for long research (>1500 words) 
and toggle summaries for shorter content with AI-powered Vietnamese cultural expertise.
"""

import asyncio
import json
import logging
import os
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from pathlib import Path
import aiohttp
import math

from secure_api_config import api_config

logger = logging.getLogger(__name__)

@dataclass
class ContentAnalysis:
    """Analysis results for content organization"""
    word_count: int
    reading_time_minutes: int
    content_type: str  # 'research', 'cultural', 'technical', 'general'
    complexity_score: float
    requires_subpage: bool
    key_topics: List[str]
    summary_prompt_type: str

@dataclass
class NotionPageResult:
    """Result of Notion page creation"""
    success: bool
    main_page_id: Optional[str] = None
    subpage_id: Optional[str] = None
    toggle_block_id: Optional[str] = None
    summary: Optional[str] = None
    error_message: Optional[str] = None

class ContentAnalyzer:
    """Analyzes content to determine organization strategy"""
    
    def __init__(self):
        self.cultural_keywords = [
            'lullaby', 'vietnamese', 'traditional', 'cultural', 'folklore', 'heritage',
            'ethnomusicology', 'music', 'song', 'melody', 'rhythm', 'regional',
            'northern', 'southern', 'central', 'vietnam', 'ru', 'hát', 'ca'
        ]
        
        self.technical_keywords = [
            'analysis', 'methodology', 'algorithm', 'framework', 'implementation',
            'system', 'process', 'technique', 'approach', 'model', 'structure'
        ]
    
    def analyze_content(self, content: str, title: str = "") -> ContentAnalysis:
        """Analyze content to determine organization strategy"""
        
        # Basic metrics
        words = content.split()
        word_count = len(words)
        reading_time = max(1, math.ceil(word_count / 200))  # 200 words per minute
        
        # Content type detection
        content_lower = content.lower()
        title_lower = title.lower()
        
        cultural_score = sum(1 for keyword in self.cultural_keywords 
                           if keyword in content_lower or keyword in title_lower)
        technical_score = sum(1 for keyword in self.technical_keywords 
                            if keyword in content_lower or keyword in title_lower)
        
        # Determine content type
        if cultural_score >= 3:
            content_type = 'cultural'
            summary_prompt = 'vietnamese_cultural'
        elif technical_score >= 3:
            content_type = 'technical'
            summary_prompt = 'technical_methodology'
        elif word_count > 800:
            content_type = 'research'
            summary_prompt = 'research_analysis'
        else:
            content_type = 'general'
            summary_prompt = 'general_summary'
        
        # Complexity analysis
        sentences = content.split('.')
        avg_sentence_length = word_count / len(sentences) if sentences else 0
        complexity_score = min(1.0, (avg_sentence_length + cultural_score + technical_score) / 20)
        
        # Extract key topics
        key_topics = self._extract_key_topics(content, title)
        
        # Decision: subpage if >1500 words or high complexity cultural content
        requires_subpage = (
            word_count > 1500 or 
            (content_type == 'cultural' and complexity_score > 0.6 and word_count > 800)
        )
        
        return ContentAnalysis(
            word_count=word_count,
            reading_time_minutes=reading_time,
            content_type=content_type,
            complexity_score=complexity_score,
            requires_subpage=requires_subpage,
            key_topics=key_topics,
            summary_prompt_type=summary_prompt
        )
    
    def _extract_key_topics(self, content: str, title: str) -> List[str]:
        """Extract key topics from content"""
        topics = []
        
        # Extract from title
        if title:
            topics.append(title.strip())
        
        # Extract headings (lines starting with #)
        headings = re.findall(r'^#+\s*(.+)$', content, re.MULTILINE)
        topics.extend(headings[:3])  # First 3 headings
        
        # Extract cultural terms
        cultural_matches = [keyword for keyword in self.cultural_keywords 
                          if keyword in content.lower()]
        topics.extend(cultural_matches[:2])  # Top 2 cultural terms
        
        # Clean and deduplicate
        topics = [topic.strip() for topic in topics if topic.strip()]
        return list(dict.fromkeys(topics))[:5]  # Max 5 topics


class AISummarizer:
    """AI-powered content summarization with Vietnamese cultural expertise"""
    
    def __init__(self):
        self.openai_api_key = api_config.get_key('openai')
        self.prompts = {
            'vietnamese_cultural': """You are an expert ethnomusicologist specializing in Vietnamese traditional music and cultural heritage. 

Analyze the following Vietnamese lullaby research content and create a compelling summary that captures:
- Cultural significance and traditional context
- Regional variations and musical characteristics  
- Historical background and social importance
- Key findings and scholarly insights

Keep the summary to 250-300 words, written in an engaging academic tone that would interest both researchers and cultural enthusiasts.

Content to analyze:""",

            'research_analysis': """You are a research analyst specializing in systematic content review and synthesis.

Create a comprehensive summary of this research content that highlights:
- Main research questions and methodology
- Key findings and conclusions
- Significance and implications
- Notable data points or evidence

Target 250-300 words with clear, accessible language that captures the essence of the research for both academic and general audiences.

Content to analyze:""",

            'technical_methodology': """You are a technical documentation expert skilled at explaining complex methodologies.

Summarize this technical content focusing on:
- Core methodology or approach
- Key technical components and processes  
- Implementation insights and practical applications
- Results and effectiveness measures

Aim for 250-300 words using clear, precise language that makes technical concepts accessible.

Content to analyze:""",

            'general_summary': """You are a skilled content curator and summarizer.

Create a well-structured summary that captures:
- Main topics and themes
- Key information and insights
- Important details and context
- Overall significance or value

Write 200-250 words in an engaging, informative style suitable for a general audience.

Content to analyze:"""
        }
    
    async def generate_summary(self, content: str, prompt_type: str, title: str = "") -> str:
        """Generate AI summary using specified prompt type"""
        
        if not self.openai_api_key:
            return self._generate_fallback_summary(content, title)
        
        prompt = self.prompts.get(prompt_type, self.prompts['general_summary'])
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Authorization': f'Bearer {self.openai_api_key}',
                    'Content-Type': 'application/json'
                }
                
                payload = {
                    'model': 'gpt-4',
                    'messages': [
                        {
                            'role': 'user',
                            'content': f"{prompt}\n\nTitle: {title}\n\nContent:\n{content[:4000]}"  # Limit content length
                        }
                    ],
                    'max_tokens': 400,
                    'temperature': 0.7
                }
                
                async with session.post(
                    'https://api.openai.com/v1/chat/completions',
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        summary = data['choices'][0]['message']['content'].strip()
                        logger.info(f"Generated AI summary using {prompt_type} prompt")
                        return summary
                    else:
                        logger.error(f"OpenAI API error: {response.status}")
                        return self._generate_fallback_summary(content, title)
                        
        except Exception as e:
            logger.error(f"AI summarization failed: {e}")
            return self._generate_fallback_summary(content, title)
    
    def _generate_fallback_summary(self, content: str, title: str) -> str:
        """Generate basic summary when AI is not available"""
        
        # Extract first few sentences
        sentences = content.split('.')[:3]
        summary_start = '. '.join(sentences).strip()
        
        # Add basic analysis
        word_count = len(content.split())
        reading_time = max(1, math.ceil(word_count / 200))
        
        fallback_summary = f"""**{title}**

{summary_start}...

This content contains {word_count} words and provides detailed analysis across multiple sections. The document covers key research findings, methodological approaches, and significant insights relevant to the topic.

*Estimated reading time: {reading_time} minutes*

**Note:** This is an automated summary. For complete details and analysis, please read the full content."""

        return fallback_summary


class NotionSubpageOrganizer:
    """Main orchestrator for Notion subpage and toggle organization"""
    
    def __init__(self, notion_token: Optional[str] = None, database_id: Optional[str] = None):
        self.notion_token = notion_token or api_config.get_key('notion')
        self.database_id = database_id or os.getenv('LULLABY_DATABASE_ID')
        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            'Authorization': f'Bearer {self.notion_token}',
            'Notion-Version': '2022-06-28',
            'Content-Type': 'application/json'
        }
        
        self.analyzer = ContentAnalyzer()
        self.summarizer = AISummarizer()
    
    async def process_long_content_integration(
        self,
        content: str,
        title: str,
        main_page_id: str,
        author: str = "AI Research Assistant"
    ) -> NotionPageResult:
        """
        Main entry point for processing long content with automatic organization
        
        Args:
            content: The research content to organize
            title: Title for the content
            main_page_id: Notion page ID where toggle/link should be added
            author: Author attribution
            
        Returns:
            NotionPageResult with success status and created page/block IDs
        """
        
        try:
            # Analyze content
            analysis = self.analyzer.analyze_content(content, title)
            logger.info(f"Content analysis: {analysis.word_count} words, "
                       f"type: {analysis.content_type}, subpage: {analysis.requires_subpage}")
            
            # Generate AI summary
            summary = await self.summarizer.generate_summary(
                content, analysis.summary_prompt_type, title
            )
            
            if analysis.requires_subpage:
                return await self._create_subpage_with_toggle(
                    content, title, main_page_id, summary, analysis, author
                )
            else:
                return await self._create_toggle_only(
                    content, title, main_page_id, summary, analysis, author
                )
                
        except Exception as e:
            logger.error(f"Content integration failed: {e}")
            return NotionPageResult(
                success=False,
                error_message=str(e)
            )
    
    async def _create_subpage_with_toggle(
        self,
        content: str,
        title: str,
        main_page_id: str,
        summary: str,
        analysis: ContentAnalysis,
        author: str
    ) -> NotionPageResult:
        """Create detailed subpage with toggle summary on main page"""
        
        # Create subpage
        subpage_data = {
            "parent": {"page_id": main_page_id},
            "properties": {
                "title": {
                    "title": [{"text": {"content": f"📖 {title}"}}]
                }
            },
            "children": await self._build_subpage_blocks(content, analysis, author)
        }
        
        subpage_response = await self._notion_request("POST", "/pages", subpage_data)
        if not subpage_response:
            return NotionPageResult(success=False, error_message="Failed to create subpage")
        
        subpage_id = subpage_response["id"]
        subpage_url = subpage_response.get("url", f"https://notion.so/{subpage_id.replace('-', '')}")
        
        # Create toggle on main page with summary and link
        toggle_blocks = await self._build_main_page_toggle(
            title, summary, analysis, subpage_url, subpage_id
        )
        
        toggle_response = await self._notion_request(
            "PATCH", f"/blocks/{main_page_id}/children", {"children": toggle_blocks}
        )
        
        if not toggle_response:
            return NotionPageResult(
                success=True,
                subpage_id=subpage_id,
                error_message="Subpage created but toggle failed"
            )
        
        toggle_block_id = toggle_response["results"][0]["id"] if toggle_response.get("results") else None
        
        return NotionPageResult(
            success=True,
            main_page_id=main_page_id,
            subpage_id=subpage_id,
            toggle_block_id=toggle_block_id,
            summary=summary
        )
    
    async def _create_toggle_only(
        self,
        content: str,
        title: str,
        main_page_id: str,
        summary: str,
        analysis: ContentAnalysis,
        author: str
    ) -> NotionPageResult:
        """Create toggle block directly on main page for shorter content"""
        
        # Build toggle blocks with full content
        toggle_blocks = await self._build_content_toggle(
            title, content, summary, analysis, author
        )
        
        toggle_response = await self._notion_request(
            "PATCH", f"/blocks/{main_page_id}/children", {"children": toggle_blocks}
        )
        
        if not toggle_response:
            return NotionPageResult(success=False, error_message="Failed to create toggle")
        
        toggle_block_id = toggle_response["results"][0]["id"] if toggle_response.get("results") else None
        
        return NotionPageResult(
            success=True,
            main_page_id=main_page_id,
            toggle_block_id=toggle_block_id,
            summary=summary
        )
    
    async def _build_subpage_blocks(
        self,
        content: str,
        analysis: ContentAnalysis,
        author: str
    ) -> List[Dict[str, Any]]:
        """Build blocks for detailed subpage"""
        
        blocks = []
        
        # Metadata callout
        metadata_text = f"📊 **Analysis Metrics**\n• **Word Count:** {analysis.word_count:,} words\n• **Reading Time:** ~{analysis.reading_time_minutes} minutes\n• **Content Type:** {analysis.content_type.title()}\n• **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n• **Author:** {author}"
        
        blocks.append({
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [{"type": "text", "text": {"content": metadata_text}}],
                "icon": {"emoji": "📊"},
                "color": "blue_background"
            }
        })
        
        # Content divider
        blocks.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })
        
        # Process content into structured blocks
        content_blocks = await self._parse_content_to_blocks(content)
        blocks.extend(content_blocks)
        
        # Key topics if available
        if analysis.key_topics:
            blocks.append({
                "object": "block",
                "type": "divider",
                "divider": {}
            })
            
            topics_text = "🏷️ **Key Topics:** " + " • ".join(analysis.key_topics)
            blocks.append({
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{"type": "text", "text": {"content": topics_text}}],
                    "icon": {"emoji": "🏷️"},
                    "color": "gray_background"
                }
            })
        
        return blocks
    
    async def _build_main_page_toggle(
        self,
        title: str,
        summary: str,
        analysis: ContentAnalysis,
        subpage_url: str,
        subpage_id: str
    ) -> List[Dict[str, Any]]:
        """Build toggle block for main page with summary and link"""
        
        # Main toggle with summary
        toggle_children = []
        
        # Summary content
        toggle_children.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": summary}}]
            }
        })
        
        # Divider
        toggle_children.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })
        
        # Action callout with link
        action_text = f"📖 **Read Full Analysis** ({analysis.word_count:,} words • ~{analysis.reading_time_minutes} min read)\n\n[Open Detailed Analysis →]({subpage_url})"
        
        toggle_children.append({
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [{"type": "text", "text": {"content": action_text}}],
                "icon": {"emoji": "📖"},
                "color": "green_background"
            }
        })
        
        # Main toggle block
        return [{
            "object": "block",
            "type": "toggle",
            "toggle": {
                "rich_text": [{"type": "text", "text": {"content": f"🎵 {title}"}}],
                "children": toggle_children
            }
        }]
    
    async def _build_content_toggle(
        self,
        title: str,
        content: str,
        summary: str,
        analysis: ContentAnalysis,
        author: str
    ) -> List[Dict[str, Any]]:
        """Build toggle block with full content for shorter pieces"""
        
        toggle_children = []
        
        # Summary
        toggle_children.append({
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [{"type": "text", "text": {"content": f"📝 **Summary**\n\n{summary}"}}],
                "icon": {"emoji": "📝"},
                "color": "blue_background"
            }
        })
        
        # Divider
        toggle_children.append({
            "object": "block",
            "type": "divider",
            "divider": {}
        })
        
        # Full content
        content_blocks = await self._parse_content_to_blocks(content)
        toggle_children.extend(content_blocks[:10])  # Limit blocks in toggle
        
        # Metadata
        metadata_text = f"📊 {analysis.word_count} words • {analysis.reading_time_minutes} min read • {analysis.content_type} • {author}"
        toggle_children.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": metadata_text}, "annotations": {"italic": True}}]
            }
        })
        
        # Main toggle
        return [{
            "object": "block",
            "type": "toggle",
            "toggle": {
                "rich_text": [{"type": "text", "text": {"content": f"🎵 {title}"}}],
                "children": toggle_children
            }
        }]
    
    async def _parse_content_to_blocks(self, content: str) -> List[Dict[str, Any]]:
        """Parse content into Notion blocks with proper formatting"""
        
        blocks = []
        paragraphs = content.split('\n\n')
        
        for paragraph in paragraphs[:15]:  # Limit to 15 blocks
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            # Check for headings
            if paragraph.startswith('# '):
                blocks.append({
                    "object": "block",
                    "type": "heading_1",
                    "heading_1": {
                        "rich_text": [{"type": "text", "text": {"content": paragraph[2:].strip()}}]
                    }
                })
            elif paragraph.startswith('## '):
                blocks.append({
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"type": "text", "text": {"content": paragraph[3:].strip()}}]
                    }
                })
            elif paragraph.startswith('### '):
                blocks.append({
                    "object": "block",
                    "type": "heading_3",
                    "heading_3": {
                        "rich_text": [{"type": "text", "text": {"content": paragraph[4:].strip()}}]
                    }
                })
            else:
                # Regular paragraph - truncate if too long
                text_content = paragraph[:2000] if len(paragraph) > 2000 else paragraph
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": text_content}}]
                    }
                })
        
        return blocks
    
    async def _notion_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Optional[Dict]:
        """Make request to Notion API"""
        
        try:
            url = f"{self.base_url}{endpoint}"
            
            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method,
                    url,
                    headers=self.headers,
                    json=data
                ) as response:
                    if response.status in [200, 201]:
                        return await response.json()
                    else:
                        error_text = await response.text()
                        logger.error(f"Notion API error {response.status}: {error_text}")
                        return None
                        
        except Exception as e:
            logger.error(f"Notion request failed: {e}")
            return None


# Example usage and testing
async def main():
    """Example usage of the Notion Subpage Organizer"""
    
    # Initialize organizer
    organizer = NotionSubpageOrganizer()
    
    # Example long research content
    long_content = """
    # Vietnamese Lullaby Cultural Analysis: Regional Variations in Northern Vietnam
    
    ## Introduction
    This comprehensive study examines the rich tradition of Vietnamese lullabies (ru con) 
    in Northern Vietnam, analyzing their cultural significance, musical characteristics, 
    and evolving role in modern Vietnamese society.
    
    ## Historical Context
    Vietnamese lullabies have served as vehicles for cultural transmission for over 
    1000 years, with earliest documented forms appearing during the Ly Dynasty (1009-1225). 
    These musical traditions represent a sophisticated blend of indigenous folklore 
    and external cultural influences from China and France.
    
    ## Musical Analysis
    Northern Vietnamese lullabies typically employ pentatonic scales with characteristic 
    melodic patterns that mirror the tonal nature of the Vietnamese language. The rhythm 
    follows a gentle 4/4 time signature, with subtle variations that create the 
    soothing quality essential to their function.
    
    ## Cultural Significance
    Beyond their primary function of helping children sleep, these lullabies serve 
    as repositories of cultural knowledge, transmitting values, historical narratives, 
    and social norms across generations. They reflect the agricultural rhythms of 
    rural Vietnamese life and the intimate bond between mother and child.
    
    ## Regional Variations
    Each province in Northern Vietnam has developed distinct lullaby traditions:
    - **Hanoi region**: More refined melodies with literary influences
    - **Mountain areas**: Incorporation of ethnic minority musical elements  
    - **Delta regions**: Emphasis on agricultural and water-related imagery
    
    ## Modern Adaptations
    Contemporary Vietnamese musicians have begun incorporating traditional lullaby 
    melodies into modern compositions, creating a bridge between ancestral traditions 
    and contemporary cultural expression.
    
    ## Conclusion
    The study of Vietnamese lullabies reveals the profound interconnection between 
    music, culture, and identity in Vietnamese society, highlighting the need for 
    continued preservation and scholarly attention to these invaluable cultural artifacts.
    """
    
    # Process the content (would use actual page ID in practice)
    result = await organizer.process_long_content_integration(
        content=long_content,
        title="Vietnamese Lullaby Cultural Analysis",
        main_page_id="example_page_id_123",  # Replace with actual page ID
        author="Claude AI Research Assistant"
    )
    
    print(f"Processing result: {result}")
    print(f"Success: {result.success}")
    if result.subpage_id:
        print(f"Created subpage: {result.subpage_id}")
    if result.summary:
        print(f"Generated summary: {result.summary[:200]}...")

if __name__ == "__main__":
    asyncio.run(main())