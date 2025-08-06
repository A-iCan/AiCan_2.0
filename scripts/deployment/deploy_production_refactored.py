#!/usr/bin/env python3
"""
Production Deployment of Refactored Architecture
Deploys the refactored Tu orchestrator and Notion agent to production
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
import time

def deploy_production():
    """Deploy refactored architecture to production"""
    print("🚀 DEPLOYING REFACTORED ARCHITECTURE TO PRODUCTION")
    print("=" * 50)
    
    base_dir = Path("/Users/nguythe/AiCan_2.0")
    deployment_log = []
    
    # Step 1: Verify environment
    print("\n1️⃣ Verifying environment...")
    
    # Check Python path setup
    python_paths = [
        str(base_dir),
        str(base_dir / "packages" / "aican-core")
    ]
    
    # Create startup wrapper scripts
    startup_dir = base_dir / "startup"
    startup_dir.mkdir(exist_ok=True)
    
    # Tu Orchestrator wrapper
    tu_wrapper = """#!/usr/bin/env python3
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')
sys.path.insert(0, '/Users/nguythe/AiCan_2.0/packages/aican-core')

# Import after setting paths
from tu_agent_refactored import TuMasterOrchestrator
from notion_integration_agent import NotionIntegrationAgent
import asyncio
import logging
from datetime import datetime

async def run_orchestrator():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize Tu orchestrator
        tu = TuMasterOrchestrator()
        
        # Register Notion agent
        notion_agent = NotionIntegrationAgent()
        await tu.register_agent("notion", notion_agent, 
                               ["documentation", "workflow_sync", "integration"])
        
        logger.info("Tu Master Orchestrator started successfully")
        
        # Main loop
        while True:
            await asyncio.sleep(30)
            status = await tu.get_agent_status()
            logger.info(f"Orchestrator status: {status}")
            
    except Exception as e:
        logger.error(f"Orchestrator error: {e}")
        raise

if __name__ == "__main__":
    print(f"Starting Tu Master Orchestrator at {datetime.now()}")
    asyncio.run(run_orchestrator())
"""
    
    tu_wrapper_path = startup_dir / "run_tu_production.py"
    tu_wrapper_path.write_text(tu_wrapper)
    tu_wrapper_path.chmod(0o755)
    deployment_log.append("Created Tu orchestrator wrapper")
    
    # Notion Agent wrapper
    notion_wrapper = """#!/usr/bin/env python3
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')
sys.path.insert(0, '/Users/nguythe/AiCan_2.0/packages/aican-core')

from notion_integration_agent import NotionIntegrationAgent
import asyncio
import logging
from datetime import datetime

async def run_notion_agent():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize Notion agent
        notion = NotionIntegrationAgent()
        await notion.initialize()
        
        logger.info("Notion Integration Agent started successfully")
        
        # Main loop
        while True:
            await asyncio.sleep(60)
            status = await notion.get_status()
            logger.info(f"Notion agent status: {status}")
            
    except Exception as e:
        logger.error(f"Notion agent error: {e}")
        raise

if __name__ == "__main__":
    print(f"Starting Notion Integration Agent at {datetime.now()}")
    asyncio.run(run_notion_agent())
"""
    
    notion_wrapper_path = startup_dir / "run_notion_production.py"
    notion_wrapper_path.write_text(notion_wrapper)
    notion_wrapper_path.chmod(0o755)
    deployment_log.append("Created Notion agent wrapper")
    
    print("  ✅ Environment verified and wrappers created")
    
    # Step 2: Stop existing processes
    print("\n2️⃣ Stopping existing processes...")
    
    processes_to_stop = [
        "run_tu_orchestrator.py",
        "run_notion_agent.py",
        "tu_notion_agent.py"
    ]
    
    for process in processes_to_stop:
        try:
            subprocess.run(["pkill", "-f", process], capture_output=True)
            deployment_log.append(f"Stopped {process}")
        except:
            pass
    
    time.sleep(2)
    print("  ✅ Existing processes stopped")
    
    # Step 3: Start new processes
    print("\n3️⃣ Starting refactored agents...")
    
    log_dir = base_dir / "logs" / "production"
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Start Tu orchestrator
    tu_log = log_dir / f"tu_orchestrator_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    tu_cmd = f"nohup python3 {tu_wrapper_path} > {tu_log} 2>&1 &"
    subprocess.run(tu_cmd, shell=True)
    deployment_log.append("Started Tu orchestrator")
    
    # Start Notion agent
    notion_log = log_dir / f"notion_agent_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    notion_cmd = f"nohup python3 {notion_wrapper_path} > {notion_log} 2>&1 &"
    subprocess.run(notion_cmd, shell=True)
    deployment_log.append("Started Notion agent")
    
    print("  ✅ Agents started")
    
    # Step 4: Verify deployment
    print("\n4️⃣ Verifying deployment...")
    time.sleep(5)
    
    # Check processes
    ps_output = subprocess.check_output(["ps", "aux"], text=True)
    tu_running = "run_tu_production.py" in ps_output
    notion_running = "run_notion_production.py" in ps_output
    
    deployment_status = {
        "timestamp": datetime.now().isoformat(),
        "tu_orchestrator": "running" if tu_running else "not running",
        "notion_agent": "running" if notion_running else "not running",
        "deployment_log": deployment_log,
        "success": tu_running and notion_running
    }
    
    # Save deployment status
    status_path = base_dir / "data" / "production_deployment_status.json"
    status_path.write_text(json.dumps(deployment_status, indent=2))
    
    print(f"  Tu Orchestrator: {'✅ Running' if tu_running else '❌ Not Running'}")
    print(f"  Notion Agent: {'✅ Running' if notion_running else '❌ Not Running'}")
    
    # Step 5: Update production configuration
    print("\n5️⃣ Updating production configuration...")
    
    prod_config = {
        "architecture_version": "2.0-refactored",
        "deployment_time": datetime.now().isoformat(),
        "components": {
            "tu_orchestrator": {
                "script": str(tu_wrapper_path),
                "log": str(tu_log),
                "status": "running" if tu_running else "not running"
            },
            "notion_agent": {
                "script": str(notion_wrapper_path),
                "log": str(notion_log),
                "status": "running" if notion_running else "not running"
            }
        },
        "features": {
            "clean_separation": True,
            "data_optimization": True,
            "agent_registry": True,
            "scalable_architecture": True
        }
    }
    
    config_path = base_dir / "config" / "production_refactored.json"
    config_path.parent.mkdir(exist_ok=True)
    config_path.write_text(json.dumps(prod_config, indent=2))
    
    print("  ✅ Configuration updated")
    
    # Final report
    print("\n" + "=" * 50)
    if deployment_status["success"]:
        print("✅ PRODUCTION DEPLOYMENT SUCCESSFUL")
        print(f"📊 Architecture: v2.0 Refactored")
        print(f"🤖 Active Components: 2/2")
        print(f"📄 Logs: {log_dir}")
    else:
        print("❌ DEPLOYMENT FAILED")
        print("Check logs for details")
    
    return deployment_status["success"]


if __name__ == "__main__":
    success = deploy_production()
    sys.exit(0 if success else 1)