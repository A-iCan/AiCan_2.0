#!/usr/bin/env python3
"""
Vietnamese Lullaby Project Notion Agent

Specialized agent for automating Vietnamese lullaby analysis project management in Notion.
Leverages existing Notion integration infrastructure to handle project-specific workflows.
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from pathlib import Path
import os

from secure_api_config import api_config
from aican.agents.notion_integration_agent import (
    NotionIntegrationAgent,
    NotionOperationType,
    NotionIntegrationRequest,
    NotionIntegrationResponse
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class LullabyAnalysis:
    """Data structure for lullaby analysis"""
    title: str
    lyrics: str
    english_translation: Optional[str] = None
    phonetic_transcription: Optional[str] = None
    cultural_context: Optional[str] = None
    musical_notation: Optional[str] = None
    audio_file_url: Optional[str] = None
    analysis_notes: Optional[str] = None
    themes: Optional[List[str]] = None
    region: Optional[str] = None
    date_analyzed: Optional[str] = None


@dataclass
class ProjectAsset:
    """Project asset metadata"""
    asset_type: str  # infographic, audio, document, analysis
    title: str
    url: Optional[str] = None
    notion_page_id: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    created_date: Optional[str] = None
    last_modified: Optional[str] = None


class VietnameseLullabyNotionAgent:
    """
    Specialized agent for Vietnamese Lullaby Project automation in Notion
    """
    
    def __init__(self, database_id: Optional[str] = None):
        """
        Initialize the Vietnamese Lullaby Notion Agent
        
        Args:
            database_id: Notion database ID for the lullaby project
        """
        self.notion_agent = NotionIntegrationAgent()
        self.database_id = database_id or os.getenv('LULLABY_DATABASE_ID')
        self.api_config = api_config
        
        # Project-specific configuration
        self.project_config = {
            'project_name': 'Vietnamese Lullaby Analysis',
            'workspace_root': '/Vietnamese Cultural Heritage',
            'asset_folders': {
                'audio': '/Audio Files',
                'lyrics': '/Lyrics & Translations',
                'analysis': '/Cultural Analysis',
                'infographics': '/Visual Assets',
                'exports': '/Exportable Assets'
            },
            'templates': {
                'lullaby_page': 'lullaby_analysis_template',
                'analysis_report': 'analysis_report_template',
                'infographic': 'infographic_template'
            }
        }
        
        logger.info(f"Vietnamese Lullaby Agent initialized for database: {self.database_id}")
    
    async def initialize(self):
        """Initialize the agent and verify Notion connection"""
        try:
            await self.notion_agent.initialize()
            
            # Verify database exists
            if self.database_id:
                await self._verify_database()
            
            logger.info("Vietnamese Lullaby Agent ready")
            return True
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            return False
    
    async def _verify_database(self):
        """Verify the lullaby database exists and is accessible"""
        request = NotionIntegrationRequest(
            operation_type=NotionOperationType.DATABASE_QUERY,
            data={
                'database_id': self.database_id,
                'filter': {}
            }
        )
        
        response = await self.notion_agent.execute_operation(request)
        if not response.success:
            raise Exception(f"Cannot access lullaby database: {response.error}")
        
        return True
    
    async def add_lullaby_analysis(self, analysis: LullabyAnalysis) -> NotionIntegrationResponse:
        """
        Add a new lullaby analysis to Notion
        
        Args:
            analysis: LullabyAnalysis object with lullaby data
            
        Returns:
            NotionIntegrationResponse with created page details
        """
        # Prepare page properties
        properties = {
            "Title": {"title": [{"text": {"content": analysis.title}}]},
            "Region": {"select": {"name": analysis.region or "Unknown"}},
            "Date Analyzed": {"date": {"start": analysis.date_analyzed or datetime.now().isoformat()}},
            "Status": {"select": {"name": "In Progress"}},
            "Audio Available": {"checkbox": bool(analysis.audio_file_url)}
        }
        
        if analysis.themes:
            properties["Themes"] = {
                "multi_select": [{"name": theme} for theme in analysis.themes]
            }
        
        # Prepare page content blocks
        blocks = [
            {
                "object": "block",
                "type": "heading_1",
                "heading_1": {
                    "rich_text": [{"text": {"content": analysis.title}}]
                }
            },
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"text": {"content": "Vietnamese Lyrics"}}]
                }
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"text": {"content": analysis.lyrics}}]
                }
            }
        ]
        
        # Add English translation if available
        if analysis.english_translation:
            blocks.extend([
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"text": {"content": "English Translation"}}]
                    }
                },
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"text": {"content": analysis.english_translation}}]
                    }
                }
            ])
        
        # Add cultural context
        if analysis.cultural_context:
            blocks.extend([
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"text": {"content": "Cultural Context"}}]
                    }
                },
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"text": {"content": analysis.cultural_context}}]
                    }
                }
            ])
        
        # Create the page
        request = NotionIntegrationRequest(
            operation_type=NotionOperationType.PAGE_CREATE,
            data={
                'parent': {'database_id': self.database_id},
                'properties': properties,
                'children': blocks
            }
        )
        
        response = await self.notion_agent.execute_operation(request)
        
        if response.success:
            logger.info(f"Created lullaby analysis page: {analysis.title}")
        else:
            logger.error(f"Failed to create page: {response.error}")
        
        return response
    
    async def update_analysis_with_infographic(
        self, 
        page_id: str, 
        infographic_url: str,
        description: str = "Analysis Infographic"
    ) -> NotionIntegrationResponse:
        """
        Update a lullaby analysis page with an infographic
        
        Args:
            page_id: Notion page ID
            infographic_url: URL of the infographic
            description: Description of the infographic
            
        Returns:
            NotionIntegrationResponse
        """
        blocks = [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"text": {"content": "Visual Analysis"}}]
                }
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"text": {"content": description}}]
                }
            },
            {
                "object": "block",
                "type": "image",
                "image": {
                    "type": "external",
                    "external": {"url": infographic_url}
                }
            }
        ]
        
        request = NotionIntegrationRequest(
            operation_type=NotionOperationType.BLOCK_CREATE,
            data={
                'page_id': page_id,
                'children': blocks
            }
        )
        
        return await self.notion_agent.execute_operation(request)
    
    async def batch_import_lullabies(self, lullabies: List[LullabyAnalysis]) -> List[NotionIntegrationResponse]:
        """
        Import multiple lullaby analyses at once
        
        Args:
            lullabies: List of LullabyAnalysis objects
            
        Returns:
            List of NotionIntegrationResponse objects
        """
        results = []
        
        for lullaby in lullabies:
            try:
                response = await self.add_lullaby_analysis(lullaby)
                results.append(response)
                
                # Rate limiting
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.error(f"Failed to import {lullaby.title}: {e}")
                results.append(NotionIntegrationResponse(
                    success=False,
                    operation_id=f"import_{lullaby.title}",
                    error=str(e)
                ))
        
        logger.info(f"Batch import completed: {len([r for r in results if r.success])}/{len(lullabies)} successful")
        return results
    
    async def generate_project_dashboard(self) -> NotionIntegrationResponse:
        """
        Create or update a project dashboard page with statistics and overview
        
        Returns:
            NotionIntegrationResponse
        """
        # Query all lullabies in the database
        query_request = NotionIntegrationRequest(
            operation_type=NotionOperationType.DATABASE_QUERY,
            data={
                'database_id': self.database_id,
                'filter': {}
            }
        )
        
        query_response = await self.notion_agent.execute_operation(query_request)
        
        if not query_response.success:
            return query_response
        
        # Calculate statistics
        lullabies = query_response.data.get('results', [])
        total_count = len(lullabies)
        regions = {}
        themes_count = {}
        
        for lullaby in lullabies:
            props = lullaby.get('properties', {})
            
            # Count by region
            region = props.get('Region', {}).get('select', {}).get('name', 'Unknown')
            regions[region] = regions.get(region, 0) + 1
            
            # Count themes
            themes = props.get('Themes', {}).get('multi_select', [])
            for theme in themes:
                theme_name = theme.get('name', '')
                if theme_name:
                    themes_count[theme_name] = themes_count.get(theme_name, 0) + 1
        
        # Create dashboard content
        dashboard_blocks = [
            {
                "object": "block",
                "type": "heading_1",
                "heading_1": {
                    "rich_text": [{"text": {"content": "📊 Vietnamese Lullaby Project Dashboard"}}]
                }
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"text": {"content": f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"}}]
                }
            },
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"text": {"content": "📈 Project Statistics"}}]
                }
            },
            {
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [{"text": {"content": f"Total Lullabies Analyzed: {total_count}"}}]
                }
            },
            {
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [{"text": {"content": f"Regions Covered: {len(regions)}"}}]
                }
            },
            {
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [{"text": {"content": f"Unique Themes: {len(themes_count)}"}}]
                }
            }
        ]
        
        # Add regional breakdown
        if regions:
            dashboard_blocks.extend([
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"text": {"content": "🗺️ Regional Distribution"}}]
                    }
                }
            ])
            
            for region, count in sorted(regions.items(), key=lambda x: x[1], reverse=True):
                dashboard_blocks.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"text": {"content": f"{region}: {count} lullabies"}}]
                    }
                })
        
        # Create or update dashboard page
        dashboard_request = NotionIntegrationRequest(
            operation_type=NotionOperationType.PAGE_CREATE,
            data={
                'parent': {'database_id': self.database_id},
                'properties': {
                    "Title": {"title": [{"text": {"content": "Project Dashboard"}}]},
                    "Status": {"select": {"name": "Active"}}
                },
                'children': dashboard_blocks
            }
        )
        
        return await self.notion_agent.execute_operation(dashboard_request)
    
    async def export_project_assets(self, export_format: str = "markdown") -> Dict[str, Any]:
        """
        Export all project assets in a specified format
        
        Args:
            export_format: Format for export (markdown, json, html)
            
        Returns:
            Dictionary containing exported data
        """
        # Query all lullabies
        query_request = NotionIntegrationRequest(
            operation_type=NotionOperationType.DATABASE_QUERY,
            data={
                'database_id': self.database_id,
                'filter': {}
            }
        )
        
        response = await self.notion_agent.execute_operation(query_request)
        
        if not response.success:
            return {"error": response.error}
        
        lullabies = response.data.get('results', [])
        
        if export_format == "markdown":
            return self._export_as_markdown(lullabies)
        elif export_format == "json":
            return {"lullabies": lullabies}
        else:
            return {"error": f"Unsupported export format: {export_format}"}
    
    def _export_as_markdown(self, lullabies: List[Dict]) -> Dict[str, str]:
        """Convert lullabies to markdown format"""
        markdown_content = "# Vietnamese Lullaby Collection\n\n"
        markdown_content += f"*Exported on {datetime.now().strftime('%Y-%m-%d')}*\n\n"
        
        for lullaby in lullabies:
            props = lullaby.get('properties', {})
            title = self._extract_text_from_property(props.get('Title', {}))
            region = props.get('Region', {}).get('select', {}).get('name', 'Unknown')
            
            markdown_content += f"## {title}\n"
            markdown_content += f"**Region:** {region}\n\n"
            
            # Add more content as needed
            
        return {"markdown": markdown_content}
    
    def _extract_text_from_property(self, prop: Dict) -> str:
        """Extract text from Notion property"""
        if 'title' in prop:
            return ''.join([t.get('text', {}).get('content', '') for t in prop.get('title', [])])
        elif 'rich_text' in prop:
            return ''.join([t.get('text', {}).get('content', '') for t in prop.get('rich_text', [])])
        return ""


# Example usage and automation workflows
async def main():
    """Example automation workflow for Vietnamese Lullaby Project"""
    
    # Initialize the agent
    agent = VietnameseLullabyNotionAgent()
    await agent.initialize()
    
    # Example 1: Add a new lullaby analysis
    lullaby = LullabyAnalysis(
        title="Ru Con Miền Nam",
        lyrics="Ru con ngủ, con ơi con ngủ cho ngoan...",
        english_translation="Sleep my child, sleep well my dear...",
        cultural_context="Traditional Southern Vietnamese lullaby reflecting rural life",
        themes=["Sleep", "Nature", "Family"],
        region="Southern Vietnam",
        date_analyzed=datetime.now().isoformat()
    )
    
    response = await agent.add_lullaby_analysis(lullaby)
    print(f"Added lullaby: {response.success}")
    
    # Example 2: Generate project dashboard
    dashboard_response = await agent.generate_project_dashboard()
    print(f"Dashboard created: {dashboard_response.success}")
    
    # Example 3: Export project assets
    export_data = await agent.export_project_assets("markdown")
    if "markdown" in export_data:
        with open("lullaby_export.md", "w", encoding="utf-8") as f:
            f.write(export_data["markdown"])
        print("Project exported to lullaby_export.md")


if __name__ == "__main__":
    asyncio.run(main())