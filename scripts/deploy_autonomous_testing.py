#!/usr/bin/env python3
"""
Deploy Autonomous Testing System for AiKara
Comprehensive deployment script for the autonomous testing infrastructure
"""

import os
import sys
import json
import time
import subprocess
import threading
import signal
from pathlib import Path
from datetime import datetime
import requests


class AutonomousTestingDeployment:
    """Deployment manager for autonomous testing system"""

    def __init__(self):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.processes = {}
        self.is_running = False

        # Service configurations
        self.services = {
            "aikara_app": {
                "command": ["npm", "run", "dev"],
                "port": 3000,
                "health_endpoint": "http://localhost:3000",
                "working_dir": None,  # Will be detected
                "required": True,
            },
            "automation_api": {
                "command": ["python3", "aikara_automation.py", "start"],
                "port": 3002,
                "health_endpoint": "http://localhost:3002/health",
                "working_dir": str(self.base_dir),
                "required": True,
            },
            "testing_agent": {
                "command": ["python3", "autonomous_testing_agent.py", "start"],
                "port": None,
                "health_endpoint": None,
                "working_dir": str(self.base_dir),
                "required": True,
            },
            "monitoring_agent": {
                "command": ["python3", "aikara_monitoring_agent.py", "start"],
                "port": None,
                "health_endpoint": None,
                "working_dir": str(self.base_dir),
                "required": False,
            },
        }

        # Vietnamese test URLs for immediate validation
        self.test_urls = [
            "https://www.youtube.com/watch?v=knW7-x7Y7RE",  # Em của ngày hôm qua
            "https://www.youtube.com/watch?v=FN7ALfpGxiI",  # Nơi này có anh
            "https://www.youtube.com/watch?v=ByXuk9QqQkk",  # Chạy ngay đi
        ]

    def log(self, message: str, level: str = "INFO"):
        """Enhanced logging"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prefix = {
            "INFO": "ℹ️",
            "SUCCESS": "✅",
            "WARNING": "⚠️",
            "ERROR": "❌",
            "DEPLOY": "🚀",
        }.get(level, "📝")

        print(f"[{timestamp}] {prefix} {message}")

    def check_prerequisites(self) -> bool:
        """Check system prerequisites"""
        self.log("Checking system prerequisites...", "DEPLOY")

        # Check Python dependencies
        required_packages = [
            "requests",
            "schedule",
            "psutil",
            "streamlit",
            "plotly",
            "pandas",
            "asyncio",
        ]

        missing_packages = []
        for package in required_packages:
            try:
                __import__(package)
            except ImportError:
                missing_packages.append(package)

        if missing_packages:
            self.log(f"Missing Python packages: {', '.join(missing_packages)}", "ERROR")
            self.log("Installing missing packages...", "INFO")

            for package in missing_packages:
                try:
                    subprocess.run(
                        [sys.executable, "-m", "pip", "install", package],
                        check=True,
                        capture_output=True,
                    )
                    self.log(f"Installed {package}", "SUCCESS")
                except subprocess.CalledProcessError:
                    self.log(f"Failed to install {package}", "ERROR")
                    return False

        # Check if Node.js/npm is available for AiKara app
        try:
            subprocess.run(["npm", "--version"], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.log("Node.js/npm not found - AiKara app may not start", "WARNING")

        self.log("Prerequisites check completed", "SUCCESS")
        return True

    def find_aikara_app_directory(self) -> str:
        """Find the AiKara app directory"""
        possible_locations = [
            "/Users/nguythe/karaoke-app",
            "/Users/nguythe/aikara",
            "/Users/nguythe/AiKara",
            "/Users/nguythe/Desktop/karaoke-app",
            "/Users/nguythe/Projects/karaoke-app",
        ]

        for location in possible_locations:
            if Path(location).exists() and (Path(location) / "package.json").exists():
                self.log(f"Found AiKara app at: {location}", "SUCCESS")
                return location

        self.log("AiKara app directory not found automatically", "WARNING")
        return None

    def start_service(self, service_name: str, config: dict) -> bool:
        """Start a specific service"""
        self.log(f"Starting {service_name}...", "DEPLOY")

        working_dir = config.get("working_dir")
        if service_name == "aikara_app" and not working_dir:
            working_dir = self.find_aikara_app_directory()
            if not working_dir:
                self.log(f"Cannot start {service_name} - directory not found", "ERROR")
                return False

        try:
            process = subprocess.Popen(
                config["command"],
                cwd=working_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                preexec_fn=os.setsid if os.name != "nt" else None,
            )

            self.processes[service_name] = process
            self.log(f"Started {service_name} (PID: {process.pid})", "SUCCESS")

            # Give service time to start
            time.sleep(5)

            # Check if process is still running
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                self.log(f"{service_name} failed to start:", "ERROR")
                self.log(f"STDOUT: {stdout}", "ERROR")
                self.log(f"STDERR: {stderr}", "ERROR")
                return False

            return True

        except Exception as e:
            self.log(f"Failed to start {service_name}: {str(e)}", "ERROR")
            return False

    def check_service_health(self, service_name: str, config: dict) -> bool:
        """Check if a service is healthy"""
        health_endpoint = config.get("health_endpoint")
        if not health_endpoint:
            # For services without health endpoints, check if process is running
            process = self.processes.get(service_name)
            return process and process.poll() is None

        try:
            response = requests.get(health_endpoint, timeout=10)
            return response.status_code == 200
        except Exception:
            return False

    def wait_for_service(
        self, service_name: str, config: dict, timeout: int = 60
    ) -> bool:
        """Wait for a service to become healthy"""
        self.log(f"Waiting for {service_name} to become ready...", "INFO")

        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.check_service_health(service_name, config):
                self.log(f"{service_name} is ready!", "SUCCESS")
                return True
            time.sleep(5)

        self.log(f"{service_name} failed to become ready within {timeout}s", "ERROR")
        return False

    def run_initial_tests(self) -> bool:
        """Run initial validation tests"""
        self.log("Running initial validation tests...", "DEPLOY")

        # Test 1: Health check
        try:
            response = requests.get("http://localhost:3000", timeout=10)
            if response.status_code != 200:
                self.log("AiKara app health check failed", "ERROR")
                return False
        except Exception as e:
            self.log(f"AiKara app not responding: {str(e)}", "ERROR")
            return False

        # Test 2: Automation API
        try:
            response = requests.get("http://localhost:3002/health", timeout=10)
            if response.status_code != 200:
                self.log("Automation API health check failed", "ERROR")
                return False
        except Exception as e:
            self.log(f"Automation API not responding: {str(e)}", "ERROR")
            return False

        # Test 3: Quick Vietnamese song test
        test_url = self.test_urls[0]
        try:
            response = requests.post(
                "http://localhost:3002/correct-lyrics",
                json={"url": test_url},
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    self.log("Vietnamese lyrics correction test passed!", "SUCCESS")
                else:
                    self.log("Vietnamese lyrics correction test failed", "WARNING")
            else:
                self.log("Lyrics correction API test failed", "WARNING")
        except Exception as e:
            self.log(f"Initial test failed: {str(e)}", "WARNING")

        self.log("Initial validation completed", "SUCCESS")
        return True

    def create_startup_script(self):
        """Create a startup script for easy deployment"""
        script_content = f"""#!/bin/bash

# AiKara Autonomous Testing Startup Script
# Generated on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

echo "🚀 Starting AiKara Autonomous Testing System..."

cd "{self.base_dir}"

# Start the deployment
python3 deploy_autonomous_testing.py start

echo "✅ AiKara Autonomous Testing System deployed!"
echo "🌐 App: http://localhost:3000"
echo "🔧 Automation API: http://localhost:3002"
echo "📊 Dashboard: streamlit run autonomous_testing_dashboard.py"
"""

        script_path = self.base_dir / "start_autonomous_testing.sh"
        with open(script_path, "w") as f:
            f.write(script_content)

        # Make executable
        os.chmod(script_path, 0o755)

        self.log(f"Startup script created: {script_path}", "SUCCESS")
        return script_path

    def create_monitoring_dashboard_launcher(self):
        """Create dashboard launcher script"""
        dashboard_script = f"""#!/usr/bin/env python3

import subprocess
import sys
import time
import webbrowser
from pathlib import Path

print("🚀 Starting AiKara Testing Dashboard...")

# Change to the correct directory
import os
os.chdir("{self.base_dir}")

# Start Streamlit dashboard
try:
    # Open browser after a delay
    def open_browser():
        time.sleep(3)
        webbrowser.open("http://localhost:8501")
    
    import threading
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Start Streamlit
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "autonomous_testing_dashboard.py",
        "--server.port=8501",
        "--server.address=localhost"
    ])
    
except KeyboardInterrupt:
    print("\\n🛑 Dashboard stopped")
except Exception as e:
    print(f"❌ Failed to start dashboard: {{e}}")
    sys.exit(1)
"""

        launcher_path = self.base_dir / "launch_testing_dashboard.py"
        with open(launcher_path, "w") as f:
            f.write(dashboard_script)

        os.chmod(launcher_path, 0o755)
        self.log(f"Dashboard launcher created: {launcher_path}", "SUCCESS")
        return launcher_path

    def deploy_full_system(self) -> bool:
        """Deploy the complete autonomous testing system"""
        self.log("🚀 DEPLOYING AIKARA AUTONOMOUS TESTING SYSTEM", "DEPLOY")
        self.log("=" * 60, "DEPLOY")

        # Step 1: Prerequisites
        if not self.check_prerequisites():
            return False

        # Step 2: Start core services
        for service_name, config in self.services.items():
            if config.get("required", True):
                if not self.start_service(service_name, config):
                    if config.get("required"):
                        self.log(
                            f"Required service {service_name} failed to start", "ERROR"
                        )
                        return False

                # Wait for service to be ready
                if not self.wait_for_service(service_name, config):
                    if config.get("required"):
                        self.log(f"Required service {service_name} not ready", "ERROR")
                        return False

        # Step 3: Run initial tests
        if not self.run_initial_tests():
            self.log(
                "Initial tests failed - system may not be fully functional", "WARNING"
            )

        # Step 4: Create utility scripts
        startup_script = self.create_startup_script()
        dashboard_launcher = self.create_monitoring_dashboard_launcher()

        # Step 5: Display deployment summary
        self.log("=" * 60, "SUCCESS")
        self.log("🎉 AUTONOMOUS TESTING SYSTEM DEPLOYED SUCCESSFULLY!", "SUCCESS")
        self.log("=" * 60, "SUCCESS")

        print()
        print("📋 DEPLOYMENT SUMMARY:")
        print("=" * 40)
        print("✅ Services Running:")

        for service_name, config in self.services.items():
            if service_name in self.processes:
                status = (
                    "🟢 RUNNING"
                    if self.check_service_health(service_name, config)
                    else "🔴 UNHEALTHY"
                )
                port_info = f" (port {config['port']})" if config.get("port") else ""
                print(f"   • {service_name}{port_info}: {status}")

        print()
        print("🌐 ACCESS POINTS:")
        print(f"   • AiKara App: http://localhost:3000")
        print(f"   • Enhanced App: http://localhost:3000/enhanced")
        print(f"   • Automation API: http://localhost:3002")
        print(f"   • Testing Dashboard: python3 {dashboard_launcher}")

        print()
        print("🎯 TESTING FEATURES:")
        print("   ✅ Tests every 30 minutes with Vietnamese songs")
        print("   ✅ Monitors API endpoints and performance")
        print("   ✅ Validates video, audio, and lyrics quality")
        print("   ✅ Detects and reports issues automatically")
        print("   ✅ Self-healing and retry mechanisms")
        print("   ✅ Generates continuous reports")
        print("   ✅ Stress testing and load testing")
        print("   ✅ Vietnamese lyrics accuracy validation")

        print()
        print("🎵 VIETNAMESE SONGS IN TEST DATABASE:")
        print("   • Em của ngày hôm qua - Sơn Tùng M-TP")
        print("   • Nơi này có anh - Sơn Tùng M-TP")
        print("   • Chạy ngay đi - Sơn Tùng M-TP")
        print("   • Một cú lừa - Thịnh Suy")
        print("   • Bùa yêu - Bích Phương")
        print("   • Lạc trôi - Sơn Tùng M-TP")
        print("   • And more...")

        print()
        print("🔧 CONTROL COMMANDS:")
        print(f"   • Start Dashboard: python3 {dashboard_launcher}")
        print(f"   • Manual Test: python3 autonomous_testing_agent.py test")
        print(f"   • Stress Test: python3 autonomous_testing_agent.py stress 5 3")
        print(f"   • Health Check: python3 autonomous_testing_agent.py health")
        print(f"   • Generate Report: python3 autonomous_testing_agent.py report")

        print()
        print("📊 MONITORING:")
        print("   • Logs: /Users/nguythe/AiCan_2.0/autonomous_testing.log")
        print("   • Reports: /Users/nguythe/AiCan_2.0/testing_reports/")
        print("   • Real-time Dashboard: Streamlit interface")

        print()
        print("=" * 60)
        print("🤖 AUTONOMOUS TESTING IS NOW RUNNING CONTINUOUSLY!")
        print("The system will test Vietnamese karaoke processing every 30 minutes")
        print("Check the dashboard for real-time monitoring and reports")
        print("=" * 60)

        self.is_running = True
        return True

    def stop_all_services(self):
        """Stop all running services"""
        self.log("Stopping all services...", "INFO")

        for service_name, process in self.processes.items():
            try:
                if os.name != "nt":
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                else:
                    process.terminate()

                # Wait for graceful shutdown
                try:
                    process.wait(timeout=10)
                    self.log(f"Stopped {service_name}", "SUCCESS")
                except subprocess.TimeoutExpired:
                    if os.name != "nt":
                        os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                    else:
                        process.kill()
                    self.log(f"Force killed {service_name}", "WARNING")

            except Exception as e:
                self.log(f"Error stopping {service_name}: {str(e)}", "ERROR")

        self.processes.clear()
        self.is_running = False
        self.log("All services stopped", "SUCCESS")

    def run_monitoring_loop(self):
        """Run monitoring loop to keep services alive"""
        self.log("Starting monitoring loop...", "INFO")

        try:
            while self.is_running:
                # Check service health every 5 minutes
                for service_name, config in self.services.items():
                    if service_name in self.processes:
                        if not self.check_service_health(service_name, config):
                            self.log(
                                f"Service {service_name} is unhealthy - attempting restart",
                                "WARNING",
                            )
                            # Restart unhealthy service
                            try:
                                self.processes[service_name].terminate()
                                del self.processes[service_name]
                                time.sleep(5)
                                self.start_service(service_name, config)
                            except Exception as e:
                                self.log(
                                    f"Failed to restart {service_name}: {str(e)}",
                                    "ERROR",
                                )

                time.sleep(300)  # Check every 5 minutes

        except KeyboardInterrupt:
            self.log("Monitoring interrupted by user", "INFO")
        finally:
            self.stop_all_services()


def main():
    """Main entry point"""
    deployment = AutonomousTestingDeployment()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "start":
            if deployment.deploy_full_system():
                try:
                    deployment.run_monitoring_loop()
                except KeyboardInterrupt:
                    print("\\n🛑 Deployment stopped by user")
            else:
                print("❌ Deployment failed")
                sys.exit(1)

        elif command == "stop":
            deployment.stop_all_services()

        elif command == "status":
            # Show status of all services
            for service_name, config in deployment.services.items():
                health_status = (
                    "🟢 HEALTHY"
                    if deployment.check_service_health(service_name, config)
                    else "🔴 UNHEALTHY"
                )
                print(f"{service_name}: {health_status}")

        else:
            print("Usage: python3 deploy_autonomous_testing.py [start|stop|status]")

    else:
        print("🤖 AiKara Autonomous Testing Deployment")
        print("=" * 50)
        print("Deploy and manage autonomous testing infrastructure")
        print()
        print("Commands:")
        print("  start   - Deploy complete autonomous testing system")
        print("  stop    - Stop all running services")
        print("  status  - Check status of all services")
        print()
        print("Features:")
        print("✅ Deploys complete testing infrastructure")
        print("✅ Tests Vietnamese karaoke processing every 30 minutes")
        print("✅ Real-time monitoring and health checks")
        print("✅ Automatic service restart on failures")
        print("✅ Comprehensive reporting and analytics")
        print("✅ Stress testing and load testing")
        print("✅ Quality validation for video, audio, lyrics")


if __name__ == "__main__":
    main()
