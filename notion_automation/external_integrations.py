"""
External Integrations for [A]iCan Notion Automation
Implements n8n, Zapier, Make, and API integrations
"""

from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
from abc import ABC, abstractmethod
import asyncio
import aiohttp
import json
import logging
from urllib.parse import urljoin

from database_schema import (
    Task, Project, Feature, PodcastVideo, Transcript,
    TaskStatus, ContentStatus, AutomationLog
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Interface Segregation: Specific interfaces for different integration types
class IWebhookIntegration(ABC):
    """Interface for webhook-based integrations"""
    
    @abstractmethod
    async def send_webhook(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Send webhook event"""
        pass
    
    @abstractmethod
    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming webhook"""
        pass


class IAPIIntegration(ABC):
    """Interface for API-based integrations"""
    
    @abstractmethod
    async def authenticate(self) -> bool:
        """Authenticate with external service"""
        pass
    
    @abstractmethod
    async def make_request(self, method: str, endpoint: str, 
                          data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make API request"""
        pass


class IWorkflowIntegration(ABC):
    """Interface for workflow automation platforms"""
    
    @abstractmethod
    async def trigger_workflow(self, workflow_id: str, 
                             data: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger a workflow"""
        pass
    
    @abstractmethod
    async def get_workflow_status(self, execution_id: str) -> Dict[str, Any]:
        """Get workflow execution status"""
        pass


# n8n Integration
class N8NIntegration(IWorkflowIntegration, IWebhookIntegration):
    """n8n workflow automation integration"""
    
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key
        self.session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={
                    "X-N8N-API-KEY": self.api_key,
                    "Content-Type": "application/json"
                }
            )
        return self.session
    
    async def trigger_workflow(self, workflow_id: str, 
                             data: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger an n8n workflow"""
        try:
            session = await self._get_session()
            url = urljoin(self.base_url, f"/webhook/{workflow_id}")
            
            async with session.post(url, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"n8n workflow {workflow_id} triggered successfully")
                    return {
                        "success": True,
                        "execution_id": result.get("executionId"),
                        "data": result
                    }
                else:
                    error_text = await response.text()
                    logger.error(f"n8n workflow trigger failed: {error_text}")
                    return {
                        "success": False,
                        "error": error_text
                    }
        except Exception as e:
            logger.error(f"n8n integration error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_workflow_status(self, execution_id: str) -> Dict[str, Any]:
        """Get n8n workflow execution status"""
        try:
            session = await self._get_session()
            url = urljoin(self.base_url, f"/executions/{execution_id}")
            
            async with session.get(url) as response:
                if response.status == 200:
                    result = await response.json()
                    return {
                        "success": True,
                        "status": result.get("status"),
                        "finished": result.get("finished"),
                        "data": result.get("data")
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Status code: {response.status}"
                    }
        except Exception as e:
            logger.error(f"n8n status check error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def send_webhook(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Send webhook to n8n"""
        webhook_id = event.get("webhook_id")
        return await self.trigger_workflow(webhook_id, event.get("data", {}))
    
    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process webhook from n8n"""
        # Process n8n webhook payload
        return {
            "success": True,
            "processed": True,
            "workflow_id": payload.get("workflowId"),
            "execution_id": payload.get("executionId")
        }
    
    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


# Zapier Integration
class ZapierIntegration(IWebhookIntegration):
    """Zapier automation integration"""
    
    def __init__(self, webhook_urls: Dict[str, str]):
        self.webhook_urls = webhook_urls  # Map of trigger names to webhook URLs
        self.session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={"Content-Type": "application/json"}
            )
        return self.session
    
    async def send_webhook(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Send webhook to Zapier"""
        trigger_name = event.get("trigger")
        webhook_url = self.webhook_urls.get(trigger_name)
        
        if not webhook_url:
            return {
                "success": False,
                "error": f"No webhook URL configured for trigger: {trigger_name}"
            }
        
        try:
            session = await self._get_session()
            
            async with session.post(webhook_url, json=event.get("data", {})) as response:
                if response.status in [200, 201]:
                    logger.info(f"Zapier webhook sent for trigger: {trigger_name}")
                    return {
                        "success": True,
                        "trigger": trigger_name,
                        "status": response.status
                    }
                else:
                    error_text = await response.text()
                    logger.error(f"Zapier webhook failed: {error_text}")
                    return {
                        "success": False,
                        "error": error_text
                    }
        except Exception as e:
            logger.error(f"Zapier integration error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def receive_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process webhook from Zapier"""
        # Process Zapier webhook payload
        return {
            "success": True,
            "processed": True,
            "zap_id": payload.get("zap_id"),
            "data": payload.get("data")
        }
    
    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


# Make (Integromat) Integration
class MakeIntegration(IWorkflowIntegration, IAPIIntegration):
    """Make (formerly Integromat) integration"""
    
    def __init__(self, api_key: str, team_id: str):
        self.api_key = api_key
        self.team_id = team_id
        self.base_url = "https://eu1.make.com/api/v2"
        self.session = None
        self.authenticated = False
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Token {self.api_key}",
                    "Content-Type": "application/json"
                }
            )
        return self.session
    
    async def authenticate(self) -> bool:
        """Authenticate with Make API"""
        try:
            session = await self._get_session()
            url = f"{self.base_url}/users/me"
            
            async with session.get(url) as response:
                if response.status == 200:
                    self.authenticated = True
                    logger.info("Make authentication successful")
                    return True
                else:
                    logger.error(f"Make authentication failed: {response.status}")
                    return False
        except Exception as e:
            logger.error(f"Make authentication error: {str(e)}")
            return False
    
    async def make_request(self, method: str, endpoint: str, 
                          data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make API request to Make"""
        if not self.authenticated:
            await self.authenticate()
        
        try:
            session = await self._get_session()
            url = f"{self.base_url}/{endpoint}"
            
            kwargs = {"json": data} if data else {}
            
            async with session.request(method, url, **kwargs) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    return {
                        "success": True,
                        "data": result
                    }
                else:
                    error_text = await response.text()
                    return {
                        "success": False,
                        "error": error_text,
                        "status": response.status
                    }
        except Exception as e:
            logger.error(f"Make API request error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def trigger_workflow(self, workflow_id: str, 
                             data: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger a Make scenario"""
        endpoint = f"scenarios/{workflow_id}/run"
        result = await self.make_request("POST", endpoint, data)
        
        if result.get("success"):
            logger.info(f"Make scenario {workflow_id} triggered")
            return {
                "success": True,
                "execution_id": result["data"].get("executionId"),
                "data": result["data"]
            }
        else:
            return result
    
    async def get_workflow_status(self, execution_id: str) -> Dict[str, Any]:
        """Get Make scenario execution status"""
        endpoint = f"executions/{execution_id}"
        return await self.make_request("GET", endpoint)
    
    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


# GitHub Integration
class GitHubIntegration(IAPIIntegration):
    """GitHub API integration for development workflows"""
    
    def __init__(self, token: str, owner: str, repo: str):
        self.token = token
        self.owner = owner
        self.repo = repo
        self.base_url = "https://api.github.com"
        self.session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"token {self.token}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json"
                }
            )
        return self.session
    
    async def authenticate(self) -> bool:
        """Verify GitHub authentication"""
        try:
            session = await self._get_session()
            url = f"{self.base_url}/user"
            
            async with session.get(url) as response:
                if response.status == 200:
                    logger.info("GitHub authentication successful")
                    return True
                else:
                    logger.error(f"GitHub authentication failed: {response.status}")
                    return False
        except Exception as e:
            logger.error(f"GitHub authentication error: {str(e)}")
            return False
    
    async def make_request(self, method: str, endpoint: str, 
                          data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make GitHub API request"""
        try:
            session = await self._get_session()
            url = f"{self.base_url}/{endpoint}"
            
            kwargs = {"json": data} if data else {}
            
            async with session.request(method, url, **kwargs) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    return {
                        "success": True,
                        "data": result
                    }
                else:
                    error_text = await response.text()
                    return {
                        "success": False,
                        "error": error_text,
                        "status": response.status
                    }
        except Exception as e:
            logger.error(f"GitHub API request error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_issue_from_task(self, task: Task) -> Dict[str, Any]:
        """Create GitHub issue from Notion task"""
        issue_data = {
            "title": task.title,
            "body": f"{task.description}\n\n---\nNotion Task ID: {task.id}",
            "labels": ["from-notion"]
        }
        
        if task.assignee:
            # You might need to map Notion users to GitHub usernames
            issue_data["assignees"] = [task.assignee]
        
        endpoint = f"repos/{self.owner}/{self.repo}/issues"
        result = await self.make_request("POST", endpoint, issue_data)
        
        if result.get("success"):
            logger.info(f"GitHub issue created for task: {task.title}")
            return {
                "success": True,
                "issue_number": result["data"]["number"],
                "issue_url": result["data"]["html_url"]
            }
        else:
            return result
    
    async def update_task_from_pr(self, pr_data: Dict[str, Any], 
                                  notion_client: Any) -> Dict[str, Any]:
        """Update Notion task based on GitHub PR"""
        # Extract Notion task ID from PR description
        import re
        task_id_match = re.search(r"Notion Task ID: ([\w-]+)", 
                                  pr_data.get("body", ""))
        
        if not task_id_match:
            return {
                "success": False,
                "error": "No Notion task ID found in PR"
            }
        
        task_id = task_id_match.group(1)
        
        # Determine new status based on PR state
        pr_state = pr_data.get("state")
        pr_merged = pr_data.get("merged")
        
        if pr_merged:
            new_status = TaskStatus.COMPLETED
        elif pr_state == "open":
            new_status = TaskStatus.IN_PROGRESS
        else:
            new_status = TaskStatus.BLOCKED
        
        # Update task in Notion
        await notion_client.update_page(
            page_id=task_id,
            properties={
                "Status": {"select": {"name": new_status.value}},
                "GitHub PR": {"url": pr_data.get("html_url")}
            }
        )
        
        return {
            "success": True,
            "task_id": task_id,
            "new_status": new_status.value
        }
    
    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


# Speech-to-Text Integration
class SpeechToTextIntegration(IAPIIntegration):
    """Integration for speech-to-text services"""
    
    def __init__(self, api_key: str, service: str = "whisper"):
        self.api_key = api_key
        self.service = service
        self.session = None
        
        if service == "whisper":
            self.base_url = "https://api.openai.com/v1"
        else:
            raise ValueError(f"Unsupported STT service: {service}")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session"""
        if not self.session:
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            self.session = aiohttp.ClientSession(headers=headers)
        return self.session
    
    async def authenticate(self) -> bool:
        """Verify API authentication"""
        # OpenAI doesn't have a specific auth endpoint
        # We'll consider it authenticated if we have an API key
        return bool(self.api_key)
    
    async def make_request(self, method: str, endpoint: str, 
                          data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make API request"""
        try:
            session = await self._get_session()
            url = f"{self.base_url}/{endpoint}"
            
            if method == "POST" and data:
                # For file uploads, use FormData
                form_data = aiohttp.FormData()
                for key, value in data.items():
                    form_data.add_field(key, value)
                
                async with session.post(url, data=form_data) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            "success": True,
                            "data": result
                        }
                    else:
                        error_text = await response.text()
                        return {
                            "success": False,
                            "error": error_text
                        }
            else:
                async with session.request(method, url, json=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            "success": True,
                            "data": result
                        }
                    else:
                        error_text = await response.text()
                        return {
                            "success": False,
                            "error": error_text
                        }
        except Exception as e:
            logger.error(f"STT API request error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def transcribe_audio(self, audio_url: str) -> Dict[str, Any]:
        """Transcribe audio file to text"""
        try:
            # Download audio file
            async with aiohttp.ClientSession() as session:
                async with session.get(audio_url) as response:
                    if response.status != 200:
                        return {
                            "success": False,
                            "error": f"Failed to download audio: {response.status}"
                        }
                    
                    audio_data = await response.read()
            
            # Send to transcription service
            if self.service == "whisper":
                result = await self.make_request(
                    "POST",
                    "audio/transcriptions",
                    {
                        "file": audio_data,
                        "model": "whisper-1"
                    }
                )
                
                if result.get("success"):
                    return {
                        "success": True,
                        "transcript": result["data"]["text"],
                        "confidence": 0.95  # Whisper doesn't provide confidence
                    }
                else:
                    return result
            
        except Exception as e:
            logger.error(f"Transcription error: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def close(self):
        """Close HTTP session"""
        if self.session:
            await self.session.close()


# Integration Manager (Dependency Inversion)
class ExternalIntegrationManager:
    """Manages all external integrations"""
    
    def __init__(self, notion_client: Any, config: Dict[str, Any]):
        self.notion_client = notion_client
        self.integrations: Dict[str, Any] = {}
        self.config = config
        
        self._initialize_integrations()
    
    def _initialize_integrations(self):
        """Initialize configured integrations"""
        # n8n
        if self.config.get("n8n"):
            self.integrations["n8n"] = N8NIntegration(
                base_url=self.config["n8n"]["base_url"],
                api_key=self.config["n8n"]["api_key"]
            )
        
        # Zapier
        if self.config.get("zapier"):
            self.integrations["zapier"] = ZapierIntegration(
                webhook_urls=self.config["zapier"]["webhooks"]
            )
        
        # Make
        if self.config.get("make"):
            self.integrations["make"] = MakeIntegration(
                api_key=self.config["make"]["api_key"],
                team_id=self.config["make"]["team_id"]
            )
        
        # GitHub
        if self.config.get("github"):
            self.integrations["github"] = GitHubIntegration(
                token=self.config["github"]["token"],
                owner=self.config["github"]["owner"],
                repo=self.config["github"]["repo"]
            )
        
        # Speech-to-Text
        if self.config.get("stt"):
            self.integrations["stt"] = SpeechToTextIntegration(
                api_key=self.config["stt"]["api_key"],
                service=self.config["stt"].get("service", "whisper")
            )
    
    async def process_media_upload(self, media: PodcastVideo) -> Dict[str, Any]:
        """Process new media upload through STT integration"""
        if "stt" not in self.integrations:
            return {
                "success": False,
                "error": "Speech-to-text integration not configured"
            }
        
        stt = self.integrations["stt"]
        
        # Transcribe audio
        result = await stt.transcribe_audio(media.url)
        
        if result.get("success"):
            # Create transcript in Notion
            transcript = Transcript(
                id=f"transcript_{datetime.now().timestamp()}",
                media_id=media.id,
                content=result["transcript"],
                word_count=len(result["transcript"].split()),
                confidence_score=result["confidence"],
                generated_at=datetime.now(),
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            # Save to Notion
            await self.notion_client.create_page(
                database_id="transcripts_db",
                properties=transcript.to_notion_properties()
            )
            
            # Update media status
            await self.notion_client.update_page(
                page_id=media.id,
                properties={
                    "Status": {"select": {"name": ContentStatus.TRANSCRIPT_READY.value}},
                    "Transcript": {"relation": [{"id": transcript.id}]}
                }
            )
            
            logger.info(f"Transcript created for media: {media.title}")
            
            return {
                "success": True,
                "transcript_id": transcript.id,
                "word_count": transcript.word_count
            }
        else:
            return result
    
    async def sync_github_issues(self) -> Dict[str, Any]:
        """Sync tasks with GitHub issues"""
        if "github" not in self.integrations:
            return {
                "success": False,
                "error": "GitHub integration not configured"
            }
        
        github = self.integrations["github"]
        
        # Get unsynced tasks
        tasks = await self.notion_client.query_database(
            database_id="tasks_db",
            filter={
                "and": [
                    {"property": "GitHub Issue", "url": {"is_empty": True}},
                    {"property": "Status", "select": {"does_not_equal": "Completed"}}
                ]
            }
        )
        
        synced_count = 0
        errors = []
        
        for task_data in tasks:
            task = Task(
                id=task_data["id"],
                title=task_data["properties"]["Title"]["title"][0]["text"]["content"],
                description=task_data["properties"]["Description"]["rich_text"][0]["text"]["content"],
                feature_id="",
                assignee="",
                status=TaskStatus.NOT_STARTED,
                due_date=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            result = await github.create_issue_from_task(task)
            
            if result.get("success"):
                # Update task with GitHub issue link
                await self.notion_client.update_page(
                    page_id=task.id,
                    properties={
                        "GitHub Issue": {"url": result["issue_url"]}
                    }
                )
                synced_count += 1
            else:
                errors.append({
                    "task_id": task.id,
                    "error": result.get("error")
                })
        
        return {
            "success": True,
            "synced_tasks": synced_count,
            "errors": errors
        }
    
    async def trigger_deployment_workflow(self, project_id: str) -> Dict[str, Any]:
        """Trigger deployment workflow via n8n"""
        if "n8n" not in self.integrations:
            return {
                "success": False,
                "error": "n8n integration not configured"
            }
        
        n8n = self.integrations["n8n"]
        
        # Get project details
        project = await self.notion_client.get_page(project_id)
        
        # Trigger deployment workflow
        result = await n8n.trigger_workflow(
            workflow_id="deployment_workflow",
            data={
                "project_id": project_id,
                "project_name": project["properties"]["Name"]["title"][0]["text"]["content"],
                "environment": "production",
                "timestamp": datetime.now().isoformat()
            }
        )
        
        if result.get("success"):
            # Log deployment
            await self.notion_client.create_page(
                database_id="automation_logs_db",
                properties={
                    "Automation": {"title": [{"text": {"content": "Deployment Workflow"}}]},
                    "Trigger": {"select": {"name": "Manual"}},
                    "Action": {"select": {"name": "Deploy"}},
                    "Status": {"select": {"name": "In Progress"}},
                    "Entities": {"multi_select": [{"name": project_id}]},
                    "Execution Time (ms)": {"number": 0},
                    "Created": {"date": {"start": datetime.now().isoformat()}},
                    "Updated": {"date": {"start": datetime.now().isoformat()}}
                }
            )
            
            return {
                "success": True,
                "execution_id": result["execution_id"],
                "workflow": "deployment_workflow"
            }
        else:
            return result
    
    async def close_all(self):
        """Close all integration connections"""
        for name, integration in self.integrations.items():
            if hasattr(integration, "close"):
                await integration.close()
                logger.info(f"Closed {name} integration")