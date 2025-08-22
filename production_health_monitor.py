#!/usr/bin/env python3
"""Production Monitoring Script for AiCan 2.0"""

import requests
import time
import json
from datetime import datetime

def check_system_health():
    try:
        response = requests.get('http://localhost:8080/health', timeout=5)
        health_data = response.json()
        
        status = {
            'timestamp': datetime.now().isoformat(),
            'healthy': health_data.get('healthy', False),
            'agents_running': health_data.get('agents_running', 0),
            'required': health_data.get('required', 5),
            'compliance': (health_data.get('agents_running', 0) / 5) * 100
        }
        
        print(f"🚀 AiCan 2.0 Production Health Check")
        print(f"Time: {status['timestamp']}")
        print(f"Status: {'✅ HEALTHY' if status['healthy'] else '❌ UNHEALTHY'}")
        print(f"Agents: {status['agents_running']}/{status['required']} running")
        print(f"Compliance: {status['compliance']:.0f}%")
        
        return status
        
    except Exception as e:
        print(f"❌ Monitoring Error: {e}")
        return {'healthy': False, 'error': str(e)}

if __name__ == '__main__':
    check_system_health()
