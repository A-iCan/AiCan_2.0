#!/usr/bin/env python3
"""
Complete OpenAI + VS Code + AiCan Integration Launcher
Starts all components and ensures proper configuration
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from datetime import datetime


class IntegrationLauncher:
    """Launch and manage the complete OpenAI integration"""
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.status = {
            "api_key": False,
            "extensions": False,
            "vscode": False,
            "monitoring": False,
            "workflows": False
        }
        
    def check_api_key(self):
        """Check if OpenAI API key is configured"""
        print("🔐 Checking API key configuration...")
        
        # Check .env file
        env_file = self.project_root / ".env"
        if env_file.exists():
            with open(env_file, 'r') as f:
                for line in f:
                    if line.startswith("OPENAI_os.getenv("API_KEY", "default_value")=", 1)[1].strip()) > 10:
                        os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip()
                        self.status["api_key"] = True
                        print("  ✅ API key found and loaded")
                        return True
                        
        print("  ❌ API key not configured")
        return False
        
    def check_extensions(self):
        """Check VS Code extensions"""
        print("📦 Checking VS Code extensions...")
        
        try:
            result = subprocess.run(
                ["code", "--list-extensions"],
                capture_output=True,
                text=True,
                check=True
            )
            extensions = result.stdout.lower()
            
            required = ["openai", "chatgpt"]
            found = sum(1 for ext in required if ext in extensions)
            
            if found > 0:
                self.status["extensions"] = True
                print(f"  ✅ Found {found} OpenAI extensions")
                return True
            else:
                print("  ❌ No OpenAI extensions found")
                return False
                
        except Exception as e:
            print(f"  ❌ Error checking extensions: {e}")
            return False
            
    def check_vscode_running(self):
        """Check if VS Code is running"""
        print("💻 Checking VS Code status...")
        
        try:
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True
            )
            
            if "Visual Studio Code" in result.stdout or "Code Helper" in result.stdout:
                self.status["vscode"] = True
                print("  ✅ VS Code is running")
                return True
            else:
                print("  ⚠️  VS Code is not running")
                return False
                
        except Exception as e:
            print(f"  ❌ Error checking VS Code: {e}")
            return False
            
    def start_monitoring(self):
        """Start extension output monitoring"""
        print("👀 Starting extension monitoring...")
        
        try:
            # Start monitoring in background
            monitor_script = self.project_root / "auto_capture_extension_output.py"
            if monitor_script.exists():
                subprocess.Popen(
                    [sys.executable, str(monitor_script)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                self.status["monitoring"] = True
                print("  ✅ Monitoring started in background")
                return True
            else:
                print("  ❌ Monitor script not found")
                return False
                
        except Exception as e:
            print(f"  ❌ Error starting monitoring: {e}")
            return False
            
    def start_workflow_integration(self):
        """Start workflow integration service"""
        print("🔄 Starting workflow integration...")
        
        try:
            # Start workflow integration in background
            workflow_script = self.project_root / "openai_aican_workflow_integration.py"
            if workflow_script.exists():
                subprocess.Popen(
                    [sys.executable, str(workflow_script)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                self.status["workflows"] = True
                print("  ✅ Workflow integration started")
                return True
            else:
                print("  ❌ Workflow script not found")
                return False
                
        except Exception as e:
            print(f"  ❌ Error starting workflows: {e}")
            return False
            
    def test_integration(self):
        """Test the complete integration"""
        print("\n🧪 Testing integration...")
        
        # Test OpenAI connection
        test_script = self.project_root / "test_openai_integration.py"
        if test_script.exists():
            try:
                result = subprocess.run(
                    [sys.executable, str(test_script)],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if "success" in result.stdout.lower():
                    print("  ✅ OpenAI API connection successful")
                    return True
                else:
                    print("  ❌ OpenAI API connection failed")
                    return False
            except subprocess.TimeoutExpired:
                print("  ⚠️  Test timed out")
                return False
        else:
            print("  ❌ Test script not found")
            return False
            
    def generate_status_report(self):
        """Generate integration status report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report = {
            "timestamp": timestamp,
            "status": self.status,
            "summary": {
                "total_checks": len(self.status),
                "passed": sum(1 for v in self.status.values() if v),
                "failed": sum(1 for v in self.status.values() if not v)
            }
        }
        
        report_file = self.project_root / f"integration_status_{timestamp}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
            
        return report
        
    def launch_all(self):
        """Launch complete integration"""
        print("=" * 50)
        print("🚀 OpenAI + VS Code + AiCan Integration Launcher")
        print("=" * 50)
        
        # Run all checks and starts
        self.check_api_key()
        self.check_extensions()
        self.check_vscode_running()
        
        if not self.status["vscode"]:
            print("\n🔄 Starting VS Code...")
            subprocess.Popen(["code", str(self.project_root)])
            time.sleep(3)
            self.check_vscode_running()
            
        self.start_monitoring()
        self.start_workflow_integration()
        
        # Test integration
        time.sleep(2)
        self.test_integration()
        
        # Generate report
        report = self.generate_status_report()
        
        # Display summary
        print("\n" + "=" * 50)
        print("📊 Integration Status Summary")
        print("=" * 50)
        
        for component, status in self.status.items():
            icon = "✅" if status else "❌"
            print(f"{icon} {component.replace('_', ' ').title()}: {'Active' if status else 'Failed'}")
            
        print(f"\nTotal: {report['summary']['passed']}/{report['summary']['total_checks']} components active")
        
        if report['summary']['passed'] == report['summary']['total_checks']:
            print("\n🎉 All components successfully integrated!")
            print("\n📝 Quick Commands:")
            print("  • Generate code: Press Ctrl+Shift+G in VS Code")
            print("  • Test API: python test_openai_integration.py")
            print("  • Monitor: python monitor_vscode_extensions.py")
            print("  • Demo: python openai_aican_workflow_integration.py demo")
        else:
            print("\n⚠️  Some components need attention")
            print("Run './restart_vscode_with_env.sh' to reload with environment variables")
            
        print(f"\n📄 Full report saved to: integration_status_{report['timestamp']}.json")
        
        return report['summary']['passed'] == report['summary']['total_checks']


def main():
    """Main entry point"""
    launcher = IntegrationLauncher()
    success = launcher.launch_all()
    
    if success:
        print("\n✅ Integration launcher completed successfully!")
    else:
        print("\n⚠️  Integration launcher completed with warnings")
        print("Please check the status report for details")
        
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()