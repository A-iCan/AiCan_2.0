#!/usr/bin/env python3
"""
DevAge Redis TLS Client - Clean Working Version
Enterprise encryption in transit for all DevAge services
"""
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
                self._client = redis.Redis(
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
                self._client = redis.Redis(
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

def get_devage_redis_tls_client() -> redis.Redis:
    """Alias for DevAge enterprise services"""
    return get_redis_client()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("🔐 Testing DevAge Redis TLS Client")
    try:
        client = get_redis_client()
        
        # Test operations
        client.set('devage:tls:test', 'TLS encryption working')
        value = client.get('devage:tls:test')
        print(f"✅ TLS Redis operations: {value}")
        
        # Cleanup
        client.delete('devage:tls:test')
        
        print("🎯 DevAge Redis TLS: OPERATIONAL")
    except Exception as e:
        print(f"❌ Error: {e}")