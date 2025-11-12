#!/usr/bin/env python3
"""
SOLID-Compliant Notion API Client Service
Single responsibility: Notion API communication only
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
import aiohttp
from interfaces import NotionApiClient, NotionApiError

logger = logging.getLogger(__name__)

class NotionClient(NotionApiClient):
    """
    Notion API client service.
    
    Single Responsibility: API communication only
    Open/Closed: Can be extended with new API methods
    Interface Segregation: Focused interface for API operations
    """
    
    def __init__(self, api_key: str, api_version: str = "2022-06-28"):
        """
        Initialize Notion API client.
        
        Args:
            api_key: Notion integration API key
            api_version: Notion API version to use
        """
        self.api_key = api_key
        self.api_version = api_version
        self.base_url = "https://api.notion.com/v1"
        
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Notion-Version': api_version,
            'Content-Type': 'application/json'
        }
        
        logger.info(f"NotionClient initialized with API version {api_version}")
    
    async def create_page(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new page in Notion.
        
        Args:
            page_data: Page creation data following Notion API format
            
        Returns:
            Created page response data
            
        Raises:
            NotionApiError: If page creation fails
        """
        endpoint = "/pages"
        
        try:
            logger.info(f"Creating new page: {page_data.get('properties', {}).get('title', 'Unknown')}")
            response = await self.make_request("POST", endpoint, page_data)
            
            page_id = response.get('id', 'Unknown')
            page_url = response.get('url', 'Unknown')
            logger.info(f"Page created successfully: {page_id}, URL: {page_url}")
            
            return response
            
        except Exception as e:
            error_msg = f"Failed to create page: {e}"
            logger.error(error_msg)
            raise NotionApiError(error_msg)
    
    async def add_blocks_to_page(self, page_id: str, blocks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Add blocks to an existing page.
        
        Args:
            page_id: ID of the page to add blocks to
            blocks: List of block objects to add
            
        Returns:
            API response data
            
        Raises:
            NotionApiError: If adding blocks fails
        """
        if not blocks:
            logger.warning(f"No blocks provided for page {page_id}")
            return {"results": []}
        
        endpoint = f"/blocks/{page_id}/children"
        payload = {"children": blocks}
        
        try:
            logger.info(f"Adding {len(blocks)} blocks to page {page_id}")
            response = await self.make_request("PATCH", endpoint, payload)
            
            added_blocks = len(response.get('results', []))
            logger.info(f"Successfully added {added_blocks} blocks to page {page_id}")
            
            return response
            
        except Exception as e:
            error_msg = f"Failed to add blocks to page {page_id}: {e}"
            logger.error(error_msg)
            raise NotionApiError(error_msg)
    
    async def make_request(self, method: str, endpoint: str, 
                          data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make raw API request to Notion.
        
        Args:
            method: HTTP method (GET, POST, PATCH, etc.)
            endpoint: API endpoint (e.g., "/pages")
            data: Optional request data
            
        Returns:
            API response data
            
        Raises:
            NotionApiError: If request fails
        """
        url = f"{self.base_url}{endpoint}"
        
        logger.debug(f"Making {method} request to {endpoint}")
        
        timeout = aiohttp.ClientTimeout(total=30)
        
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                kwargs = {
                    'url': url,
                    'headers': self.headers
                }
                
                if data is not None:
                    kwargs['json'] = data
                
                async with session.request(method, **kwargs) as response:
                    response_text = await response.text()
                    
                    if response.status >= 400:
                        logger.error(f"Notion API error {response.status}: {response_text}")
                        raise NotionApiError(f"API request failed with status {response.status}: {response_text}")
                    
                    try:
                        return json.loads(response_text)
                    except json.JSONDecodeError:
                        logger.error(f"Invalid JSON response: {response_text}")
                        raise NotionApiError(f"Invalid JSON response from API")
                        
        except asyncio.TimeoutError:
            error_msg = f"Request to {endpoint} timed out"
            logger.error(error_msg)
            raise NotionApiError(error_msg)
        except Exception as e:
            error_msg = f"Request to {endpoint} failed: {e}"
            logger.error(error_msg)
            raise NotionApiError(error_msg)
    
    async def get_page(self, page_id: str) -> Dict[str, Any]:
        """
        Get page information.
        
        Args:
            page_id: ID of the page to retrieve
            
        Returns:
            Page data
        """
        endpoint = f"/pages/{page_id}"
        return await self.make_request("GET", endpoint)
    
    async def update_page(self, page_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update page properties.
        
        Args:
            page_id: ID of the page to update
            updates: Updates to apply
            
        Returns:
            Updated page data
        """
        endpoint = f"/pages/{page_id}"
        return await self.make_request("PATCH", endpoint, updates)
    
    async def get_blocks(self, page_id: str) -> Dict[str, Any]:
        """
        Get blocks from a page.
        
        Args:
            page_id: ID of the page to get blocks from
            
        Returns:
            Blocks data
        """
        endpoint = f"/blocks/{page_id}/children"
        return await self.make_request("GET", endpoint)
    
    async def test_connection(self) -> bool:
        """
        Test if the API connection is working.
        
        Returns:
            True if connection is successful, False otherwise
        """
        try:
            logger.info("Testing Notion API connection")
            response = await self.make_request("GET", "/users/me")
            
            user_name = response.get('name', 'Unknown')
            logger.info(f"Connection test successful - connected as: {user_name}")
            return True
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False