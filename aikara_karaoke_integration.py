#!/usr/bin/env python3
"""
AiKara Karaoke Integration Module
Secure integration layer between AiKara enhancement and existing karaoke servers
"""

import asyncio
import json
import logging
import hashlib
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from aiohttp import web, ClientTimeout
import aiohttp_cors
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CorrectionRequest:
    """Validated correction request structure"""
    url: str
    timestamp: int
    user_agent: Optional[str] = None
    csrf_token: Optional[str] = None

@dataclass
class CorrectionResponse:
    """Standardized correction response"""
    success: bool
    song_title: str
    confidence: float
    corrected_lyrics: Optional[str] = None
    processing_time: Optional[float] = None
    error_message: Optional[str] = None

class SecurityValidator:
    """Security validation for incoming requests"""
    
    @staticmethod
    def validate_youtube_url(url: str) -> bool:
        """Validate YouTube URL format and domain"""
        import re
        try:
            # Check basic URL structure
            if not isinstance(url, str) or len(url) > 2000:
                return False
            
            # Block dangerous protocols
            if url.lower().startswith(('javascript:', 'data:', 'vbscript:')):
                return False
            
            # Strict YouTube URL pattern
            youtube_pattern = r'^https?://(www\.)?(youtube\.com|m\.youtube\.com)/watch\?v=[\w-]{11}(&.*)?$'
            if not re.match(youtube_pattern, url):
                return False
            
            # Additional domain validation
            from urllib.parse import urlparse
            parsed = urlparse(url)
            valid_hosts = ['youtube.com', 'www.youtube.com', 'm.youtube.com']
            
            return parsed.hostname in valid_hosts and parsed.scheme in ['http', 'https']
            
        except Exception:
            return False
    
    @staticmethod
    def validate_csrf_token(token: str) -> bool:
        """Validate CSRF token format"""
        if not token or len(token) < 16:
            return False
        return token.replace('-', '').replace('_', '').isalnum()
    
    @staticmethod
    def sanitize_input(text: str) -> str:
        """Sanitize text input for security"""
        if not isinstance(text, str):
            return ""
        
        # Remove potential script tags and dangerous characters
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'vbscript:',
            r'on\w+\s*=',
            r'<iframe[^>]*>.*?</iframe>',
        ]
        
        import re
        for pattern in dangerous_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
        
        # HTML entity encoding
        text = (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;')
                   .replace("'", '&#x27;'))
        
        return text

class LyricsProcessor:
    """Vietnamese lyrics processing and correction"""
    
    def __init__(self):
        self.vietnamese_patterns = {
            # Common Vietnamese corrections
            'à': ['a`', 'à'],
            'á': ['a\'', 'á'],
            'ả': ['a?', 'ả'],
            'ã': ['a~', 'ã'],
            'ạ': ['a.', 'ạ'],
            # Add more Vietnamese character corrections
        }
        
        self.processing_cache = {}
        self.cache_ttl = 3600  # 1 hour
    
    async def correct_vietnamese_lyrics(self, url: str) -> CorrectionResponse:
        """Process and correct Vietnamese lyrics for a YouTube URL"""
        start_time = time.time()
        
        try:
            # Check cache first
            cache_key = hashlib.md5(url.encode()).hexdigest()
            if cache_key in self.processing_cache:
                cached_result = self.processing_cache[cache_key]
                if time.time() - cached_result['timestamp'] < self.cache_ttl:
                    logger.info(f"Cache hit for URL: {url}")
                    return CorrectionResponse(**cached_result['data'])
            
            # Simulate lyrics processing (replace with actual implementation)
            await asyncio.sleep(0.5)  # Simulate processing time
            
            # Mock Vietnamese song detection and correction
            song_title = self._extract_song_title(url)
            confidence = self._calculate_confidence(song_title)
            corrected_lyrics = self._apply_vietnamese_corrections(song_title)
            
            processing_time = time.time() - start_time
            
            response = CorrectionResponse(
                success=True,
                song_title=SecurityValidator.sanitize_input(song_title),
                confidence=confidence,
                corrected_lyrics=corrected_lyrics,
                processing_time=processing_time
            )
            
            # Cache the result
            self.processing_cache[cache_key] = {
                'data': asdict(response),
                'timestamp': time.time()
            }
            
            return response
            
        except Exception as e:
            logger.error(f"Lyrics correction failed for {url}: {str(e)}")
            return CorrectionResponse(
                success=False,
                song_title="",
                confidence=0.0,
                error_message=f"Processing failed: {str(e)}"
            )
    
    def _extract_song_title(self, url: str) -> str:
        """Extract or simulate song title from URL"""
        # In real implementation, this would fetch from YouTube API
        video_id = url.split('v=')[1].split('&')[0] if 'v=' in url else 'unknown'
        return f"Vietnamese Song {video_id[:8]}"
    
    def _calculate_confidence(self, title: str) -> float:
        """Calculate confidence score for Vietnamese text detection"""
        vietnamese_chars = 'àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ'
        vietnamese_count = sum(1 for char in title.lower() if char in vietnamese_chars)
        total_chars = len([c for c in title if c.isalpha()])
        
        if total_chars == 0:
            return 0.5
        
        confidence = min(vietnamese_count / total_chars * 2, 1.0)
        return max(confidence, 0.3)  # Minimum confidence
    
    def _apply_vietnamese_corrections(self, text: str) -> str:
        """Apply Vietnamese character corrections"""
        corrected = text
        for correct_char, variations in self.vietnamese_patterns.items():
            for variation in variations:
                corrected = corrected.replace(variation, correct_char)
        return corrected

class AiKaraIntegrationServer:
    """Main integration server for AiKara enhancement"""
    
    def __init__(self, host='localhost', port=3002):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.lyrics_processor = LyricsProcessor()
        self.security_validator = SecurityValidator()
        
        # Request tracking for rate limiting
        self.request_tracker = {}
        self.rate_limit = 100  # requests per minute
        
        self._setup_routes()
        self._setup_cors()
        self._setup_middleware()
    
    def _setup_routes(self):
        """Setup HTTP routes"""
        self.app.router.add_post('/correct-lyrics', self.handle_correction_request)
        self.app.router.add_get('/health', self.handle_health_check)
        self.app.router.add_get('/status', self.handle_status)
    
    def _setup_cors(self):
        """Setup CORS for secure cross-origin requests"""
        cors = aiohttp_cors.setup(self.app, defaults={
            "*": aiohttp_cors.ResourceOptions(
                allow_credentials=False,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        # Add CORS to specific routes only
        for route in list(self.app.router.routes()):
            if route.method != 'OPTIONS':
                cors.add(route)
    
    def _setup_middleware(self):
        """Setup security middleware"""
        self.app.middlewares.append(self.security_middleware)
        self.app.middlewares.append(self.rate_limiting_middleware)
        self.app.middlewares.append(self.logging_middleware)
    
    @web.middleware
    async def security_middleware(self, request, handler):
        """Security middleware for request validation"""
        # Check for required headers
        if request.method == 'POST' and request.path == '/correct-lyrics':
            content_type = request.headers.get('Content-Type', '')
            if 'application/json' not in content_type:
                return web.json_response(
                    {'error': 'Invalid content type'}, 
                    status=400
                )
            
            # Validate CSRF token for POST requests
            csrf_token = request.headers.get('X-CSRF-Token')
            if not csrf_token or not self.security_validator.validate_csrf_token(csrf_token):
                logger.warning(f"Invalid CSRF token from {request.remote}")
                return web.json_response(
                    {'error': 'Invalid CSRF token'}, 
                    status=403
                )
        
        return await handler(request)
    
    @web.middleware
    async def rate_limiting_middleware(self, request, handler):
        """Rate limiting middleware"""
        client_ip = request.remote
        current_time = time.time()
        
        # Clean old entries
        self.request_tracker = {
            ip: timestamps for ip, timestamps in self.request_tracker.items()
            if any(t > current_time - 60 for t in timestamps)  # Keep last minute
        }
        
        # Check rate limit
        if client_ip in self.request_tracker:
            recent_requests = [
                t for t in self.request_tracker[client_ip] 
                if t > current_time - 60
            ]
            if len(recent_requests) >= self.rate_limit:
                return web.json_response(
                    {'error': 'Rate limit exceeded'}, 
                    status=429
                )
        
        # Track request
        if client_ip not in self.request_tracker:
            self.request_tracker[client_ip] = []
        self.request_tracker[client_ip].append(current_time)
        
        return await handler(request)
    
    @web.middleware
    async def logging_middleware(self, request, handler):
        """Request logging middleware"""
        start_time = time.time()
        
        try:
            response = await handler(request)
            processing_time = time.time() - start_time
            
            logger.info(
                f"{request.method} {request.path} - "
                f"Status: {response.status} - "
                f"Time: {processing_time:.3f}s - "
                f"IP: {request.remote}"
            )
            
            return response
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(
                f"{request.method} {request.path} - "
                f"Error: {str(e)} - "
                f"Time: {processing_time:.3f}s - "
                f"IP: {request.remote}"
            )
            raise
    
    async def handle_correction_request(self, request):
        """Handle lyrics correction requests"""
        try:
            # Parse request with size limit
            try:
                content_length = int(request.headers.get('Content-Length', 0))
                if content_length > 10000:  # 10KB limit
                    return web.json_response(
                        {'error': 'Request too large'}, 
                        status=413
                    )
                
                data = await request.json()
            except json.JSONDecodeError:
                return web.json_response(
                    {'error': 'Invalid JSON'}, 
                    status=400
                )
            except ValueError:
                return web.json_response(
                    {'error': 'Invalid request format'}, 
                    status=400
                )
            
            # Validate request structure
            if not isinstance(data, dict):
                return web.json_response(
                    {'error': 'Request must be JSON object'}, 
                    status=400
                )
            
            if 'url' not in data:
                return web.json_response(
                    {'error': 'URL is required'}, 
                    status=400
                )
            
            url = data['url']
            
            # Validate YouTube URL
            if not self.security_validator.validate_youtube_url(url):
                return web.json_response(
                    {'error': 'Invalid YouTube URL format'}, 
                    status=400
                )
            
            # Process lyrics correction
            result = await self.lyrics_processor.correct_vietnamese_lyrics(url)
            
            # Return response
            response_data = asdict(result)
            return web.json_response(response_data)
            
        except Exception as e:
            logger.error(f"Correction request failed: {str(e)}")
            return web.json_response(
                {'error': 'Internal server error'}, 
                status=500
            )
    
    async def handle_health_check(self, request):
        """Health check endpoint"""
        return web.json_response({
            'status': 'healthy',
            'timestamp': time.time(),
            'version': '2.0.0'
        })
    
    async def handle_status(self, request):
        """Server status endpoint"""
        cache_size = len(self.lyrics_processor.processing_cache)
        active_connections = len(self.request_tracker)
        
        return web.json_response({
            'status': 'running',
            'cache_size': cache_size,
            'active_connections': active_connections,
            'uptime': time.time(),
            'rate_limit': self.rate_limit
        })
    
    async def handle_preflight(self, request):
        """Handle CORS preflight requests"""
        return web.Response(
            headers={
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type, X-CSRF-Token, X-Requested-With'
            }
        )
    
    async def start_server(self):
        """Start the integration server"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        site = web.TCPSite(runner, self.host, self.port)
        await site.start()
        
        logger.info(f"AiKara Integration Server started on http://{self.host}:{self.port}")
        logger.info("Ready to handle lyrics correction requests")
        
        return runner

async def main():
    """Main entry point"""
    server = AiKaraIntegrationServer()
    runner = await server.start_server()
    
    try:
        # Keep server running
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down AiKara Integration Server...")
        await runner.cleanup()

if __name__ == '__main__':
    asyncio.run(main())