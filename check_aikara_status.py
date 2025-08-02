#!/usr/bin/env python3
import json
import time
import requests

def check_status():
    status = {
        "aikara_app": False,
        "automation_api": False,
        "timestamp": time.time()
    }
    
    try:
        response = requests.get("http://localhost:3000", timeout=5)
        status["aikara_app"] = response.status_code == 200
    except:
        pass
    
    try:
        response = requests.get("http://localhost:3002/health", timeout=3)
        status["automation_api"] = response.status_code == 200
    except:
        pass
    
    return status

if __name__ == "__main__":
    status = check_status()
    print(json.dumps(status, indent=2))
