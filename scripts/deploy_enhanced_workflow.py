#!/usr/bin/env python3
"""
Deploy Enhanced AiCan Workflow System v2.0
Implements research-based improvements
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

def check_redis():
    """Check if Redis is available"""
    try:
        result = subprocess.run(
            ['redis-cli', 'ping'],
            capture_output=True,
            text=True
        )
        return result.returncode == 0 and result.stdout.strip() == "PONG"
    except FileNotFoundError:
        return False

def start_redis():
    """Start Redis server"""
    logger.info("Starting Redis server...")
    
    # Check if Redis is installed
    if not check_redis():
        logger.warning("Redis not found. Installing Redis...")
        
        # Try to install Redis
        if sys.platform == "darwin":  # macOS
            subprocess.run(['brew', 'install', 'redis'], check=True)
        else:
            logger.error("Please install Redis manually")
            return False
    
    # Start Redis in background
    try:
        subprocess.Popen(['redis-server'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)  # Wait for Redis to start
        
        if check_redis():
            logger.info("✓ Redis started successfully")
            return True
        else:
            logger.error("Redis failed to start")
            return False
    except Exception as e:
        logger.error(f"Failed to start Redis: {e}")
        return False

def install_enhanced_requirements():
    """Install requirements for enhanced system"""
    logger.info("Installing enhanced requirements...")
    
    requirements = [
        'fastapi>=0.104.0',
        'uvicorn>=0.24.0',
        'strawberry-graphql[fastapi]>=0.215.0',
        'redis>=5.0.0',
        'prometheus-client>=0.19.0',
        'structlog>=24.0.0',
        'pyyaml>=6.0',
        'websockets>=12.0'
    ]
    
    try:
        for req in requirements:
            logger.info(f"Installing {req}...")
            subprocess.run(
                [sys.executable, '-m', 'pip', 'install', req],
                check=True,
                capture_output=True
            )
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to install requirements: {e}")
        return False

def create_enhanced_config():
    """Create enhanced configuration"""
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    config = {
        "environment": "production",
        "api": {
            "host": "0.0.0.0",
            "port": 8001,
            "cors_origins": ["*"]
        },
        "redis": {
            "host": "localhost",
            "port": 6379,
            "db": 0
        },
        "monitoring": {
            "metrics_enabled": True,
            "structured_logging": True
        },
        "features": {
            "event_sourcing": True,
            "websockets": True,
            "graphql": True,
            "circuit_breakers": True
        },
        "performance": {
            "max_concurrent_workflows": 100,
            "task_timeout_seconds": 300,
            "circuit_breaker_threshold": 5
        }
    }
    
    config_file = config_dir / "enhanced_production.json"
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    logger.info(f"Configuration created: {config_file}")
    return True

def start_enhanced_api():
    """Start the enhanced API server"""
    logger.info("Starting Enhanced AiCan API server...")
    
    # Set Python path
    os.environ['PYTHONPATH'] = str(Path.cwd())
    
    try:
        cmd = [
            sys.executable, '-m', 'uvicorn',
            'aican_workflow_enhanced_v2:app',
            '--host', '0.0.0.0',
            '--port', '8001',
            '--reload'
        ]
        
        logger.info(f"Starting server: {' '.join(cmd)}")
        
        # Start in background
        log_file = Path("logs") / "enhanced_api_server.log"
        log_file.parent.mkdir(exist_ok=True)
        
        with open(log_file, 'w') as f:
            process = subprocess.Popen(
                cmd,
                stdout=f,
                stderr=subprocess.STDOUT,
                env=os.environ.copy()
            )
        
        # Save PID
        with open("enhanced_api_server.pid", 'w') as f:
            f.write(str(process.pid))
        
        logger.info(f"Enhanced API server started (PID: {process.pid})")
        logger.info(f"Server logs: {log_file}")
        logger.info("Enhanced API available at: http://localhost:8001")
        logger.info("GraphQL playground at: http://localhost:8001/graphql")
        logger.info("API docs at: http://localhost:8001/docs")
        
        return process.pid
        
    except Exception as e:
        logger.error(f"Failed to start enhanced API server: {e}")
        return None

def health_check_enhanced():
    """Check if enhanced API is healthy"""
    import requests
    
    logger.info("Performing enhanced health check...")
    
    endpoints = [
        ("API Health", "http://localhost:8001/health"),
        ("GraphQL", "http://localhost:8001/graphql"),
        ("Metrics", "http://localhost:8001/metrics")
    ]
    
    all_healthy = True
    
    for name, url in endpoints:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code in [200, 405]:  # 405 for GraphQL GET
                logger.info(f"✓ {name} endpoint healthy")
            else:
                logger.warning(f"✗ {name} endpoint unhealthy: {response.status_code}")
                all_healthy = False
        except requests.exceptions.RequestException as e:
            logger.warning(f"✗ {name} endpoint unreachable: {e}")
            all_healthy = False
    
    return all_healthy

def test_enhanced_features():
    """Test enhanced workflow features"""
    import requests
    
    logger.info("Testing enhanced features...")
    
    # Test DAG workflow execution
    demo_workflow = {
        "workflow_id": f"test_dag_{int(time.time())}",
        "execution_strategy": "dag",
        "steps": [
            {
                "id": "step1",
                "type": "data_extraction",
                "retry_policy": {"max_attempts": 2}
            },
            {
                "id": "step2",
                "type": "data_processing",
                "dependencies": ["step1"]
            },
            {
                "id": "step3",
                "type": "data_storage",
                "dependencies": ["step2"]
            }
        ]
    }
    
    try:
        response = requests.post(
            "http://localhost:8001/workflow/execute",
            json=demo_workflow,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"✓ DAG workflow executed: {result.get('workflow_id')}")
            return True
        else:
            logger.error(f"✗ DAG workflow failed: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Enhanced feature test failed: {e}")
        return False

def main():
    """Main deployment function"""
    logger.info("AiCan Enhanced Workflow System Deployment v2.0")
    logger.info("=" * 50)
    
    deployment_start = datetime.now()
    
    try:
        # Step 1: Check/Start Redis
        if not check_redis():
            if not start_redis():
                raise Exception("Redis is required for enhanced features")
        else:
            logger.info("✓ Redis already running")
        
        # Step 2: Install enhanced requirements
        if not install_enhanced_requirements():
            raise Exception("Enhanced requirements installation failed")
        
        # Step 3: Create enhanced config
        if not create_enhanced_config():
            raise Exception("Configuration creation failed")
        
        # Step 4: Start enhanced API server
        pid = start_enhanced_api()
        if not pid:
            raise Exception("Enhanced API server start failed")
        
        # Step 5: Wait and check health
        logger.info("Waiting for services to initialize...")
        time.sleep(10)
        
        healthy = health_check_enhanced()
        
        # Step 6: Test enhanced features
        if healthy:
            test_passed = test_enhanced_features()
        else:
            test_passed = False
        
        # Generate deployment report
        duration = (datetime.now() - deployment_start).total_seconds()
        
        report = {
            "deployment_id": f"enhanced_deploy_{int(time.time())}",
            "version": "2.0-enhanced",
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": duration,
            "status": "completed" if healthy else "degraded",
            "services": {
                "redis": check_redis(),
                "api_server": pid is not None,
                "health_check": healthy,
                "feature_test": test_passed
            },
            "enhanced_features": {
                "event_sourcing": True,
                "graphql_api": True,
                "websocket_support": True,
                "circuit_breakers": True,
                "dag_execution": True,
                "prometheus_metrics": True
            },
            "endpoints": {
                "api": "http://localhost:8001",
                "graphql": "http://localhost:8001/graphql",
                "websocket": "ws://localhost:8001/ws/{workflow_id}",
                "metrics": "http://localhost:8001/metrics",
                "docs": "http://localhost:8001/docs"
            }
        }
        
        # Save report
        report_file = f"deployment_report_enhanced_{int(time.time())}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"\nDeployment completed in {duration:.2f} seconds")
        logger.info(f"Report saved: {report_file}")
        
        if healthy and test_passed:
            logger.info("\n🎉 Enhanced AiCan Workflow System deployed successfully!")
            logger.info("\nEnhanced Features:")
            logger.info("  ✓ Event-driven architecture with Redis Streams")
            logger.info("  ✓ GraphQL API with subscriptions")
            logger.info("  ✓ WebSocket real-time updates")
            logger.info("  ✓ DAG workflow execution")
            logger.info("  ✓ Circuit breakers for fault tolerance")
            logger.info("  ✓ Advanced retry strategies")
            logger.info("  ✓ Prometheus metrics")
            logger.info("\nAccess Points:")
            logger.info("  - REST API: http://localhost:8001")
            logger.info("  - GraphQL: http://localhost:8001/graphql")
            logger.info("  - API Docs: http://localhost:8001/docs")
            logger.info("  - Metrics: http://localhost:8001/metrics")
        else:
            logger.warning("\n⚠️ Deployment completed with issues")
        
        return True
        
    except Exception as e:
        logger.error(f"\nDeployment failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)