#!/usr/bin/env python3
import json
import time
import requests
import logging
from typing import Any

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_status() -> Any:
    """
    Check status

Returns:
    Result of operation
    """
    status = {
        "aikara_app": False,
        "automation_api": False,
        "timestamp": time.time()
    }
    
    try:
        response = requests.get("http://localhost:3000", timeout=5)
        status["aikara_app"] = response.status_code == 200
    except Exception as e:
        logger.warning(f"AiKara app connection failed: {e}")
    
    try:
        response = requests.get("http://localhost:3002/health", timeout=3)
        status["automation_api"] = response.status_code == 200
    except Exception as e:
        logger.warning(f"Automation API connection failed: {e}")
    
    return status

if __name__ == "__main__":
    status = check_status()
    print(json.dumps(status, indent=2))
