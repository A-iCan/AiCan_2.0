#!/usr/bin/env python3
"""
Production deployment script for AiCan workflow system without Docker
Deploys using native Python virtual environments and system services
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
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("deployment.log"), logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


class ProductionDeployer:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.venv_path = self.project_root / "venv"
        self.log_dir = self.project_root / "logs"
        self.data_dir = self.project_root / "data"
        self.config_dir = self.project_root / "config"

        # Service configurations
        self.services = {
            "aican_api": {
                "port": 8000,
                "command": [
                    "python",
                    "-m",
                    "uvicorn",
                    "aican.api:app",
                    "--host",
                    "0.0.0.0",
                    "--port",
                    "8000",
                ],
                "health_check": "/health",
            },
            "workflow_engine": {
                "port": 8001,
                "command": ["python", "workflows/aican_workflow_engine.py"],
                "health_check": None,
            },
            "tu_agent": {
                "port": 8002,
                "command": ["python", "start_tu_agent_simple.py"],
                "health_check": None,
            },
            "monitoring": {
                "port": 9090,
                "command": ["python", "monitoring_dashboard.py"],
                "health_check": "/metrics",
            },
        }

    def setup_environment(self):
        """Setup production environment"""
        logger.info("Setting up production environment...")

        # Create necessary directories
        for directory in [self.log_dir, self.data_dir, self.config_dir]:
            directory.mkdir(exist_ok=True)
            logger.info(f"Created directory: {directory}")

        # Setup Python virtual environment if it doesn't exist
        if not self.venv_path.exists():
            logger.info("Creating Python virtual environment...")
            subprocess.run(
                [sys.executable, "-m", "venv", str(self.venv_path)], check=True
            )

        # Install dependencies
        pip_path = self.venv_path / "bin" / "pip"
        if not pip_path.exists():
            pip_path = self.venv_path / "Scripts" / "pip.exe"  # Windows

        logger.info("Installing dependencies...")
        subprocess.run([str(pip_path), "install", "-e", "."], check=True)
        subprocess.run(
            [str(pip_path), "install", "-r", "requirements.txt"],
            check=True,
            cwd=self.project_root,
        )

        return True

    def setup_configuration(self):
        """Setup production configuration"""
        logger.info("Setting up production configuration...")

        # Create production config
        config = {
            "environment": "production",
            "api_host": "0.0.0.0",
            "api_port": 8000,
            "log_level": "INFO",
            "database": {
                "type": "sqlite",
                "path": str(self.data_dir / "aican_production.db"),
            },
            "redis": {
                "enabled": False,  # Will use in-memory cache for now
                "host": "localhost",
                "port": 6379,
            },
            "monitoring": {"enabled": True, "metrics_port": 9090},
            "security": {
                "enable_auth": True,
                "cors_enabled": True,
                "allowed_origins": ["*"],
            },
        }

        config_file = self.config_dir / "production.json"
        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)

        # Set environment variables
        env_vars = {
            "AICAN_ENV": "production",
            "AICAN_CONFIG": str(config_file),
            "PYTHONPATH": str(self.project_root),
        }

        # Create environment file
        env_file = self.project_root / ".env"
        with open(env_file, "w") as f:
            for key, value in env_vars.items():
                f.write(f"{key}={value}\n")

        logger.info(f"Configuration saved to {config_file}")
        return True

    def check_dependencies(self):
        """Check if all required dependencies are available"""
        logger.info("Checking system dependencies...")

        python_path = self.venv_path / "bin" / "python"
        if not python_path.exists():
            python_path = self.venv_path / "Scripts" / "python.exe"  # Windows

        # Test Python imports
        required_modules = [
            "fastapi",
            "uvicorn",
            "langchain",
            "langgraph",
            "pydantic",
            "sqlalchemy",
            "prometheus_client",
        ]

        for module in required_modules:
            try:
                result = subprocess.run(
                    [str(python_path), "-c", f'import {module}; print(f"{module} OK")'],
                    capture_output=True,
                    text=True,
                )

                if result.returncode == 0:
                    logger.info(f"✓ {module} available")
                else:
                    logger.warning(f"✗ {module} not available: {result.stderr}")
                    return False
            except Exception as e:
                logger.error(f"Error checking {module}: {e}")
                return False

        return True

    def start_service(self, service_name, service_config):
        """Start a single service"""
        logger.info(f"Starting service: {service_name}")

        python_path = self.venv_path / "bin" / "python"
        if not python_path.exists():
            python_path = self.venv_path / "Scripts" / "python.exe"  # Windows

        # Prepare command
        cmd = [str(python_path)] + service_config["command"][
            1:
        ]  # Replace 'python' with full path

        # Set environment
        env = os.environ.copy()
        env.update(
            {
                "AICAN_ENV": "production",
                "PYTHONPATH": str(self.project_root),
                "PORT": str(service_config["port"]),
            }
        )

        # Start service in background
        log_file = self.log_dir / f"{service_name}.log"

        try:
            with open(log_file, "w") as log_f:
                process = subprocess.Popen(
                    cmd,
                    cwd=self.project_root,
                    env=env,
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )

            # Save PID
            pid_file = self.project_root / f"{service_name}.pid"
            with open(pid_file, "w") as f:
                f.write(str(process.pid))

            logger.info(f"✓ {service_name} started (PID: {process.pid})")
            return process.pid

        except Exception as e:
            logger.error(f"Failed to start {service_name}: {e}")
            return None

    def health_check(self, service_name, service_config, timeout=30):
        """Perform health check on service"""
        if not service_config.get("health_check"):
            return True

        import requests

        url = (
            f"http://localhost:{service_config['port']}{service_config['health_check']}"
        )

        for i in range(timeout):
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    logger.info(f"✓ {service_name} health check passed")
                    return True
            except requests.exceptions.RequestException:
                pass

            time.sleep(1)

        logger.warning(f"✗ {service_name} health check failed")
        return False

    def deploy(self):
        """Main deployment process"""
        logger.info("Starting AiCan production deployment...")
        deployment_start = datetime.now()

        try:
            # Step 1: Setup environment
            if not self.setup_environment():
                raise Exception("Environment setup failed")

            # Step 2: Setup configuration
            if not self.setup_configuration():
                raise Exception("Configuration setup failed")

            # Step 3: Check dependencies
            if not self.check_dependencies():
                raise Exception("Dependency check failed")

            # Step 4: Start services
            started_services = {}
            for service_name, service_config in self.services.items():
                pid = self.start_service(service_name, service_config)
                if pid:
                    started_services[service_name] = pid
                    time.sleep(5)  # Allow service to start
                else:
                    logger.error(f"Failed to start {service_name}")

            # Step 5: Health checks
            healthy_services = []
            for service_name, service_config in self.services.items():
                if service_name in started_services:
                    if self.health_check(service_name, service_config):
                        healthy_services.append(service_name)

            # Step 6: Generate deployment report
            deployment_end = datetime.now()
            duration = (deployment_end - deployment_start).total_seconds()

            report = {
                "deployment_id": f"native_deploy_{int(time.time())}",
                "timestamp": deployment_end.isoformat(),
                "duration_seconds": duration,
                "status": "completed" if len(healthy_services) > 0 else "failed",
                "services": {
                    "total": len(self.services),
                    "started": len(started_services),
                    "healthy": len(healthy_services),
                },
                "service_details": {},
            }

            for service_name in self.services:
                report["service_details"][service_name] = {
                    "started": service_name in started_services,
                    "healthy": service_name in healthy_services,
                    "pid": started_services.get(service_name),
                    "port": self.services[service_name]["port"],
                }

            # Save report
            report_file = (
                self.project_root / f"deployment_report_native_{int(time.time())}.json"
            )
            with open(report_file, "w") as f:
                json.dump(report, f, indent=2)

            logger.info(f"Deployment completed in {duration:.2f} seconds")
            logger.info(
                f"Services started: {len(started_services)}/{len(self.services)}"
            )
            logger.info(
                f"Services healthy: {len(healthy_services)}/{len(self.services)}"
            )
            logger.info(f"Deployment report: {report_file}")

            if len(healthy_services) > 0:
                logger.info("🎉 AiCan workflow system deployed successfully!")
                logger.info("Access points:")
                for service_name in healthy_services:
                    port = self.services[service_name]["port"]
                    logger.info(f"  - {service_name}: http://localhost:{port}")
            else:
                logger.error("❌ Deployment failed - no healthy services")
                return False

            return True

        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return False


def main():
    """Main deployment function"""
    deployer = ProductionDeployer()

    logger.info("AiCan Production Deployment (Native)")
    logger.info("=" * 50)

    success = deployer.deploy()

    if success:
        logger.info("Deployment completed successfully!")
        sys.exit(0)
    else:
        logger.error("Deployment failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
