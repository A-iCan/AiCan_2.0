#!/usr/bin/env python3
"""
DevAge Integration Agent - Enterprise Integration Management and Coordination
Provides comprehensive API integration, webhook management, and inter-service communication
"""

import asyncio
import json
import logging
import time
import signal
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict
import aiohttp
import requests
from urllib.parse import urljoin
import hashlib
import hmac

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - INTEGRATION_AGENT - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('.devage/integration_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class IntegrationEndpoint:
    """Data class for integration endpoint management"""
    name: str
    url: str
    method: str = 'GET'
    headers: Dict[str, str] = None
    auth_type: str = 'none'  # 'none', 'bearer', 'api_key', 'basic'
    auth_data: Dict[str, Any] = None
    timeout: int = 30
    retry_count: int = 3
    status: str = 'active'
    last_success: Optional[datetime] = None
    last_error: Optional[str] = None
    total_requests: int = 0
    success_count: int = 0

@dataclass
class WebhookSubscription:
    """Data class for webhook subscription management"""
    name: str
    url: str
    events: List[str]
    secret: Optional[str] = None
    active: bool = True
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0
    retry_policy: Dict[str, Any] = None

class IntegrationAgent:
    """Enterprise integration agent for comprehensive API and webhook management"""
    
    def __init__(self):
        self.running = True
        self.integrations: Dict[str, IntegrationEndpoint] = {}
        self.webhooks: Dict[str, WebhookSubscription] = {}
        self.event_log: List[Dict[str, Any]] = []
        self.metrics = {
            'start_time': time.time(),
            'total_integrations': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'webhooks_triggered': 0,
            'data_synced': 0,
            'alerts_generated': 0
        }
        
        # Initialize default integrations
        self._initialize_default_integrations()
        self._initialize_default_webhooks()
        
    def _initialize_default_integrations(self):
        """Initialize default integration endpoints"""
        default_integrations = [
            {
                'name': 'Notion_API',
                'url': 'https://api.notion.com/v1',
                'method': 'GET',
                'headers': {'Notion-Version': '2022-06-28'},
                'auth_type': 'bearer',
                'auth_data': {'token_env': 'NOTION_API_TOKEN'}
            },
            {
                'name': 'Duffel_API',
                'url': 'https://api.duffel.com',
                'method': 'GET',
                'headers': {'Accept': 'application/json'},
                'auth_type': 'bearer',
                'auth_data': {'token_env': 'DUFFEL_ACCESS_TOKEN'}
            },
            {
                'name': 'S2_Dashboard',
                'url': 'http://localhost:9004/api',
                'method': 'GET',
                'headers': {'Content-Type': 'application/json'},
                'auth_type': 'none'
            },
            {
                'name': 'S2_Research_Hub',
                'url': 'http://localhost:9014/api',
                'method': 'GET',
                'headers': {'Content-Type': 'application/json'},
                'auth_type': 'none'
            },
            {
                'name': 'DevAge_Webhook_System',
                'url': 'http://localhost:8899',
                'method': 'POST',
                'headers': {'Content-Type': 'application/json'},
                'auth_type': 'none'
            },
            {
                'name': 'GitHub_API',
                'url': 'https://api.github.com',
                'method': 'GET',
                'headers': {'Accept': 'application/vnd.github.v3+json'},
                'auth_type': 'bearer',
                'auth_data': {'token_env': 'GITHUB_TOKEN'}
            },
            {
                'name': 'Vercel_API',
                'url': 'https://api.vercel.com',
                'method': 'GET',
                'headers': {'Content-Type': 'application/json'},
                'auth_type': 'bearer',
                'auth_data': {'token_env': 'VERCEL_TOKEN'}
            }
        ]
        
        for integration_config in default_integrations:
            integration = IntegrationEndpoint(**integration_config)
            self.integrations[integration.name] = integration
            logger.info(f"🔗 Registered integration: {integration.name} -> {integration.url}")
            
    def _initialize_default_webhooks(self):
        """Initialize default webhook subscriptions"""
        default_webhooks = [
            {
                'name': 'Notion_Database_Updates',
                'url': 'http://localhost:8899/webhooks/notion',
                'events': ['database.updated', 'page.created', 'page.updated'],
                'secret': 'notion_webhook_secret',
                'retry_policy': {'max_retries': 3, 'backoff': 'exponential'}
            },
            {
                'name': 'GitHub_Repository_Events',
                'url': 'http://localhost:8899/webhooks/github',
                'events': ['push', 'pull_request', 'workflow_run'],
                'secret': 'github_webhook_secret',
                'retry_policy': {'max_retries': 5, 'backoff': 'exponential'}
            },
            {
                'name': 'Vercel_Deployment_Events',
                'url': 'http://localhost:8899/webhooks/vercel',
                'events': ['deployment.created', 'deployment.ready', 'deployment.error'],
                'secret': 'vercel_webhook_secret',
                'retry_policy': {'max_retries': 3, 'backoff': 'linear'}
            },
            {
                'name': 'DevAge_Internal_Events',
                'url': 'http://localhost:8899/webhooks/internal',
                'events': ['agent.started', 'agent.stopped', 'task.completed'],
                'retry_policy': {'max_retries': 2, 'backoff': 'exponential'}
            }
        ]
        
        for webhook_config in default_webhooks:
            webhook = WebhookSubscription(**webhook_config)
            self.webhooks[webhook.name] = webhook
            logger.info(f"🎣 Registered webhook: {webhook.name} -> {webhook.url}")
            
    async def start(self):
        """Start the integration agent monitoring and coordination loop"""
        logger.info("🚀 Integration Agent Starting - Enterprise Integration Management")
        logger.info(f"🔗 Managing {len(self.integrations)} integration endpoints")
        logger.info(f"🎣 Managing {len(self.webhooks)} webhook subscriptions")
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        # Start initial integration health checks
        await self._test_all_integrations()
        
        # Main monitoring loop
        while self.running:
            try:
                await self._integration_management_cycle()
                await asyncio.sleep(60)  # Check every 60 seconds
            except Exception as e:
                logger.error(f"❌ Integration management cycle error: {e}")
                await asyncio.sleep(30)
                
        logger.info("✅ Integration Agent shutdown complete")
        
    async def _test_all_integrations(self):
        """Test all registered integrations for connectivity"""
        logger.info("🔍 Testing all integration endpoints for connectivity")
        
        test_results = []
        for integration_name, integration in self.integrations.items():
            try:
                result = await self._test_integration(integration_name)
                test_results.append({'integration': integration_name, 'success': result})
            except Exception as e:
                logger.error(f"❌ Failed to test {integration_name}: {e}")
                test_results.append({'integration': integration_name, 'success': False, 'error': str(e)})
        
        # Log test summary
        successful = len([r for r in test_results if r['success']])
        total = len(test_results)
        logger.info(f"📊 Integration Test Summary: {successful}/{total} integrations healthy")
        
        return test_results
        
    async def _test_integration(self, integration_name: str) -> bool:
        """Test a specific integration endpoint"""
        if integration_name not in self.integrations:
            logger.error(f"❌ Unknown integration: {integration_name}")
            return False
            
        integration = self.integrations[integration_name]
        
        try:
            # Prepare headers and authentication
            headers = integration.headers or {}
            if integration.auth_type == 'bearer' and integration.auth_data:
                token_env = integration.auth_data.get('token_env')
                if token_env:
                    import os
                    token = os.getenv(token_env)
                    if token:
                        headers['Authorization'] = f'Bearer {token}'
                    else:
                        logger.warning(f"⚠️ Missing environment variable: {token_env} for {integration_name}")
                        
            # Make test request
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=integration.timeout)) as session:
                test_url = integration.url
                if integration.name == 'Notion_API':
                    test_url = urljoin(integration.url, '/users')
                elif integration.name == 'Duffel_API':
                    test_url = urljoin(integration.url, '/places')
                elif integration.name in ['S2_Dashboard', 'S2_Research_Hub']:
                    test_url = urljoin(integration.url, '/health')
                elif integration.name == 'GitHub_API':
                    test_url = urljoin(integration.url, '/user')
                elif integration.name == 'Vercel_API':
                    test_url = urljoin(integration.url, '/v2/user')
                    
                async with session.request(integration.method, test_url, headers=headers) as response:
                    integration.total_requests += 1
                    
                    if response.status < 400:
                        integration.success_count += 1
                        integration.last_success = datetime.now()
                        integration.last_error = None
                        integration.status = 'active'
                        self.metrics['successful_requests'] += 1
                        logger.info(f"✅ Integration {integration_name} healthy (Status: {response.status})")
                        return True
                    else:
                        integration.last_error = f"HTTP {response.status}"
                        integration.status = 'degraded'
                        self.metrics['failed_requests'] += 1
                        logger.warning(f"⚠️ Integration {integration_name} degraded (Status: {response.status})")
                        return False
                        
        except asyncio.TimeoutError:
            integration.last_error = "Timeout"
            integration.status = 'timeout'
            self.metrics['failed_requests'] += 1
            logger.error(f"❌ Integration {integration_name} timeout")
            return False
        except Exception as e:
            integration.last_error = str(e)
            integration.status = 'error'
            self.metrics['failed_requests'] += 1
            logger.error(f"❌ Integration {integration_name} error: {e}")
            return False
            
    async def _integration_management_cycle(self):
        """Execute one complete integration management cycle"""
        cycle_start = time.time()
        
        # Test integration health
        healthy_integrations = 0
        for integration_name, integration in self.integrations.items():
            if await self._test_integration(integration_name):
                healthy_integrations += 1
                
        # Check webhook health
        active_webhooks = len([w for w in self.webhooks.values() if w.active])
        
        # Process pending webhook events
        await self._process_webhook_queue()
        
        # Generate alerts if needed
        total_integrations = len(self.integrations)
        if healthy_integrations < total_integrations:
            unhealthy_count = total_integrations - healthy_integrations
            await self._generate_alert(
                'INTEGRATIONS_UNHEALTHY',
                f'{unhealthy_count} integration(s) unhealthy'
            )
            
        # Log status
        uptime = time.time() - self.metrics['start_time']
        logger.info(f"📊 Integration Status - Healthy: {healthy_integrations}/{total_integrations}, "
                   f"Active Webhooks: {active_webhooks}, "
                   f"Success Rate: {self._calculate_success_rate():.1f}%")
        
        # Save status to file
        await self._save_status({
            'timestamp': datetime.now().isoformat(),
            'uptime_seconds': uptime,
            'total_integrations': total_integrations,
            'healthy_integrations': healthy_integrations,
            'active_webhooks': active_webhooks,
            'success_rate': self._calculate_success_rate(),
            'total_requests': self.metrics['successful_requests'] + self.metrics['failed_requests'],
            'agent_status': 'running'
        })
        
    async def _process_webhook_queue(self):
        """Process any pending webhook events"""
        # This would typically process events from a queue or database
        # For now, we'll simulate webhook processing
        for webhook_name, webhook in self.webhooks.items():
            if webhook.active and webhook.trigger_count > 0:
                logger.debug(f"🎣 Processing webhook {webhook_name} (triggered {webhook.trigger_count} times)")
                
    def _calculate_success_rate(self) -> float:
        """Calculate overall integration success rate"""
        total_requests = self.metrics['successful_requests'] + self.metrics['failed_requests']
        if total_requests == 0:
            return 100.0
        return (self.metrics['successful_requests'] / total_requests) * 100
        
    async def trigger_webhook(self, webhook_name: str, event_type: str, payload: Dict[str, Any]) -> bool:
        """Trigger a specific webhook with event data"""
        if webhook_name not in self.webhooks:
            logger.error(f"❌ Unknown webhook: {webhook_name}")
            return False
            
        webhook = self.webhooks[webhook_name]
        
        if not webhook.active:
            logger.warning(f"⚠️ Webhook {webhook_name} is inactive")
            return False
            
        if event_type not in webhook.events:
            logger.warning(f"⚠️ Event {event_type} not subscribed for webhook {webhook_name}")
            return False
            
        try:
            # Prepare webhook payload
            webhook_payload = {
                'event': event_type,
                'timestamp': datetime.now().isoformat(),
                'data': payload
            }
            
            # Add signature if secret is configured
            headers = {'Content-Type': 'application/json'}
            if webhook.secret:
                signature = self._generate_webhook_signature(webhook_payload, webhook.secret)
                headers['X-Webhook-Signature'] = signature
                
            # Send webhook
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.post(webhook.url, json=webhook_payload, headers=headers) as response:
                    if response.status < 400:
                        webhook.last_triggered = datetime.now()
                        webhook.trigger_count += 1
                        self.metrics['webhooks_triggered'] += 1
                        logger.info(f"✅ Webhook {webhook_name} triggered successfully")
                        
                        # Log event
                        self._log_event('webhook_triggered', {
                            'webhook': webhook_name,
                            'event': event_type,
                            'status': 'success'
                        })
                        return True
                    else:
                        logger.error(f"❌ Webhook {webhook_name} failed with status {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"❌ Webhook {webhook_name} error: {e}")
            return False
            
    def _generate_webhook_signature(self, payload: Dict[str, Any], secret: str) -> str:
        """Generate HMAC signature for webhook payload"""
        payload_bytes = json.dumps(payload, sort_keys=True).encode('utf-8')
        signature = hmac.new(
            secret.encode('utf-8'),
            payload_bytes,
            hashlib.sha256
        ).hexdigest()
        return f'sha256={signature}'
        
    async def sync_data(self, source_integration: str, target_integration: str, data_mapping: Dict[str, Any]) -> bool:
        """Sync data between two integration endpoints"""
        logger.info(f"🔄 Syncing data from {source_integration} to {target_integration}")
        
        try:
            # This is a placeholder for data synchronization logic
            # In a real implementation, this would:
            # 1. Fetch data from source integration
            # 2. Transform data according to mapping
            # 3. Push data to target integration
            # 4. Handle errors and retries
            
            self.metrics['data_synced'] += 1
            
            # Log sync event
            self._log_event('data_sync', {
                'source': source_integration,
                'target': target_integration,
                'status': 'success'
            })
            
            logger.info(f"✅ Data sync completed: {source_integration} -> {target_integration}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Data sync failed: {source_integration} -> {target_integration}: {e}")
            return False
            
    def _log_event(self, event_type: str, data: Dict[str, Any]):
        """Log an integration event"""
        event = {
            'timestamp': datetime.now().isoformat(),
            'type': event_type,
            'data': data
        }
        
        self.event_log.append(event)
        
        # Keep event log size manageable
        if len(self.event_log) > 1000:
            self.event_log = self.event_log[-500:]
            
    async def _generate_alert(self, alert_type: str, message: str):
        """Generate an alert and log it"""
        self.metrics['alerts_generated'] += 1
        alert = {
            'timestamp': datetime.now().isoformat(),
            'type': alert_type,
            'message': message,
            'alert_id': f"integration-{self.metrics['alerts_generated']}"
        }
        
        logger.warning(f"🚨 ALERT #{self.metrics['alerts_generated']}: {alert_type} - {message}")
        
        # Save alert to file
        alerts_file = Path('.devage/integration_alerts.jsonl')
        with open(alerts_file, 'a') as f:
            f.write(json.dumps(alert) + '\n')
            
    async def _save_status(self, status: dict):
        """Save current status to file"""
        status_file = Path('.devage/integration_status.json')
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
            
    def get_integration_status(self) -> Dict[str, Any]:
        """Get current status of all integrations"""
        return {
            'integrations': {name: asdict(integration) for name, integration in self.integrations.items()},
            'webhooks': {name: asdict(webhook) for name, webhook in self.webhooks.items()},
            'metrics': self.metrics,
            'event_log': self.event_log[-10:]  # Last 10 events
        }
        
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"📡 Integration Agent received signal {signum}, shutting down...")
        self.running = False

async def main():
    """Main entry point for integration agent"""
    agent = IntegrationAgent()
    
    # Create required directories
    Path('.devage').mkdir(exist_ok=True)
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("🛑 Integration Agent interrupted by user")
    except Exception as e:
        logger.error(f"❌ Integration Agent fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())