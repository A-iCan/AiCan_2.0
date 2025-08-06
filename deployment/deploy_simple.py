#!/usr/bin/env python3
"""
Simple deployment script for AiCan workflow system
Direct deployment without complex setup
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def install_requirements():
    """Install basic requirements"""
    logger.info("Installing requirements...")
    
    # Basic requirements for AiCan
    requirements = [
        'fastapi>=0.104.0',
        'uvicorn>=0.24.0',
        'pydantic>=2.0.0',
        'requests>=2.31.0',
        'aiofiles>=23.2.1',
        'python-multipart>=0.0.6'
    ]
    
    try:
        for req in requirements:
            logger.info(f"Installing {req}...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', req], 
                         check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to install requirements: {e}")
        return False

def create_simple_config():
    """Create simple production config"""
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    config = {
        "environment": "production",
        "api_host": "0.0.0.0", 
        "api_port": 8000,
        "log_level": "INFO"
    }
    
    config_file = config_dir / "production.json"
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    logger.info(f"Configuration created: {config_file}")
    return True

def start_api_server():
    """Start the API server directly"""
    logger.info("Starting AiCan API server...")
    
    # Set Python path
    os.environ['PYTHONPATH'] = str(Path.cwd())
    
    try:
        # Start uvicorn server
        cmd = [
            sys.executable, '-m', 'uvicorn',
            'aican.api:app',
            '--host', '0.0.0.0',
            '--port', '8000',
            '--reload'
        ]
        
        logger.info(f"Starting server with command: {' '.join(cmd)}")
        
        # Start in background
        log_file = Path("logs") / "api_server.log"
        log_file.parent.mkdir(exist_ok=True)
        
        with open(log_file, 'w') as f:
            process = subprocess.Popen(
                cmd,
                stdout=f,
                stderr=subprocess.STDOUT,
                env=os.environ.copy()
            )
        
        # Save PID
        with open("api_server.pid", 'w') as f:
            f.write(str(process.pid))
        
        logger.info(f"API server started (PID: {process.pid})")
        logger.info(f"Server logs: {log_file}")
        logger.info("API available at: http://localhost:8000")
        logger.info("API docs at: http://localhost:8000/docs")
        
        return process.pid
        
    except Exception as e:
        logger.error(f"Failed to start API server: {e}")
        return None

def health_check():
    """Check if API is responding"""
    import requests
    
    logger.info("Performing health check...")
    
    for i in range(30):  # Try for 30 seconds
        try:
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                logger.info("✓ API health check passed")
                return True
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(1)
    
    logger.warning("✗ API health check failed")
    return False

def main():
    """Main deployment function"""
    logger.info("AiCan Simple Deployment")
    logger.info("=" * 40)
    
    deployment_start = datetime.now()
    
    try:
        # Step 1: Install requirements
        if not install_requirements():
            raise Exception("Requirements installation failed")
        
        # Step 2: Create config
        if not create_simple_config():
            raise Exception("Configuration creation failed")
        
        # Step 3: Start API server
        pid = start_api_server()
        if not pid:
            raise Exception("API server start failed")
        
        # Step 4: Health check
        time.sleep(5)  # Wait for server to start
        healthy = health_check()
        
        # Generate report
        duration = (datetime.now() - deployment_start).total_seconds()
        
        report = {
            "deployment_id": f"simple_deploy_{int(time.time())}",
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": duration,
            "status": "completed" if healthy else "degraded",
            "services": {
                "api_server": {
                    "started": True,
                    "healthy": healthy,
                    "pid": pid,
                    "port": 8000,
                    "url": "http://localhost:8000"
                }
            }
        }
        
        # Save report
        report_file = f"deployment_report_simple_{int(time.time())}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Deployment completed in {duration:.2f} seconds")
        logger.info(f"API server: {'healthy' if healthy else 'started but unhealthy'}")
        logger.info(f"Report saved: {report_file}")
        
        if healthy:
            logger.info("🎉 AiCan API deployed successfully!")
            logger.info("Access the API at: http://localhost:8000")
            logger.info("View API docs at: http://localhost:8000/docs")
        else:
            logger.warning("⚠️ API started but health check failed")
        
        return True
        
    except Exception as e:
        logger.error(f"Deployment failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)