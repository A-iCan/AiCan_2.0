#!/usr/bin/env python3
"""
DevAge Notion Poller Service
Polls Notion API for workflow updates and queues them in Redis
"""

import asyncio
import json
import logging
import os
import signal
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis
import requests
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('notion_poller')

# Configuration
NOTION_TOKEN = os.getenv('NOTION_TOKEN', 'demo_token')
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
POLL_INTERVAL = int(os.getenv('POLL_INTERVAL', '30'))  # seconds
QUEUE_NAME = 'devage:notion_tasks'
DATABASE_ID = os.getenv('NOTION_DATABASE_ID', 'demo_database_id')
DEMO_MODE = os.getenv('DEMO_MODE', 'true').lower() == 'true'

@dataclass
class NotionTask:
    """Represents a task from Notion"""
    id: str
    title: str
    status: str
    priority: str
    description: str
    created_time: str
    last_edited_time: str
    
    def to_redis_payload(self) -> str:
        """Convert to JSON payload for Redis queue"""
        return json.dumps(asdict(self))

class NotionPoller:
    """Polls Notion API and queues tasks in Redis"""
    
    def __init__(self):
        self.redis_client = None
        self.running = False
        self.last_poll_time = None
        
    async def initialize(self):
        """Initialize Redis connection and validate configuration"""
        try:
            self.redis_client = redis.from_url(REDIS_URL, decode_responses=True)
            
            # Test Redis connection
            self.redis_client.ping()
            logger.info("Redis connection established")
            
            # Validate Notion configuration
            if DEMO_MODE:
                logger.info("Running in DEMO MODE - using mock Notion data")
            else:
                if not NOTION_TOKEN or NOTION_TOKEN == 'demo_token':
                    raise ValueError("NOTION_TOKEN environment variable is required for production mode")
                if not DATABASE_ID or DATABASE_ID == 'demo_database_id':
                    raise ValueError("NOTION_DATABASE_ID environment variable is required for production mode")
                
            logger.info(f"Notion poller initialized - polling every {POLL_INTERVAL}s")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            return False
    
    def query_notion_database(self) -> List[Dict[str, Any]]:
        """Query Notion database for tasks"""
        if DEMO_MODE:
            # Return mock data in demo mode
            return [
                {
                    "id": "demo-task-1",
                    "properties": {
                        "Title": {"title": [{"text": {"content": "DevAge Demo Task"}}]},
                        "Status": {"select": {"name": "In Progress"}},
                        "Priority": {"select": {"name": "High"}},
                        "Description": {"rich_text": [{"text": {"content": "Demo task for testing"}}]}
                    },
                    "created_time": datetime.now().isoformat(),
                    "last_edited_time": datetime.now().isoformat()
                }
            ]
        
        headers = {
            'Authorization': f'Bearer {NOTION_TOKEN}',
            'Content-Type': 'application/json',
            'Notion-Version': '2022-06-28'
        }
        
        url = f'https://api.notion.com/v1/databases/{DATABASE_ID}/query'
        
        # Build filter for recently updated items
        filter_payload = {}
        if self.last_poll_time:
            filter_payload = {
                "filter": {
                    "timestamp": "last_edited_time",
                    "last_edited_time": {
                        "after": self.last_poll_time
                    }
                }
            }
        
        try:
            response = requests.post(url, headers=headers, json=filter_payload, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return data.get('results', [])
            
        except requests.RequestException as e:
            logger.error(f"Failed to query Notion: {e}")
            return []
    
    def parse_notion_page(self, page: Dict[str, Any]) -> Optional[NotionTask]:
        """Parse a Notion page into a NotionTask"""
        try:
            properties = page.get('properties', {})
            
            # Extract title (assuming it's a title property named 'Name' or 'Title')
            title = ""
            for prop_name, prop_data in properties.items():
                if prop_data.get('type') == 'title':
                    titles = prop_data.get('title', [])
                    if titles:
                        title = titles[0].get('text', {}).get('content', '')
                    break
            
            # Extract status (assuming it's a select property named 'Status')
            status = ""
            if 'Status' in properties:
                status_prop = properties['Status'].get('select')
                if status_prop:
                    status = status_prop.get('name', '')
            
            # Extract priority (assuming it's a select property named 'Priority')
            priority = ""
            if 'Priority' in properties:
                priority_prop = properties['Priority'].get('select')
                if priority_prop:
                    priority = priority_prop.get('name', '')
            
            # Extract description from content (simplified)
            description = title  # Fallback to title if no description
            
            return NotionTask(
                id=page['id'],
                title=title or f"Untitled Task {page['id'][:8]}",
                status=status or 'Unknown',
                priority=priority or 'Medium',
                description=description,
                created_time=page.get('created_time', ''),
                last_edited_time=page.get('last_edited_time', '')
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Notion page: {e}")
            return None
    
    async def process_tasks(self, tasks: List[NotionTask]):
        """Process tasks and queue them in Redis"""
        if not tasks:
            logger.debug("No tasks to process")
            return
        
        queued_count = 0
        for task in tasks:
            try:
                # Add task to Redis queue
                payload = task.to_redis_payload()
                self.redis_client.rpush(QUEUE_NAME, payload)
                
                # Log task details
                logger.info(f"Queued task: {task.title} (ID: {task.id[:8]}, Status: {task.status})")
                queued_count += 1
                
            except Exception as e:
                logger.error(f"Failed to queue task {task.id}: {e}")
        
        if queued_count > 0:
            # Update queue metrics
            queue_size = self.redis_client.llen(QUEUE_NAME)
            logger.info(f"Queued {queued_count} tasks. Queue size: {queue_size}")
    
    async def poll_cycle(self):
        """Execute one polling cycle"""
        try:
            logger.debug("Starting poll cycle")
            
            # Query Notion for updates
            notion_pages = self.query_notion_database()
            logger.info(f"Found {len(notion_pages)} updated pages from Notion")
            
            # Parse pages into tasks
            tasks = []
            for page in notion_pages:
                task = self.parse_notion_page(page)
                if task:
                    tasks.append(task)
            
            logger.info(f"Parsed {len(tasks)} valid tasks")
            
            # Process and queue tasks
            await self.process_tasks(tasks)
            
            # Update last poll time
            self.last_poll_time = datetime.utcnow().isoformat()
            
            # Update Redis with polling stats
            stats = {
                'last_poll': self.last_poll_time,
                'pages_found': len(notion_pages),
                'tasks_parsed': len(tasks),
                'queue_size': self.redis_client.llen(QUEUE_NAME)
            }
            self.redis_client.set('devage:notion_poller:stats', json.dumps(stats), ex=3600)
            
        except Exception as e:
            logger.error(f"Error in poll cycle: {e}")
    
    async def run(self):
        """Main service loop"""
        self.running = True
        logger.info("Starting Notion poller service")
        
        while self.running:
            try:
                await self.poll_cycle()
                
                # Wait for next poll interval
                await asyncio.sleep(POLL_INTERVAL)
                
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                await asyncio.sleep(10)  # Wait before retrying
    
    def stop(self):
        """Stop the service"""
        logger.info("Stopping Notion poller service")
        self.running = False

# Global poller instance for signal handling
poller = None

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global poller
    logger.info(f"Received signal {signum}, shutting down...")
    if poller:
        poller.stop()

async def main():
    """Main entry point"""
    global poller
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Create and initialize poller
    poller = NotionPoller()
    
    if not await poller.initialize():
        logger.error("Failed to initialize poller")
        sys.exit(1)
    
    try:
        await poller.run()
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        logger.info("Notion poller service stopped")

if __name__ == '__main__':
    asyncio.run(main())