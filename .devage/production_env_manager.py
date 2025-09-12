#!/usr/bin/env python3
"""
Production Environment Manager
Integrates with Enterprise Credential Management for secure service deployment
"""

import os
import json
import subprocess
import asyncio
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
from credential_manager import EnterpriseCredentialManager

class ProductionEnvironmentManager:
    """
    Manages production environment setup and service deployment
    with enterprise-grade credential management
    """
    
    def __init__(self):
        self.credential_manager = EnterpriseCredentialManager("production")
        self.logger = self._setup_logging()
        self.services_path = Path(__file__).parent / "services"
        self.running_services = {}
        
    def _setup_logging(self) -> logging.Logger:
        """Setup production logging"""
        logger = logging.getLogger('production_env_manager')
        logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(name)s | %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def generate_service_env_vars(self, service: str) -> Dict[str, str]:
        """
        Generate environment variables for a service using secure credentials
        """
        env_vars = {}
        
        # Base environment
        env_vars.update({
            "DEVAGE_ENVIRONMENT": "production",
            "PYTHONPATH": str(Path(__file__).parent.parent),
            "REDIS_URL": "redis://localhost:6379"
        })
        
        # Service-specific credential mapping
        if service == "notion_poller":
            notion_creds = self.credential_manager.retrieve_credential("notion")
            if notion_creds:
                env_vars.update({
                    "NOTION_TOKEN": notion_creds["api_key"],
                    "NOTION_DATABASE_ID": notion_creds["database_id"]
                })
            
            redis_creds = self.credential_manager.retrieve_credential("redis")
            if redis_creds:
                env_vars["REDIS_URL"] = f"redis://{redis_creds['host']}:{redis_creds['port']}/{redis_creds['database']}"
        
        elif service == "langgraph_runner":
            # OpenAI credentials for LangGraph
            openai_creds = self.credential_manager.retrieve_credential("openai")
            if openai_creds:
                env_vars["OPENAI_API_KEY"] = openai_creds["api_key"]
        
        elif service == "duffel_integration":
            duffel_creds = self.credential_manager.retrieve_credential("duffel")
            if duffel_creds:
                env_vars.update({
                    "DUFFEL_API_KEY": duffel_creds["api_key"],
                    "DUFFEL_BASE_URL": duffel_creds.get("base_url", "https://api.duffel.com")
                })
        
        return env_vars
    
    async def deploy_service(self, service: str, script_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Deploy a service with proper environment configuration
        """
        try:
            # Determine script path
            if not script_path:
                script_path = self.services_path / f"{service}.py"
            
            if not script_path.exists():
                raise FileNotFoundError(f"Service script not found: {script_path}")
            
            # Generate environment variables
            env_vars = self.generate_service_env_vars(service)
            
            # Merge with current environment
            deploy_env = os.environ.copy()
            deploy_env.update(env_vars)
            
            # Start service process
            self.logger.info(f"Deploying service: {service}")
            process = subprocess.Popen(
                ["/Users/nguythe/.pyenv/versions/3.11.8/bin/python3", str(script_path)],
                env=deploy_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid  # Create new process group
            )
            
            # Wait a moment to check if process started successfully
            await asyncio.sleep(2)
            
            if process.poll() is None:  # Process is still running
                self.running_services[service] = {
                    "pid": process.pid,
                    "script_path": str(script_path),
                    "env_vars": env_vars,
                    "started_at": "2025-09-08T20:08:00Z"
                }
                
                self.logger.info(f"✅ Service {service} deployed successfully (PID: {process.pid})")
                return {
                    "status": "success",
                    "service": service,
                    "pid": process.pid,
                    "message": f"Service deployed and running"
                }
            else:
                # Process failed to start
                stdout, stderr = process.communicate()
                error_msg = stderr.decode() if stderr else "Unknown error"
                
                self.logger.error(f"❌ Service {service} failed to start: {error_msg}")
                return {
                    "status": "failed",
                    "service": service,
                    "error": error_msg,
                    "message": "Service failed to start"
                }
                
        except Exception as e:
            self.logger.error(f"❌ Failed to deploy {service}: {e}")
            return {
                "status": "error",
                "service": service,
                "error": str(e),
                "message": "Deployment error"
            }
    
    def check_service_status(self, service: str) -> Dict[str, Any]:
        """Check if a service is running using ps command to detect LaunchAgent services"""
        try:
            # Use ps to find actual running processes for this service
            result = subprocess.run(
                ["ps", "aux"], 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            
            if result.returncode == 0:
                # Look for the service process in ps output
                service_running = False
                pid_found = None
                
                for line in result.stdout.split('\n'):
                    if f"services/{service}.py" in line and "python" in line:
                        service_running = True
                        # Extract PID (second column)
                        parts = line.split()
                        if len(parts) > 1:
                            pid_found = parts[1]
                        break
                
                if service_running:
                    return {
                        "status": "running",
                        "service": service,
                        "pid": pid_found,
                        "detection_method": "ps_command"
                    }
                else:
                    return {"status": "not_deployed", "service": service}
            else:
                # Fallback to old method
                if service not in self.running_services:
                    return {"status": "not_deployed", "service": service}
                
                service_info = self.running_services[service]
                pid = service_info["pid"]
                
                try:
                    # Check if process is still running
                    os.kill(pid, 0)  # This doesn't actually kill, just checks if PID exists
                    return {
                        "status": "running",
                        "service": service,
                        "pid": pid,
                        "started_at": service_info["started_at"]
                    }
                except OSError:
                    # Process is dead
                    del self.running_services[service]
                    return {
                        "status": "stopped",
                        "service": service,
                        "message": "Process not found"
                    }
        except Exception as e:
            self.logger.warning(f"Error checking service status for {service}: {e}")
            return {"status": "unknown", "service": service, "error": str(e)}
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        import psutil
        from datetime import datetime
        
        status = {
            "timestamp": datetime.utcnow().isoformat(),
            "environment": "production",
            "credential_manager": self.credential_manager.health_check(),
            "services": {},
            "summary": {
                "total": 0,
                "running": 0,
                "stopped": 0,
                "failed": 0
            },
            "system_resources": {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent
            }
        }
        
        # Check service statuses
        services = ["notion_poller", "langgraph_runner", "truth_sentinel", "redis_monitor"]
        
        for service in services:
            service_status = self.check_service_status(service)
            status["services"][service] = service_status
            status["summary"]["total"] += 1
            
            if service_status["status"] == "running":
                status["summary"]["running"] += 1
            elif service_status["status"] == "stopped":
                status["summary"]["stopped"] += 1
            else:
                status["summary"]["failed"] += 1
        
        return status
    
    def list_stored_credentials(self) -> List[Dict[str, str]]:
        """List all stored credentials"""
        return self.credential_manager.list_credentials("production")
    
    async def configure_notion_service(self) -> Dict[str, Any]:
        """
        Configure and deploy Notion Poller service
        """
        self.logger.info("Configuring Notion Poller service...")
        
        # Check if credentials are configured
        notion_creds = self.credential_manager.retrieve_credential("notion")
        if not notion_creds:
            return {
                "status": "error",
                "message": "Notion credentials not found. Use credential manager to store them."
            }
        
        # Check for placeholder credentials
        if "PLACEHOLDER" in notion_creds["api_key"]:
            return {
                "status": "configuration_required",
                "message": "Notion credentials contain placeholders. Please update with real API key and database ID.",
                "required_updates": {
                    "api_key": "Replace with actual Notion API key (starts with 'secret_')",
                    "database_id": "Replace with actual Notion database ID"
                }
            }
        
        # Deploy the service
        return await self.deploy_service("notion_poller", self.services_path / "notion_poller.py")

# Global instance
production_manager = ProductionEnvironmentManager()

async def main():
    """CLI interface"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python production_env_manager.py <command>")
        print("Commands: status, deploy <service>, configure-notion, list-credentials")
        return
    
    command = sys.argv[1]
    
    if command == "status":
        status = production_manager.get_system_status()
        print(json.dumps(status, indent=2))
    
    elif command == "deploy" and len(sys.argv) > 2:
        service = sys.argv[2]
        result = await production_manager.deploy_service(service)
        print(json.dumps(result, indent=2))
    
    elif command == "configure-notion":
        result = await production_manager.configure_notion_service()
        print(json.dumps(result, indent=2))
    
    elif command == "list-credentials":
        credentials = production_manager.list_stored_credentials()
        print(json.dumps(credentials, indent=2))
    
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    asyncio.run(main())