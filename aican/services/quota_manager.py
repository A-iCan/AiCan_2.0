#!/usr/bin/env python3
"""
Centralized Quota Manager Service (Amazon Web Services/Redis Blueprint).
Implements FAIL OPEN logic if Redis service is unavailable. Fails closed if dependencies are missing.
"""
import os
import logging
from datetime import datetime
import sys

try:
    import redis
except ImportError:
    print("[FATAL] Redis library not installed. Run 'pip install redis'.")
    # Exit code 2 for dependency issues (FAIL CLOSED)
    sys.exit(2)
    
# Standardized Logging Format for AVE
logging.basicConfig(level=logging.INFO, format='[AVE-QuotaManager] %(asctime)s - %(levelname)s - %(message)s')

class QuotaManager:
    def __init__(self):
        # Define limits (Standard Operating Procedure v24.1 - API-First)
        self.limits = {
            # Legacy subscription quotas (kept for backward compatibility)
            "jules_tasks": 300,          # Subscription (Claude Max)
            "gemini_deep_think": 50,     # Subscription (Google Ultra Estimate)
            "opus_emergency": 5,         # Metered (Budget Guardrail)
            # API-First quotas (primary usage)
            "gemini_api_calls": 5000,    # Google Generative AI API
            "anthropic_api_calls": 5000, # Anthropic API
            "openai_api_calls": 5000,    # OpenAI API
        }
        self.redis = None
        self.active = False
        self._connect_redis()

    def _connect_redis(self):
        try:
            redis_host = os.getenv("REDIS_HOST", "localhost")
            self.redis = redis.Redis(host=redis_host, port=6379, decode_responses=True)
            self.redis.ping()
            self.active = True
            logging.info(f"Connected to Redis at {redis_host}:6379. Quota enforcement ACTIVE.")
        except redis.exceptions.ConnectionError as e:
            # CRITICAL: Implement FAIL OPEN logic if service is down
            logging.error(f"Redis connection failed: {e}. Quota enforcement DISABLED (FAILING OPEN).")
            self.active = False

    def _get_redis_key(self, resource_type):
        today = datetime.utcnow().strftime("%Y-%m-%d")
        return f"quota:{resource_type}:{today}"

    def check_and_increment(self, resource_type):
        """Atomically checks the quota and increments the counter."""
        if not self.active:
            logging.warning(f"Redis inactive. Allowing request for {resource_type} (FAIL OPEN).")
            return True

        limit = self.limits.get(resource_type)
        if limit is None:
            return True # Resource not tracked

        key = self._get_redis_key(resource_type)
        
        try:
            pipe = self.redis.pipeline()
            pipe.incr(key)
            pipe.expire(key, 86400 + 3600) # 25 hours expiration
            results = pipe.execute()
            current_count = results[0]

            if current_count > limit:
                logging.warning(f"Quota EXCEEDED for {resource_type}. Used: {current_count}/{limit}.")
                return False
            
            return True
        except redis.exceptions.RedisError as e:
            # CRITICAL: Implement FAIL OPEN logic on operation error
            logging.error(f"Redis operation error: {e}. Allowing request (FAIL OPEN).")
            return True

# Command Line Interface for integration
if __name__ == "__main__":
    qm = QuotaManager()
    if len(sys.argv) > 1:
        resource = sys.argv[1]
        if qm.check_and_increment(resource):
            sys.exit(0) # PASS
        else:
            sys.exit(1) # FAIL_QUOTA
    else:
        sys.exit(0)

