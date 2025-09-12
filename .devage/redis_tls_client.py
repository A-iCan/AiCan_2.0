#!/usr/bin/env python3

# DevAge Enterprise Redis TLS Integration
try:
    from redis_tls_client import get_redis_client as get_devage_tls_redis_client
    REDIS_TLS_AVAILABLE = True
except ImportError:
    import redis
    REDIS_TLS_AVAILABLE = False
    def get_devage_tls_redis_client():
        return redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

"""Redis TLS Client Helper for DevAge Services"""
import json
import redis
import ssl
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class DevAgeTLSRedisClient:
    """TLS-enabled Redis client for DevAge services"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = '/Users/nguythe/AiCan_2.0/.devage/redis_tls_client_config.json'
        
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self._client = None
    
    def get_client(self) -> redis.Redis:
        """Get TLS Redis client with connection pooling"""
        if self._client is None:
            try:
# LEGACY:                 self._client = redis.Redis(
                self._client = get_devage_tls_redis_client()  # TLS encrypted Redis connection
                    host=self.config['host'],
                    port=self.config['port'],
                    password=self.config['password'],
                    ssl=self.config['ssl'],
                    ssl_cert_reqs=ssl.CERT_REQUIRED,
                    ssl_ca_certs=self.config['ssl_ca_certs'],
                    ssl_check_hostname=self.config['ssl_check_hostname'],
                    decode_responses=self.config.get('decode_responses', True),
                    socket_connect_timeout=self.config.get('socket_connect_timeout', 10),
                    socket_timeout=self.config.get('socket_timeout', 10),
                    socket_keepalive=self.config.get('socket_keepalive', True),
                    health_check_interval=self.config.get('health_check_interval', 30),
                    retry_on_timeout=self.config.get('retry_on_timeout', True),
                    retry_on_error=[redis.ConnectionError, redis.TimeoutError]
                )
                
                # Test connection
                self._client.ping()
                logger.info("✅ DevAge TLS Redis client connected")
                
            except Exception as e:
                logger.error(f"❌ DevAge TLS Redis connection failed: {e}")
                # Fallback to non-TLS if TLS fails
# LEGACY:                 self._client = redis.Redis(
                self._client = get_devage_tls_redis_client()  # TLS encrypted Redis connection
                    host='localhost', 
                    port=6379, 
                    db=0, 
                    decode_responses=True
                )
                logger.warning("⚠️ Fallback to non-TLS Redis connection")
        
        return self._client
    
    def close(self):
        """Close Redis connection"""
        if self._client:
            self._client.close()
            self._client = None

# Global TLS Redis client instance
_redis_tls_client = None

def get_redis_client() -> redis.Redis:
    """Get global TLS Redis client"""
    global _redis_tls_client
    if _redis_tls_client is None:
        _redis_tls_client = DevAgeTLSRedisClient()
    return _redis_tls_client.get_client()
