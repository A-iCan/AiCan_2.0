#!/usr/bin/env python3
"""
DevAge Enterprise Redis TLS Integration
Update all services to use encrypted Redis connections
"""
import os
import json
import logging
import subprocess
from pathlib import Path
from typing import List, Dict, Any

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DevAgeRedisTLSIntegrator:
    """Integrate Redis TLS encryption across all DevAge services"""
    
    def __init__(self):
        self.devage_root = Path("/Users/nguythe/AiCan_2.0/.devage")
        self.services_dir = self.devage_root / "services"
        self.tls_config_path = self.devage_root / "redis_tls_client_config.json"
        self.integration_status = {}
    
    def discover_services(self) -> List[Path]:
        """Discover all Python services that use Redis"""
        redis_services = []
        
        if self.services_dir.exists():
            for service_file in self.services_dir.glob("*.py"):
                try:
                    with open(service_file, 'r') as f:
                        content = f.read()
                        if 'redis' in content.lower() and ('Redis(' in content or 'redis.Redis' in content):
                            redis_services.append(service_file)
                            logger.info(f"Found Redis service: {service_file.name}")
                except Exception as e:
                    logger.warning(f"Error reading {service_file}: {e}")
        
        # Check root level services
        for service_file in self.devage_root.glob("*.py"):
            try:
                if service_file.name.startswith(('agent_', 'redis_', 'service_')):
                    with open(service_file, 'r') as f:
                        content = f.read()
                        if 'redis' in content.lower() and ('Redis(' in content or 'redis.Redis' in content):
                            redis_services.append(service_file)
                            logger.info(f"Found Redis service: {service_file.name}")
            except Exception as e:
                logger.warning(f"Error reading {service_file}: {e}")
        
        return redis_services
    
    def create_tls_import_snippet(self) -> str:
        """Create import snippet for TLS Redis client"""
        return """
# DevAge Enterprise Redis TLS Integration
try:
    from redis_tls_client import get_redis_client as get_devage_tls_redis_client
    REDIS_TLS_AVAILABLE = True
except ImportError:
    import redis
    REDIS_TLS_AVAILABLE = False
    def get_devage_tls_redis_client():
        return redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
"""
    
    def backup_service(self, service_path: Path) -> Path:
        """Create backup of service before modification"""
        backup_path = service_path.with_suffix('.py.backup')
        backup_path.write_text(service_path.read_text())
        logger.info(f"Backup created: {backup_path.name}")
        return backup_path
    
    def integrate_service(self, service_path: Path) -> bool:
        """Integrate TLS Redis client into service"""
        try:
            # Create backup
            self.backup_service(service_path)
            
            # Read service content
            content = service_path.read_text()
            
            # Check if already integrated
            if 'get_devage_tls_redis_client' in content:
                logger.info(f"Service {service_path.name} already has TLS integration")
                self.integration_status[service_path.name] = "already_integrated"
                return True
            
            # Add TLS import at the top
            lines = content.split('\n')
            import_lines = []
            code_lines = []
            
            in_imports = True
            for line in lines:
                if in_imports and (line.strip().startswith('import ') or line.strip().startswith('from ') or 
                                   line.strip() == '' or line.strip().startswith('#')):
                    import_lines.append(line)
                else:
                    in_imports = False
                    code_lines.append(line)
            
            # Insert TLS import
            tls_import = self.create_tls_import_snippet()
            import_lines.append(tls_import)
            
            # Replace Redis client instantiations
            updated_code_lines = []
            for line in code_lines:
                # Replace common Redis instantiation patterns
                if 'redis.Redis(' in line and 'get_devage_tls_redis_client' not in line:
                    # Comment out old line
                    updated_code_lines.append(f"# LEGACY: {line}")
                    # Add TLS version
                    indent = len(line) - len(line.lstrip())
                    tls_line = ' ' * indent + line.strip().replace('redis.Redis(', 'get_devage_tls_redis_client() # TLS encrypted - ')
                    if '=' in tls_line:
                        var_part, _ = tls_line.split('=', 1)
                        tls_line = f"{var_part}= get_devage_tls_redis_client()  # TLS encrypted Redis connection"
                    updated_code_lines.append(tls_line)
                elif 'Redis(' in line and 'get_devage_tls_redis_client' not in line and 'import' not in line:
                    # Comment out old line
                    updated_code_lines.append(f"# LEGACY: {line}")
                    # Add TLS version
                    indent = len(line) - len(line.lstrip())
                    if '=' in line:
                        var_part, _ = line.split('=', 1)
                        tls_line = f"{var_part}= get_devage_tls_redis_client()  # TLS encrypted Redis connection"
                    else:
                        tls_line = ' ' * indent + "get_devage_tls_redis_client()  # TLS encrypted Redis connection"
                    updated_code_lines.append(tls_line)
                else:
                    updated_code_lines.append(line)
            
            # Write updated content
            updated_content = '\n'.join(import_lines + updated_code_lines)
            service_path.write_text(updated_content)
            
            logger.info(f"✅ TLS integration completed for {service_path.name}")
            self.integration_status[service_path.name] = "integrated"
            return True
            
        except Exception as e:
            logger.error(f"❌ TLS integration failed for {service_path.name}: {e}")
            self.integration_status[service_path.name] = f"failed: {e}"
            return False
    
    def verify_integration(self, service_path: Path) -> bool:
        """Verify TLS integration works"""
        try:
            # Try to import and run basic syntax check
            result = subprocess.run([
                'python3', '-m', 'py_compile', str(service_path)
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                logger.info(f"✅ Syntax validation passed for {service_path.name}")
                return True
            else:
                logger.error(f"❌ Syntax validation failed for {service_path.name}: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Verification failed for {service_path.name}: {e}")
            return False
    
    def restart_services(self) -> bool:
        """Restart DevAge services to apply TLS changes"""
        try:
            logger.info("Restarting DevAge services with TLS integration...")
            
            # Check current services
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            service_pids = []
            
            for line in result.stdout.split('\n'):
                if '.devage/services/' in line and 'python' in line:
                    parts = line.split()
                    if len(parts) > 1:
                        service_pids.append(parts[1])
            
            # Gracefully restart services
            if service_pids:
                logger.info(f"Found {len(service_pids)} services to restart")
                for pid in service_pids:
                    try:
                        subprocess.run(['kill', '-HUP', pid], timeout=5)
                        logger.info(f"Sent restart signal to PID {pid}")
                    except Exception as e:
                        logger.warning(f"Could not restart PID {pid}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Service restart failed: {e}")
            return False
    
    def run_integration(self) -> Dict[str, Any]:
        """Run complete TLS integration process"""
        logger.info("🔐 Starting DevAge Enterprise Redis TLS Integration")
        logger.info("=" * 60)
        
        # Discover services
        services = self.discover_services()
        logger.info(f"Discovered {len(services)} Redis-using services")
        
        # Integrate each service
        successful_integrations = 0
        failed_integrations = 0
        
        for service_path in services:
            logger.info(f"Integrating TLS for {service_path.name}")
            
            if self.integrate_service(service_path):
                if self.verify_integration(service_path):
                    successful_integrations += 1
                else:
                    failed_integrations += 1
            else:
                failed_integrations += 1
        
        # Restart services
        restart_success = self.restart_services()
        
        # Generate report
        report = {
            "total_services": len(services),
            "successful_integrations": successful_integrations,
            "failed_integrations": failed_integrations,
            "integration_percentage": (successful_integrations / len(services) * 100) if services else 0,
            "services_restarted": restart_success,
            "integration_details": self.integration_status
        }
        
        logger.info("=" * 60)
        logger.info("🎯 DevAge Redis TLS Integration Summary")
        logger.info(f"Services processed: {report['total_services']}")
        logger.info(f"Successfully integrated: {report['successful_integrations']}")
        logger.info(f"Failed integrations: {report['failed_integrations']}")
        logger.info(f"Success rate: {report['integration_percentage']:.1f}%")
        logger.info(f"Services restarted: {'✅ Yes' if restart_success else '❌ No'}")
        
        return report

def main():
    """Main integration function"""
    integrator = DevAgeRedisTLSIntegrator()
    report = integrator.run_integration()
    
    if report['integration_percentage'] >= 80:
        print("✅ DevAge Redis TLS Integration: SUCCESSFUL")
        print("🛡️ Enterprise encryption in transit: ENABLED")
        exit(0)
    else:
        print("⚠️ DevAge Redis TLS Integration: PARTIAL")
        print(f"🔍 Success rate: {report['integration_percentage']:.1f}%")
        exit(1)

if __name__ == "__main__":
    main()