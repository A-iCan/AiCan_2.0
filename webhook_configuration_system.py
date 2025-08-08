import os
#!/usr/bin/env python3
"""
Advanced Webhook Configuration System for n8n Integration
Production-ready webhook management with security and monitoring
"""

import asyncio
import json
import logging
import hashlib
import hmac
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import aiohttp
from aiohttp import web
import ssl
import jwt
from pathlib import Path
import yaml

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ========== Configuration Classes ==========

@dataclass
class WebhookConfig:
    """Webhook configuration"""
    id: str
    name: str
    path: str
    methods: List[str] = field(default_factory=lambda: ['POST'])
    authentication: Optional[str] = None  # 'signature', 'bearer', 'basic', None
    secret: Optional[str] = None
    timeout: int = 30
    retry_attempts: int = 3
    rate_limit: int = 100  # requests per minute
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class WebhookEvent:
    """Webhook event data"""
    id: str
    webhook_id: str
    timestamp: datetime
    method: str
    headers: Dict[str, str]
    body: Dict[str, Any]
    source_ip: str
    authenticated: bool = False
    processed: bool = False
    error: Optional[str] = None

class WebhookStatus(Enum):
    """Webhook processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"

# ========== Security Components ==========

class WebhookSecurity:
    """Advanced webhook security management"""
    
    @staticmethod
    def validate_signature(payload: bytes, signature: str, secret: str) -> bool:
        """Validate webhook signature"""
        try:
            # Support GitHub-style signatures
            if signature.startswith('sha256='):
                expected = hmac.new(
                    secret.encode(),
                    payload,
                    hashlib.sha256
                ).hexdigest()
                return hmac.compare_digest(f'sha256={expected}', signature)
            
            # Support simple HMAC
            expected = hmac.new(
                secret.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(expected, signature)
            
        except Exception as e:
            logger.error(f"Signature validation error: {e}")
            return False
    
    @staticmethod
    def validate_bearer_token(token: str, secret: str) -> bool:
        """Validate bearer token"""
        try:
            # Simple token comparison
            if secret:
                return hmac.compare_digest(token, secret)
            return False
        except Exception:
            return False
    
    @staticmethod
    def validate_jwt_token(token: str, secret: str) -> Optional[Dict[str, Any]]:
        """Validate JWT token"""
        try:
            payload = jwt.decode(token, secret, algorithms=['HS256'])
            return payload
        except jwt.InvalidTokenError:
            return None
    
    @staticmethod
    def is_rate_limited(client_ip: str, limit: int, window: int = 60) -> bool:
        """Check if client is rate limited"""
        # Simple in-memory rate limiting
        # In production, use Redis or similar
        current_time = datetime.now()
        
        if not hasattr(WebhookSecurity, '_rate_limits'):
            WebhookSecurity._rate_limits = {}
            
        if client_ip not in WebhookSecurity._rate_limits:
            WebhookSecurity._rate_limits[client_ip] = []
            
        # Clean old entries
        cutoff = current_time - timedelta(seconds=window)
        WebhookSecurity._rate_limits[client_ip] = [
            timestamp for timestamp in WebhookSecurity._rate_limits[client_ip]
            if timestamp > cutoff
        ]
        
        # Check limit
        if len(WebhookSecurity._rate_limits[client_ip]) >= limit:
            return True
            
        # Add current request
        WebhookSecurity._rate_limits[client_ip].append(current_time)
        return False

# ========== Webhook Server ==========

class WebhookServer:
    """Advanced webhook server with security and monitoring"""
    
    def __init__(self, config_file: str = 'webhook_config.yaml'):
        self.webhooks: Dict[str, WebhookConfig] = {}
        self.handlers: Dict[str, Callable] = {}
        self.events: List[WebhookEvent] = []
        self.app = web.Application()
        self.config_file = config_file
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'rate_limited_requests': 0
        }
        
        # Setup routes
        self.app.router.add_route('*', '/webhook/{webhook_id}', self.handle_webhook)
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/metrics', self.get_metrics)
        self.app.router.add_get('/webhooks', self.list_webhooks)
        
    def load_config(self):
        """Load webhook configurations"""
        try:
            with open(self.config_file, 'r') as f:
                config_data = yaml.safe_load(f)
                
            for webhook_data in config_data.get('webhooks', []):
                webhook_config = WebhookConfig(**webhook_data)
                self.webhooks[webhook_config.id] = webhook_config
                logger.info(f"Loaded webhook config: {webhook_config.name}")
                
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_file} not found, using defaults")
            self.create_default_config()
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            
    def create_default_config(self):
        """Create default webhook configurations"""
        default_webhooks = [
            WebhookConfig(
                id='aican_orchestration',
                name='AiCan Agent Orchestration',
                path='/orchestration',
                authentication='signature',
                os.getenv("SECRET", "default_value")
            ),
            WebhookConfig(
                id='data_sync',
                name='Data Synchronization',
                path='/data-sync',
                authentication='bearer',
                os.getenv("SECRET", "default_value")
            ),
            WebhookConfig(
                id='notification',
                name='Notification System',
                path='/notify',
                methods=['POST', 'PUT'],
                rate_limit=200
            )
        ]
        
        for webhook in default_webhooks:
            self.webhooks[webhook.id] = webhook
            
    def register_handler(self, webhook_id: str, handler: Callable):
        """Register a handler for a webhook"""
        self.handlers[webhook_id] = handler
        logger.info(f"Registered handler for webhook: {webhook_id}")
        
    async def handle_webhook(self, request: web.Request) -> web.Response:
        """Handle incoming webhook requests"""
        webhook_id = request.match_info['webhook_id']
        
        # Update metrics
        self.metrics['total_requests'] += 1
        
        # Get client IP
        client_ip = request.remote
        if 'X-Forwarded-For' in request.headers:
            client_ip = request.headers['X-Forwarded-For'].split(',')[0].strip()
            
        # Find webhook configuration
        webhook_config = None
        for config in self.webhooks.values():
            if webhook_id in config.path or config.id == webhook_id:
                webhook_config = config
                break
                
        if not webhook_config:
            self.metrics['failed_requests'] += 1
            return web.json_response(
                {'error': 'Webhook not found'},
                status=404
            )
            
        # Check if webhook is enabled
        if not webhook_config.enabled:
            self.metrics['failed_requests'] += 1
            return web.json_response(
                {'error': 'Webhook disabled'},
                status=403
            )
            
        # Check rate limiting
        if WebhookSecurity.is_rate_limited(client_ip, webhook_config.rate_limit):
            self.metrics['rate_limited_requests'] += 1
            return web.json_response(
                {'error': 'Rate limit exceeded'},
                status=429
            )
            
        # Check method
        if request.method not in webhook_config.methods:
            self.metrics['failed_requests'] += 1
            return web.json_response(
                {'error': f'Method {request.method} not allowed'},
                status=405
            )
            
        try:
            # Read request body
            body_bytes = await request.read()
            
            # Parse JSON body if possible
            try:
                body_json = json.loads(body_bytes.decode('utf-8'))
            except:
                body_json = {'raw_body': body_bytes.decode('utf-8', errors='ignore')}
                
            # Create webhook event
            event = WebhookEvent(
                id=f"event_{int(datetime.now().timestamp())}",
                webhook_id=webhook_config.id,
                timestamp=datetime.now(),
                method=request.method,
                headers=dict(request.headers),
                body=body_json,
                source_ip=client_ip
            )
            
            # Authenticate request
            authenticated = await self.authenticate_request(
                request, body_bytes, webhook_config
            )
            event.authenticated = authenticated
            
            if webhook_config.authentication and not authenticated:
                self.metrics['failed_requests'] += 1
                return web.json_response(
                    {'error': 'Authentication failed'},
                    status=401
                )
                
            # Process webhook
            result = await self.process_webhook(event, webhook_config)
            
            # Store event
            self.events.append(event)
            
            # Limit event history
            if len(self.events) > 1000:
                self.events = self.events[-1000:]
                
            self.metrics['successful_requests'] += 1
            
            return web.json_response({
                'status': 'success',
                'event_id': event.id,
                'processed_at': event.timestamp.isoformat(),
                'result': result
            })
            
        except Exception as e:
            logger.error(f"Webhook processing error: {e}")
            self.metrics['failed_requests'] += 1
            
            return web.json_response(
                {'error': 'Internal server error'},
                status=500
            )
            
    async def authenticate_request(
        self,
        request: web.Request,
        body_bytes: bytes,
        config: WebhookConfig
    ) -> bool:
        """Authenticate webhook request"""
        
        if not config.authentication:
            return True
            
        if config.authentication == 'signature':
            signature = request.headers.get('X-Hub-Signature-256') or \
                       request.headers.get('X-Signature') or \
                       request.headers.get('Signature')
                       
            if not signature or not config.secret:
                return False
                
            return WebhookSecurity.validate_signature(
                body_bytes, signature, config.secret
            )
            
        elif config.authentication == 'bearer':
            auth_header = request.headers.get('Authorization', '')
            if not auth_header.startswith('Bearer '):
                return False
                
            token = auth_header[7:]  # Remove 'Bearer '
            return WebhookSecurity.validate_bearer_token(token, config.secret)
            
        elif config.authentication == 'jwt':
            auth_header = request.headers.get('Authorization', '')
            if not auth_header.startswith('Bearer '):
                return False
                
            token = auth_header[7:]
            payload = WebhookSecurity.validate_jwt_token(token, config.secret)
            return payload is not None
            
        return False
        
    async def process_webhook(
        self,
        event: WebhookEvent,
        config: WebhookConfig
    ) -> Dict[str, Any]:
        """Process webhook event"""
        
        event.processed = True
        
        # Call registered handler if available
        if config.id in self.handlers:
            try:
                handler = self.handlers[config.id]
                result = await handler(event)
                return result
            except Exception as e:
                event.error = str(e)
                logger.error(f"Handler error for {config.id}: {e}")
                raise
                
        # Default processing based on webhook type
        if 'orchestration' in config.name.lower():
            return await self.handle_orchestration_webhook(event)
        elif 'data' in config.name.lower():
            return await self.handle_data_webhook(event)
        elif 'notification' in config.name.lower():
            return await self.handle_notification_webhook(event)
        else:
            return {'message': 'Webhook received and processed successfully'}
            
    async def handle_orchestration_webhook(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle agent orchestration webhook"""
        
        task = event.body.get('task', '')
        priority = event.body.get('priority', 'medium')
        
        # Simulate orchestration processing
        agents_selected = []
        
        if 'code' in task.lower():
            agents_selected.append('code_agent')
        if 'data' in task.lower():
            agents_selected.append('data_agent')
        if 'test' in task.lower():
            agents_selected.append('test_agent')
            
        if not agents_selected:
            agents_selected = ['general_agent']
            
        return {
            'orchestration_id': f"orch_{int(datetime.now().timestamp())}",
            'task': task,
            'priority': priority,
            'agents_selected': agents_selected,
            'estimated_duration': len(task) * 5,  # Simple estimation
            'status': 'queued'
        }
        
    async def handle_data_webhook(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle data synchronization webhook"""
        
        data_source = event.body.get('source', 'unknown')
        records = event.body.get('records', [])
        
        return {
            'sync_id': f"sync_{int(datetime.now().timestamp())}",
            'source': data_source,
            'records_received': len(records) if isinstance(records, list) else 1,
            'processing_status': 'started',
            'estimated_completion': (datetime.now() + timedelta(minutes=5)).isoformat()
        }
        
    async def handle_notification_webhook(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle notification webhook"""
        
        message = event.body.get('message', '')
        channel = event.body.get('channel', 'default')
        priority = event.body.get('priority', 'normal')
        
        return {
            'notification_id': f"notif_{int(datetime.now().timestamp())}",
            'message': message,
            'channel': channel,
            'priority': priority,
            'delivery_status': 'queued',
            'scheduled_delivery': datetime.now().isoformat()
        }
        
    async def health_check(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        return web.json_response({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'webhooks_configured': len(self.webhooks),
            'webhooks_enabled': len([w for w in self.webhooks.values() if w.enabled]),
            'total_events': len(self.events),
            'uptime': 'running'
        })
        
    async def get_metrics(self, request: web.Request) -> web.Response:
        """Get webhook metrics"""
        
        # Calculate success rate
        success_rate = 0
        if self.metrics['total_requests'] > 0:
            success_rate = self.metrics['successful_requests'] / self.metrics['total_requests']
            
        # Recent events statistics
        recent_events = [
            e for e in self.events
            if e.timestamp > datetime.now() - timedelta(hours=1)
        ]
        
        return web.json_response({
            'metrics': self.metrics,
            'success_rate': success_rate,
            'recent_events': len(recent_events),
            'webhook_status': {
                webhook_id: {
                    'enabled': config.enabled,
                    'path': config.path,
                    'methods': config.methods,
                    'authentication': config.authentication is not None
                }
                for webhook_id, config in self.webhooks.items()
            }
        })
        
    async def list_webhooks(self, request: web.Request) -> web.Response:
        """List all configured webhooks"""
        return web.json_response({
            'webhooks': [
                {
                    'id': config.id,
                    'name': config.name,
                    'path': config.path,
                    'methods': config.methods,
                    'enabled': config.enabled,
                    'authentication': config.authentication is not None,
                    'rate_limit': config.rate_limit
                }
                for config in self.webhooks.values()
            ]
        })
        
    async def start_server(self, host: str = '0.0.0.0', port: int = 8080):
        """Start the webhook server"""
        logger.info(f"Starting webhook server on {host}:{port}")
        
        # Load configuration
        self.load_config()
        
        # Create runner
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        # Create site
        site = web.TCPSite(runner, host, port)
        await site.start()
        
        logger.info(f"Webhook server started with {len(self.webhooks)} webhooks configured")
        return runner

# ========== N8n Integration Client ==========

class N8nIntegrationClient:
    """Enhanced n8n integration client with webhook management"""
    
    def __init__(self, n8n_url: str = 'http://localhost:5678', api_key: str = ''):
        self.n8n_url = n8n_url
        self.api_key = api_key
        self.session: Optional[aiohttp.ClientSession] = None
        self.webhook_server: Optional[WebhookServer] = None
        
    async def __aenter__(self):
        headers = {'X-N8N-API-KEY': self.api_key} if self.api_key else {}
        self.session = aiohttp.ClientSession(headers=headers)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
            
    async def setup_webhook_server(self, port: int = 8080) -> WebhookServer:
        """Setup and configure webhook server"""
        self.webhook_server = WebhookServer()
        
        # Register handlers for different webhook types
        self.webhook_server.register_handler(
            'aican_orchestration',
            self.handle_orchestration_event
        )
        
        self.webhook_server.register_handler(
            'data_sync',
            self.handle_data_sync_event
        )
        
        # Start server
        await self.webhook_server.start_server(port=port)
        return self.webhook_server
        
    async def handle_orchestration_event(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle orchestration events and forward to n8n"""
        
        # Process the orchestration request
        result = await self.webhook_server.handle_orchestration_webhook(event)
        
        # Forward to n8n workflow if configured
        try:
            workflow_id = await self.find_workflow_by_name('Agent Orchestration')
            if workflow_id:
                n8n_result = await self.execute_workflow(workflow_id, event.body)
                result['n8n_execution'] = n8n_result
        except Exception as e:
            logger.error(f"n8n forwarding error: {e}")
            result['n8n_error'] = str(e)
            
        return result
        
    async def handle_data_sync_event(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle data sync events"""
        
        result = await self.webhook_server.handle_data_webhook(event)
        
        # Forward to data processing workflow
        try:
            workflow_id = await self.find_workflow_by_name('Data Processing')
            if workflow_id:
                n8n_result = await self.execute_workflow(workflow_id, event.body)
                result['n8n_execution'] = n8n_result
        except Exception as e:
            logger.error(f"Data sync n8n error: {e}")
            result['n8n_error'] = str(e)
            
        return result
        
    async def find_workflow_by_name(self, name: str) -> Optional[str]:
        """Find workflow ID by name"""
        try:
            async with self.session.get(f"{self.n8n_url}/api/v1/workflows") as response:
                if response.status == 200:
                    data = await response.json()
                    workflows = data.get('data', [])
                    
                    for workflow in workflows:
                        if name.lower() in workflow.get('name', '').lower():
                            return workflow.get('id')
        except Exception as e:
            logger.error(f"Error finding workflow: {e}")
            
        return None
        
    async def execute_workflow(self, workflow_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute n8n workflow"""
        try:
            async with self.session.post(
                f"{self.n8n_url}/api/v1/workflows/{workflow_id}/execute",
                json={'data': data}
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"n8n execution failed: {error_text}")
        except Exception as e:
            logger.error(f"Workflow execution error: {e}")
            raise
            
    async def create_webhook_workflow(self, webhook_config: WebhookConfig) -> Optional[str]:
        """Create n8n workflow that responds to webhooks"""
        
        workflow_data = {
            'name': f"Webhook Handler: {webhook_config.name}",
            'nodes': [
                {
                    'id': 'webhook_trigger',
                    'name': 'Webhook Trigger',
                    'type': 'n8n-nodes-base.webhook',
                    'parameters': {
                        'path': webhook_config.path,
                        'method': webhook_config.methods[0] if webhook_config.methods else 'POST',
                        'responseMode': 'onReceived'
                    },
                    'position': [250, 300]
                },
                {
                    'id': 'process_data',
                    'name': 'Process Data',
                    'type': 'n8n-nodes-base.function',
                    'parameters': {
                        'functionCode': f'''
                        // Process webhook data for {webhook_config.name}
                        const webhookData = items[0].json;
                        const processedData = {{
                            webhook_id: "{webhook_config.id}",
                            received_at: new Date().toISOString(),
                            data: webhookData,
                            processed: true
                        }};
                        return [{{json: processedData}}];
                        '''
                    },
                    'position': [450, 300]
                }
            ],
            'connections': {
                'webhook_trigger': {
                    'main': [[{'node': 'process_data', 'type': 'main', 'index': 0}]]
                }
            },
            'active': True,
            'settings': {'saveDataSuccessExecution': 'all'},
            'tags': ['webhook', 'automated', webhook_config.id]
        }
        
        try:
            async with self.session.post(
                f"{self.n8n_url}/api/v1/workflows",
                json=workflow_data
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    workflow_id = data.get('data', {}).get('id')
                    logger.info(f"Created n8n webhook workflow: {workflow_id}")
                    return workflow_id
        except Exception as e:
            logger.error(f"Error creating webhook workflow: {e}")
            
        return None

# ========== Configuration Generator ==========

def generate_webhook_config():
    """Generate comprehensive webhook configuration file"""
    
    config = {
        'webhooks': [
            {
                'id': 'aican_orchestration',
                'name': 'AiCan Agent Orchestration',
                'path': '/webhook/orchestration',
                'methods': ['POST'],
                'authentication': 'signature',
                'secret': 'aican-orchestration-secret-2024-secure',
                'timeout': 60,
                'retry_attempts': 3,
                'rate_limit': 100,
                'enabled': True,
                'metadata': {
                    'description': 'Handles agent orchestration requests',
                    'expected_payload': {
                        'task': 'string',
                        'priority': 'string',
                        'context': 'object'
                    }
                }
            },
            {
                'id': 'data_synchronization',
                'name': 'Data Synchronization Pipeline',
                'path': '/webhook/data-sync',
                'methods': ['POST', 'PUT'],
                'authentication': 'bearer',
                'secret': 'aican-data-sync-bearer-token-2024',
                'timeout': 120,
                'retry_attempts': 5,
                'rate_limit': 200,
                'enabled': True,
                'metadata': {
                    'description': 'Handles data synchronization from external sources',
                    'sources': ['notion', 'airtable', 'google_sheets', 'database']
                }
            },
            {
                'id': 'notification_system',
                'name': 'Unified Notification System',
                'path': '/webhook/notify',
                'methods': ['POST'],
                'authentication': 'jwt',
                'secret': 'aican-notification-jwt-secret-2024',
                'timeout': 30,
                'retry_attempts': 2,
                'rate_limit': 500,
                'enabled': True,
                'metadata': {
                    'description': 'Handles notifications across multiple channels',
                    'channels': ['email', 'slack', 'discord', 'webhook']
                }
            },
            {
                'id': 'workflow_trigger',
                'name': 'Workflow Trigger System',
                'path': '/webhook/trigger',
                'methods': ['POST'],
                'authentication': None,
                'timeout': 45,
                'retry_attempts': 3,
                'rate_limit': 150,
                'enabled': True,
                'metadata': {
                    'description': 'Triggers various workflows based on external events',
                    'trigger_types': ['schedule', 'event', 'manual', 'api']
                }
            },
            {
                'id': 'health_monitor',
                'name': 'System Health Monitor',
                'path': '/webhook/health',
                'methods': ['POST', 'GET'],
                'authentication': 'signature',
                'secret': 'aican-health-monitor-secret-2024',
                'timeout': 15,
                'retry_attempts': 1,
                'rate_limit': 1000,
                'enabled': True,
                'metadata': {
                    'description': 'Receives health status updates from system components',
                    'components': ['n8n', 'langgraph', 'database', 'apis']
                }
            }
        ]
    }
    
    with open('webhook_config.yaml', 'w') as f:
        yaml.dump(config, f, default_flow_style=False, indent=2)
        
    logger.info("Generated webhook_config.yaml")

# ========== Main Application ==========

async def main():
    """Main application for webhook system"""
    
    print("🚀 Starting Advanced Webhook Configuration System")
    print("=" * 60)
    
    # Generate configuration if not exists
    if not Path('webhook_config.yaml').exists():
        generate_webhook_config()
        
    # Initialize n8n integration client
    async with N8nIntegrationClient() as client:
        
        try:
            # Setup webhook server
            print("📡 Setting up webhook server...")
            webhook_server = await client.setup_webhook_server(port=8080)
            
            print(f"✅ Webhook server running on port 8080")
            print(f"📋 Configured webhooks: {len(webhook_server.webhooks)}")
            
            for webhook_id, config in webhook_server.webhooks.items():
                print(f"   • {config.name}: {config.path} ({', '.join(config.methods)})")
                
            # Test webhook functionality
            print("\n🧪 Testing webhook functionality...")
            
            # Simulate webhook calls
            test_events = [
                {
                    'webhook_id': 'aican_orchestration',
                    'data': {
                        'task': 'Create a machine learning pipeline for customer analysis',
                        'priority': 'high'
                    }
                },
                {
                    'webhook_id': 'data_synchronization',
                    'data': {
                        'source': 'notion',
                        'records': [{'id': 1, 'name': 'Test Record'}],
                        'sync_type': 'incremental'
                    }
                }
            ]
            
            for test_event in test_events:
                webhook_config = webhook_server.webhooks.get(test_event['webhook_id'])
                if webhook_config:
                    # Create mock event
                    event = WebhookEvent(
                        id=f"test_{int(datetime.now().timestamp())}",
                        webhook_id=test_event['webhook_id'],
                        timestamp=datetime.now(),
                        method='POST',
                        headers={'Content-Type': 'application/json'},
                        body=test_event['data'],
                        source_ip='127.0.0.1',
                        authenticated=True
                    )
                    
                    try:
                        result = await webhook_server.process_webhook(event, webhook_config)
                        print(f"   ✅ {webhook_config.name}: {result.get('status', 'processed')}")
                    except Exception as e:
                        print(f"   ❌ {webhook_config.name}: {str(e)}")
                        
            # Display metrics
            print("\n📊 Webhook Metrics:")
            print(f"   Total Requests: {webhook_server.metrics['total_requests']}")
            print(f"   Successful: {webhook_server.metrics['successful_requests']}")
            print(f"   Failed: {webhook_server.metrics['failed_requests']}")
            print(f"   Rate Limited: {webhook_server.metrics['rate_limited_requests']}")
            
            # Keep server running for a short time
            print("\n⏳ Server running... (Press Ctrl+C to stop)")
            try:
                await asyncio.sleep(10)  # Run for 10 seconds in demo
            except KeyboardInterrupt:
                pass
                
        except Exception as e:
            logger.error(f"Application error: {e}")
            
    print("\n✅ Webhook system demonstration completed")

if __name__ == "__main__":
    asyncio.run(main())