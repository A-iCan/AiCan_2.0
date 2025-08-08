#!/usr/bin/env python3
"""
Enhanced Notion File Upload Integration for LLM Assets

This module provides direct file upload capabilities to Notion,
integrating with webhooks and the Vietnamese Lullaby automation system.
"""

import asyncio
import json
import logging
import os
import aiohttp
from typing import Dict, Any, Optional, List
from pathlib import Path
import base64
from datetime import datetime

from secure_api_config import api_config
from llm_asset_notion_integrator import LLMAsset, AssetType

logger = logging.getLogger(__name__)


class NotionFileUploader:
    """
    Handles direct file uploads to Notion using the File Upload API
    """
    
    def __init__(self):
        self.notion_api_key = api_config.get_key('notion')
        self.base_url = "https://api.notion.com/v1"
        self.headers = api_config.get_headers('notion')
        self.upload_url = "https://api.notion.com/v1/files"
    
    async def upload_file_to_notion(
        self,
        file_path: str,
        parent_page_id: str,
        file_type: str = "image"
    ) -> Optional[Dict[str, Any]]:
        """
        Upload a file directly to Notion
        
        Args:
            file_path: Path to the file to upload
            parent_page_id: Notion page ID to attach the file to
            file_type: Type of file (image, pdf, etc.)
            
        Returns:
            Upload response with file URL and metadata
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                logger.error(f"File not found: {file_path}")
                return None
            
            # Read file content
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # Prepare multipart form data
            form_data = aiohttp.FormData()
            form_data.add_field(
                'file',
                file_content,
                filename=file_path.name,
                content_type=self._get_content_type(file_path.suffix)
            )
            form_data.add_field('parent_type', 'page_id')
            form_data.add_field('parent_id', parent_page_id)
            
            # Upload file
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.upload_url,
                    headers={
                        'Authorization': f"Bearer {self.notion_api_key}",
                        'Notion-Version': '2022-06-28'
                    },
                    data=form_data
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"File uploaded successfully: {file_path.name}")
                        return result
                    else:
                        error = await response.text()
                        logger.error(f"Upload failed: {error}")
                        return None
                        
        except Exception as e:
            logger.error(f"File upload error: {e}")
            return None
    
    def _get_content_type(self, suffix: str) -> str:
        """Get MIME type from file extension"""
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.pdf': 'application/pdf',
            '.mp3': 'audio/mpeg',
            '.mp4': 'video/mp4',
            '.csv': 'text/csv',
            '.json': 'application/json'
        }
        return mime_types.get(suffix.lower(), 'application/octet-stream')
    
    async def integrate_llm_asset(
        self,
        asset_path: str,
        asset_type: str,
        target_page_id: str,
        position: str = "append"
    ) -> bool:
        """
        Upload and integrate an LLM-generated asset into a Notion page
        
        Args:
            asset_path: Path to the generated asset file
            asset_type: Type of asset (infographic, chart, etc.)
            target_page_id: Target Notion page ID
            position: Where to place the asset (append, prepend, replace)
            
        Returns:
            Success status
        """
        try:
            # Upload file to Notion
            upload_result = await self.upload_file_to_notion(
                asset_path,
                target_page_id,
                asset_type
            )
            
            if not upload_result:
                return False
            
            file_url = upload_result.get('url')
            file_id = upload_result.get('id')
            
            # Add to specific page location based on asset type
            if asset_type == 'infographic':
                await self._add_image_to_page(target_page_id, file_url, file_id, position)
            elif asset_type == 'chart':
                await self._add_chart_to_page(target_page_id, file_url, file_id, position)
            elif asset_type == 'data':
                await self._add_data_to_page(target_page_id, file_url, file_id, position)
            else:
                await self._add_generic_file_to_page(target_page_id, file_url, file_id, position)
            
            logger.info(f"Asset integrated successfully to page {target_page_id}")
            return True
            
        except Exception as e:
            logger.error(f"Asset integration failed: {e}")
            return False
    
    async def _add_image_to_page(
        self,
        page_id: str,
        file_url: str,
        file_id: str,
        position: str = "append"
    ):
        """Add image block to Notion page"""
        block_data = {
            "object": "block",
            "type": "image",
            "image": {
                "type": "file",
                "file": {
                    "url": file_url,
                    "expiry_time": None
                }
            }
        }
        
        await self._add_block_to_page(page_id, block_data, position)
    
    async def _add_chart_to_page(
        self,
        page_id: str,
        file_url: str,
        file_id: str,
        position: str = "append"
    ):
        """Add chart with caption to Notion page"""
        # Add heading
        heading_block = {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{
                    "type": "text",
                    "text": {"content": "Analysis Chart"}
                }]
            }
        }
        
        # Add image
        image_block = {
            "object": "block",
            "type": "image",
            "image": {
                "type": "file",
                "file": {
                    "url": file_url,
                    "expiry_time": None
                },
                "caption": [{
                    "type": "text",
                    "text": {"content": "AI-generated analysis chart"}
                }]
            }
        }
        
        await self._add_blocks_to_page(page_id, [heading_block, image_block], position)
    
    async def _add_data_to_page(
        self,
        page_id: str,
        file_url: str,
        file_id: str,
        position: str = "append"
    ):
        """Add data file with description to Notion page"""
        blocks = [
            {
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{
                        "type": "text",
                        "text": {"content": "📊 Data File Attached"}
                    }],
                    "icon": {"emoji": "📊"}
                }
            },
            {
                "object": "block",
                "type": "file",
                "file": {
                    "type": "file",
                    "file": {
                        "url": file_url,
                        "expiry_time": None
                    }
                }
            }
        ]
        
        await self._add_blocks_to_page(page_id, blocks, position)
    
    async def _add_generic_file_to_page(
        self,
        page_id: str,
        file_url: str,
        file_id: str,
        position: str = "append"
    ):
        """Add generic file to Notion page"""
        block_data = {
            "object": "block",
            "type": "file",
            "file": {
                "type": "file",
                "file": {
                    "url": file_url,
                    "expiry_time": None
                }
            }
        }
        
        await self._add_block_to_page(page_id, block_data, position)
    
    async def _add_block_to_page(
        self,
        page_id: str,
        block_data: Dict[str, Any],
        position: str = "append"
    ):
        """Add a single block to a Notion page"""
        await self._add_blocks_to_page(page_id, [block_data], position)
    
    async def _add_blocks_to_page(
        self,
        page_id: str,
        blocks: List[Dict[str, Any]],
        position: str = "append"
    ):
        """Add multiple blocks to a Notion page"""
        try:
            endpoint = f"/blocks/{page_id}/children"
            
            if position == "prepend":
                # Get existing blocks and prepend new ones
                existing = await self._get_page_blocks(page_id)
                blocks = blocks + existing
                endpoint = f"/blocks/{page_id}/children"
            
            async with aiohttp.ClientSession() as session:
                async with session.patch(
                    f"{self.base_url}{endpoint}",
                    headers=self.headers,
                    json={"children": blocks}
                ) as response:
                    if response.status in [200, 201]:
                        logger.info(f"Blocks added to page {page_id}")
                    else:
                        error = await response.text()
                        logger.error(f"Failed to add blocks: {error}")
                        
        except Exception as e:
            logger.error(f"Error adding blocks to page: {e}")
    
    async def _get_page_blocks(self, page_id: str) -> List[Dict[str, Any]]:
        """Get existing blocks from a page"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/blocks/{page_id}/children",
                    headers=self.headers
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get("results", [])
                    return []
        except:
            return []


class WebhookAssetHandler:
    """
    Handles webhook requests for asset integration
    """
    
    def __init__(self, uploader: NotionFileUploader):
        self.uploader = uploader
        self.webhook_secret = os.getenv('WEBHOOK_SECRET')
    
    async def handle_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process webhook request for asset integration
        
        Args:
            webhook_data: Webhook payload with asset information
            
        Returns:
            Processing result
        """
        try:
            asset_type = webhook_data.get('asset_type')
            file_url = webhook_data.get('file_url')
            page_id = webhook_data.get('page_id')
            metadata = webhook_data.get('metadata', {})
            
            # Validate required fields
            if not all([asset_type, file_url, page_id]):
                return {
                    "success": False,
                    "error": "Missing required fields"
                }
            
            # Download asset if it's a URL
            if file_url.startswith('http'):
                local_path = await self._download_asset(file_url, metadata.get('title', 'asset'))
            else:
                local_path = file_url
            
            # Integrate asset into Notion
            success = await self.uploader.integrate_llm_asset(
                local_path,
                asset_type,
                page_id
            )
            
            # Log the action
            await self._log_integration(
                asset_type,
                page_id,
                success,
                metadata
            )
            
            return {
                "success": success,
                "page_id": page_id,
                "asset_type": asset_type,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Webhook processing failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _download_asset(self, url: str, filename: str) -> str:
        """Download asset from URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        content = await response.read()
                        
                        # Save to temp directory
                        temp_dir = Path("./temp_assets")
                        temp_dir.mkdir(exist_ok=True)
                        
                        # Determine file extension
                        content_type = response.headers.get('Content-Type', '')
                        ext = self._get_extension_from_content_type(content_type)
                        
                        file_path = temp_dir / f"{filename}_{datetime.now().timestamp()}{ext}"
                        
                        with open(file_path, 'wb') as f:
                            f.write(content)
                        
                        return str(file_path)
            
        except Exception as e:
            logger.error(f"Failed to download asset: {e}")
            raise
    
    def _get_extension_from_content_type(self, content_type: str) -> str:
        """Get file extension from content type"""
        extensions = {
            'image/png': '.png',
            'image/jpeg': '.jpg',
            'image/gif': '.gif',
            'application/pdf': '.pdf',
            'text/csv': '.csv',
            'application/json': '.json'
        }
        return extensions.get(content_type, '.bin')
    
    async def _log_integration(
        self,
        asset_type: str,
        page_id: str,
        success: bool,
        metadata: Dict[str, Any]
    ):
        """Log asset integration for audit trail"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "asset_type": asset_type,
            "page_id": page_id,
            "success": success,
            "metadata": metadata
        }
        
        # Save to log file
        log_file = Path("./logs/asset_integrations.jsonl")
        log_file.parent.mkdir(exist_ok=True)
        
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')


# Example usage and testing
async def main():
    """Example of using the file upload integration"""
    
    # Initialize uploader
    uploader = NotionFileUploader()
    
    # Example 1: Upload an infographic
    success = await uploader.integrate_llm_asset(
        asset_path="./infographics/Sample_Lullaby_20250807.png",
        asset_type="infographic",
        target_page_id="your_page_id_here"  # Replace with actual page ID
    )
    
    if success:
        print("✅ Infographic uploaded and integrated successfully!")
    
    # Example 2: Handle webhook request
    webhook_handler = WebhookAssetHandler(uploader)
    
    webhook_payload = {
        "asset_type": "infographic",
        "file_url": "https://example.com/generated_asset.png",
        "page_id": "your_page_id_here",
        "metadata": {
            "title": "Vietnamese Lullaby Analysis",
            "source": "claude",
            "tags": ["analysis", "visualization"]
        }
    }
    
    result = await webhook_handler.handle_webhook(webhook_payload)
    print(f"Webhook processing result: {result}")


if __name__ == "__main__":
    asyncio.run(main())