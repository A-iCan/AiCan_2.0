#!/usr/bin/env python3
"""
Persistent Webhook Server
Production-ready webhook service with security and routing
"""

import asyncio
import signal
import sys
import json
import logging
import time
import hmac
import hashlib
from datetime import datetime
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, asdict
import uuid

from aiohttp import web, ClientSession
import aiohttp_cors
from aiohttp.web_request import Request
from aiohttp.web_response import Response

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class WebhookEvent:
    """Webhook event model"""
    event_id: str
    webhook_name: str
    method: str
    headers: Dict[str, str]
    payload: Dict[str, Any]
    timestamp: str
    source_ip: str
    processed: bool = False
    response_data: Dict[str, Any] = None

class RateLimiter:
    """Simple rate limiter for webhook endpoints"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 3600):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, List[float]] = {}
    
    def is_allowed(self, client_ip: str) -> bool:
        """Check if request is allowed based on rate limiting"""
        now = time.time()
        
        # Clean old requests
        if client_ip in self.requests:
            self.requests[client_ip] = [
                req_time for req_time in self.requests[client_ip]
                if now - req_time < self.window_seconds
            ]
        else:
            self.requests[client_ip] = []
        
        # Check rate limit
        if len(self.requests[client_ip]) >= self.max_requests:
            return False
        
        # Add current request
        self.requests[client_ip].append(now)
        return True

class WebhookSecurity:
    """Webhook security utilities"""
    
    @staticmethod
    def validate_signature(payload: bytes, signature: str, secret: str) -> bool:
        """Validate webhook signature"""
        if not signature or not secret:
            return True  # Skip validation if no signature/secret provided
        
        try:
            expected_signature = hmac.new(
                secret.encode('utf-8'),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            # Remove prefix if present (e.g., "sha256=")
            if "=" in signature:
                signature = signature.split("=", 1)[1]
            
            return hmac.compare_digest(expected_signature, signature)
        except Exception as e:
            logger.error(f"Signature validation error: {str(e)}")
            return False

class PersistentWebhookServer:
    """Production-ready persistent webhook server"""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 8080):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.runner = None
        self.site = None
        self.shutdown_event = asyncio.Event()
        
        # Webhook configuration
        self.webhook_handlers: Dict[str, Callable] = {}
        self.webhook_configs: Dict[str, Dict[str, Any]] = {}
        self.rate_limiter = RateLimiter(max_requests=100, window_seconds=3600)
        
        # Event tracking
        self.webhook_events: Dict[str, WebhookEvent] = {}
        self.event_history: List[str] = []
        
        # Server stats
        self.start_time = datetime.now()
        self.total_requests = 0
        self.successful_webhooks = 0
        self.failed_webhooks = 0
        self.blocked_requests = 0
        
        self.setup_routes()
        self.setup_cors()
        self.setup_webhook_handlers()
        
    def setup_routes(self):
        """Setup HTTP API routes"""
        self.app.router.add_get('/', self.health_check)
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/status', self.server_status)
        self.app.router.add_get('/webhooks', self.list_webhooks)
        self.app.router.add_get('/events', self.list_events)
        self.app.router.add_get('/events/{event_id}', self.get_event)
        
        # Webhook endpoints
        self.app.router.add_post('/webhook/{webhook_name}', self.handle_webhook)
        self.app.router.add_put('/webhook/{webhook_name}', self.handle_webhook)
        self.app.router.add_patch('/webhook/{webhook_name}', self.handle_webhook)
        
    def setup_cors(self):
        """Setup CORS for cross-origin requests"""
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        # Add CORS to all routes
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    def setup_webhook_handlers(self):
        """Setup webhook handlers and configurations"""
        self.webhook_configs = {
            "aican_orchestration": {
                "name": "AiCan Agent Orchestration",
                "description": "Webhook for AiCan agent orchestration events",
                "methods": ["POST", "PUT"],
                "secret": None,
                "rate_limit": 50
            },
            "data_sync": {
                "name": "Data Synchronization Pipeline",
                "description": "Webhook for data synchronization events",
                "methods": ["POST"],
                "secret": None,
                "rate_limit": 100
            },
            "workflow_trigger": {
                "name": "Workflow Trigger System",
                "description": "Webhook for triggering workflow executions",
                "methods": ["POST", "PUT", "PATCH"],
                "secret": None,
                "rate_limit": 30
            },
            "notification_system": {
                "name": "Unified Notification System",
                "description": "Webhook for notification events",
                "methods": ["POST"],
                "secret": None,
                "rate_limit": 200
            },
            "health_monitor": {
                "name": "System Health Monitor",
                "description": "Webhook for health monitoring events",
                "methods": ["POST", "PUT"],
                "secret": None,
                "rate_limit": 1000
            }
        }
        
        # Register handlers
        for webhook_name in self.webhook_configs.keys():
            self.webhook_handlers[webhook_name] = self.default_webhook_handler
    
    def register_webhook_handler(self, webhook_name: str, handler: Callable):
        """Register custom webhook handler"""
        self.webhook_handlers[webhook_name] = handler
        logger.info(f"Registered custom handler for webhook: {webhook_name}")
    
    async def default_webhook_handler(self, webhook_name: str, event: WebhookEvent) -> Dict[str, Any]:
        """Default webhook handler implementation"""
        logger.info(f"Processing webhook '{webhook_name}': {event.event_id}")
        
        # Simulate processing
        await asyncio.sleep(0.1)
        
        response_data = {
            "status": "processed",
            "webhook": webhook_name,
            "event_id": event.event_id,
            "processed_at": datetime.now().isoformat(),
            "payload_size": len(json.dumps(event.payload)),
            "source_ip": event.source_ip
        }
        
        # Add specific processing based on webhook type
        if webhook_name == "aican_orchestration":
            response_data["action"] = "agent_orchestrated"
            response_data["agents_affected"] = event.payload.get("agent_count", 1)
            
        elif webhook_name == "data_sync":
            response_data["action"] = "data_synchronized"
            response_data["records_processed"] = event.payload.get("record_count", 0)
            
        elif webhook_name == "workflow_trigger":
            response_data["action"] = "workflow_triggered"
            response_data["workflow_id"] = str(uuid.uuid4())
            
        elif webhook_name == "notification_system":
            response_data["action"] = "notification_sent"
            response_data["channels"] = event.payload.get("channels", ["email"])
            
        elif webhook_name == "health_monitor":
            response_data["action"] = "health_checked"
            response_data["system_status"] = "healthy"
        
        return response_data
    
    async def health_check(self, request: Request) -> Response:
        """Health check endpoint"""
        health_data = {
            "status": "healthy",
            "server": "Persistent Webhook Server",
            "version": "1.0.0",
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "webhooks_configured": len(self.webhook_configs),
            "timestamp": datetime.now().isoformat()
        }
        return web.json_response(health_data)
    
    async def server_status(self, request: Request) -> Response:
        """Server status endpoint"""
        status_data = {
            "server_info": {
                "host": self.host,
                "port": self.port,
                "start_time": self.start_time.isoformat(),
                "uptime_seconds": (datetime.now() - self.start_time).total_seconds()
            },
            "statistics": {
                "total_requests": self.total_requests,
                "successful_webhooks": self.successful_webhooks,
                "failed_webhooks": self.failed_webhooks,
                "blocked_requests": self.blocked_requests,
                "active_events": len(self.webhook_events)
            },
            "webhooks_configured": list(self.webhook_configs.keys()),
            "recent_events": self.event_history[-10:] if self.event_history else []
        }
        return web.json_response(status_data)
    
    async def list_webhooks(self, request: Request) -> Response:
        """List configured webhooks"""
        return web.json_response({
            "webhooks": self.webhook_configs,
            "total_count": len(self.webhook_configs)
        })
    
    async def list_events(self, request: Request) -> Response:
        """List webhook events"""
        # Get query parameters
        limit = int(request.query.get('limit', 100))
        webhook_name = request.query.get('webhook')
        
        # Filter events
        events = list(self.webhook_events.values())
        if webhook_name:
            events = [e for e in events if e.webhook_name == webhook_name]
        
        # Sort by timestamp (most recent first)
        events.sort(key=lambda x: x.timestamp, reverse=True)
        
        # Apply limit
        events = events[:limit]
        
        return web.json_response({
            "events": [asdict(event) for event in events],
            "total_count": len(events),
            "filter": {"webhook": webhook_name, "limit": limit}
        })
    
    async def get_event(self, request: Request) -> Response:
        """Get specific event"""
        event_id = request.match_info['event_id']
        
        if event_id not in self.webhook_events:
            return web.json_response(
                {"error": "Event not found"}, 
                status=404
            )
        
        event = self.webhook_events[event_id]
        return web.json_response(asdict(event))
    
    async def handle_webhook(self, request: Request) -> Response:
        """Handle webhook requests"""
        self.total_requests += 1
        webhook_name = request.match_info['webhook_name']
        
        # Get client IP
        client_ip = request.remote or "unknown"
        
        # Check rate limiting
        if not self.rate_limiter.is_allowed(client_ip):
            self.blocked_requests += 1
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return web.json_response(
                {"error": "Rate limit exceeded"}, 
                status=429
            )
        
        # Check if webhook is configured
        if webhook_name not in self.webhook_configs:
            return web.json_response(
                {"error": f"Webhook '{webhook_name}' not configured"}, 
                status=404
            )
        
        config = self.webhook_configs[webhook_name]
        
        # Check method
        if request.method not in config["methods"]:
            return web.json_response(
                {"error": f"Method {request.method} not allowed for webhook '{webhook_name}'"}, 
                status=405
            )
        
        try:
            # Parse payload
            payload = {}
            if request.content_type == 'application/json':
                payload = await request.json()
            else:
                text = await request.text()
                try:
                    payload = json.loads(text)
                except:
                    payload = {"raw_data": text}
            
            # Validate signature if configured
            if config.get("secret"):
                signature = request.headers.get("X-Signature", "") or request.headers.get("X-Hub-Signature-256", "")
                body_bytes = await request.read()
                if not WebhookSecurity.validate_signature(body_bytes, signature, config["secret"]):
                    return web.json_response(
                        {"error": "Invalid signature"}, 
                        status=403
                    )
            
            # Create event
            event_id = str(uuid.uuid4())
            webhook_event = WebhookEvent(
                event_id=event_id,
                webhook_name=webhook_name,
                method=request.method,
                headers=dict(request.headers),
                payload=payload,
                timestamp=datetime.now().isoformat(),
                source_ip=client_ip
            )
            
            # Store event
            self.webhook_events[event_id] = webhook_event
            self.event_history.append(event_id)
            
            # Keep only last 1000 events in history
            if len(self.event_history) > 1000:
                old_event_id = self.event_history.pop(0)
                if old_event_id in self.webhook_events:
                    del self.webhook_events[old_event_id]
            
            logger.info(f"Received webhook '{webhook_name}' from {client_ip}: {event_id}")
            
            # Process webhook
            try:
                if webhook_name in self.webhook_handlers:
                    response_data = await self.webhook_handlers[webhook_name](webhook_name, webhook_event)
                    
                    # Update event
                    webhook_event.processed = True
                    webhook_event.response_data = response_data
                    
                    self.successful_webhooks += 1
                    
                    logger.info(f"✅ Webhook '{webhook_name}' processed successfully: {event_id}")
                    
                    return web.json_response({
                        "status": "success",
                        "event_id": event_id,
                        "webhook": webhook_name,
                        "data": response_data
                    })
                
                else:
                    raise Exception(f"No handler found for webhook '{webhook_name}'")
                    
            except Exception as e:
                webhook_event.processed = False
                webhook_event.response_data = {"error": str(e)}
                
                self.failed_webhooks += 1
                
                logger.error(f"❌ Webhook '{webhook_name}' processing failed: {str(e)}")
                
                return web.json_response({
                    "status": "error",
                    "event_id": event_id,
                    "webhook": webhook_name,
                    "error": str(e)
                }, status=500)
                
        except Exception as e:
            self.failed_webhooks += 1
            logger.error(f"Webhook request processing error: {str(e)}")
            return web.json_response(
                {"error": f"Request processing failed: {str(e)}"}, 
                status=500
            )
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            asyncio.create_task(self.shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def start(self):
        """Start the server"""
        try:
            logger.info("🚀 Starting Persistent Webhook Server...")
            
            # Setup signal handlers
            self.setup_signal_handlers()
            
            # Start web server
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            
            self.site = web.TCPSite(self.runner, self.host, self.port)
            await self.site.start()
            
            logger.info(f"🌟 Webhook Server started successfully!")
            logger.info(f"🔗 Access Points:")
            logger.info(f"   • Health Check: http://{self.host}:{self.port}/health")
            logger.info(f"   • Server Status: http://{self.host}:{self.port}/status")
            logger.info(f"   • List Webhooks: http://{self.host}:{self.port}/webhooks")
            logger.info(f"   • Webhook Endpoint: POST http://{self.host}:{self.port}/webhook/{{webhook_name}}")
            
            # Log configured webhooks
            logger.info("📋 Configured Webhooks:")
            for name, config in self.webhook_configs.items():
                logger.info(f"   • {name}: {config['name']} ({', '.join(config['methods'])})")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to start server: {str(e)}")
            return False
    
    async def run_forever(self):
        """Run server until shutdown signal"""
        try:
            # Wait for shutdown signal
            await self.shutdown_event.wait()
        except Exception as e:
            logger.error(f"Error in main loop: {str(e)}")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("🛑 Initiating graceful shutdown...")
        
        # Set shutdown event
        self.shutdown_event.set()
        
        # Cleanup resources
        if self.site:
            await self.site.stop()
            logger.info("✅ Web site stopped")
        
        if self.runner:
            await self.runner.cleanup()
            logger.info("✅ Web runner cleaned up")
        
        logger.info("✅ Graceful shutdown completed")

async def main():
    """Main entry point"""
    server = PersistentWebhookServer(host='0.0.0.0', port=8080)
    
    if await server.start():
        logger.info("🎯 Webhook Server running - press Ctrl+C to stop")
        await server.run_forever()
    else:
        logger.error("❌ Failed to start server")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Webhook Server stopped by user")
    except Exception as e:
        logger.error(f"💥 Unexpected error: {str(e)}")
        sys.exit(1)