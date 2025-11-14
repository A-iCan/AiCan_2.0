#!/usr/bin/env python3
"""
Quota Manager Service (AWS/Redis Blueprint).

Enforces subscription limits using Redis Fixed Time Window algorithm.
"""
try:
    import redis
except ImportError:
    print("[ERROR] Redis library not installed. Run 'pip install redis'.")
    exit(2) # Exit code 2 for dependency issues
    
import os
import logging
from datetime import datetime
import sys

logging.basicConfig(level=logging.INFO, format='[QuotaManager] %(message)s')

# Determine fail mode: 'open' (default/dev) or 'closed' (prod)
FAIL_MODE = os.getenv("QUOTA_FAIL_MODE", "open").lower()

class QuotaManager:
    def __init__(self):
        # Define subscription limits (SOP v23.3)
        self.limits = {
            "jules_tasks": int(os.getenv("Q_JULES_TASKS", 300)),
            "gemini_deep_think": int(os.getenv("Q_GEMINI_DEEP_THINK", 50)),
            "opus_emergency": int(os.getenv("Q_OPUS_EMERGENCY", 5))
        }
        self.redis = None
        self.active = False
        self._connect_redis()

    def _connect_redis(self):
        try:
            redis_host = os.getenv("REDIS_HOST", "localhost")
            redis_port = int(os.getenv("REDIS_PORT", 6379))
            self.redis = redis.Redis(host=redis_host, port=redis_port, decode_responses=True, socket_connect_timeout=5)
            self.redis.ping()
            self.active = True
        except (redis.exceptions.ConnectionError, ValueError):
            logging.error(f"Redis connection failed. Failing {FAIL_MODE.capitalize()}.")
            self.active = False

    def _get_redis_key(self, resource_type):
        today = datetime.utcnow().strftime("%Y-%m-%d")
        return f"quota:{resource_type}:{today}"

    def check_and_increment(self, resource_type):
        if not self.active:
            return FAIL_MODE == "open"

        limit = self.limits.get(resource_type)
        if limit is None:
            return True

        key = self._get_redis_key(resource_type)
        
        try:
            pipe = self.redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, 86400 + 3600, nx=True) 
            results = pipe.execute()
            current_count = results[0]

            if current_count > limit:
                return False
            return True
        except redis.exceptions.RedisError:
            return FAIL_MODE == "open"

# CLI interface
if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(3)

    qm = QuotaManager()
    resource = sys.argv[1]
    
    if qm.check_and_increment(resource):
        sys.exit(0) # Success
    else:
        sys.exit(1) # Failure
