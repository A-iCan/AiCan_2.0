#!/usr/bin/env python3
"""Test the fixed karaoke system"""

import requests
import json
import time

def test_karaoke_processing():
    """Test YouTube URL processing with the karaoke server"""
    server_url = "http://localhost:8001"
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll test
    
    print(f"Testing karaoke processing with: {test_url}")
    
    # Check server health
    try:
        health_response = requests.get(f"{server_url}/health")
        if health_response.status_code == 200:
            print("✅ Server is healthy")
        else:
            print("❌ Server health check failed")
            return
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        return
    
    # Test processing
    try:
        process_data = {
            "url": test_url,
            "output_quality": "high",
            "language": "vietnamese",
            "theme": "modern"
        }
        
        print("Sending processing request...")
        response = requests.post(f"{server_url}/api/process", json=process_data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Processing started successfully!")
            print(f"Job ID: {result.get('job_id')}")
            print(f"Status: {result.get('status')}")
            return result.get('job_id')
        else:
            print(f"❌ Processing failed: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Processing request failed: {e}")
        return None

if __name__ == "__main__":
    test_karaoke_processing()