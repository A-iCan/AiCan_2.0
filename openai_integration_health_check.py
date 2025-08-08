#!/usr/bin/env python3
"""
Automated Health Check System for OpenAI Integration
Continuously monitors and reports on integration health
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List


class IntegrationHealthChecker:
    """Monitor health of OpenAI + VS Code + AiCan integration"""
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.health_status = {
            "api_connection": False,
            "vscode_running": False,
            "extensions_active": False,
            "monitoring_active": False,
            "workflows_active": False,
            "recent_activity": False
        }
        self.health_history = []
        
    def check_api_connection(self) -> bool:
        """Check OpenAI API connectivity"""
        try:
            # Quick API test
            env_file = self.project_root / ".env"
            if env_file.exists():
                with open(env_file, 'r') as f:
                    for line in f:
                        if line.startswith("OPENAI_os.getenv("API_KEY", "default_value")=", 1)[1].strip()) > 10:
                            os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip()
                            
            # Test with simple Python check
            test_cmd = '''python -c "import os; print('ok' if os.getenv('OPENAI_API_KEY') else 'fail')"'''
            result = subprocess.run(test_cmd, shell=True, capture_output=True, text=True)
            
            self.health_status["api_connection"] = "ok" in result.stdout
            return self.health_status["api_connection"]
            
        except Exception as e:
            print(f"API check error: {e}")
            return False
            
    def check_vscode_status(self) -> bool:
        """Check if VS Code is running"""
        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            self.health_status["vscode_running"] = "Visual Studio Code" in result.stdout or "Code Helper" in result.stdout
            return self.health_status["vscode_running"]
        except:
            return False
            
    def check_extensions(self) -> bool:
        """Check if OpenAI extensions are installed"""
        try:
            result = subprocess.run(["code", "--list-extensions"], capture_output=True, text=True)
            extensions = result.stdout.lower()
            self.health_status["extensions_active"] = "openai" in extensions
            return self.health_status["extensions_active"]
        except:
            return False
            
    def check_monitoring(self) -> bool:
        """Check if monitoring processes are running"""
        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            self.health_status["monitoring_active"] = "auto_capture_extension_output.py" in result.stdout
            return self.health_status["monitoring_active"]
        except:
            return False
            
    def check_workflows(self) -> bool:
        """Check if workflow integration is running"""
        try:
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True)
            self.health_status["workflows_active"] = "openai_aican_workflow_integration.py" in result.stdout
            return self.health_status["workflows_active"]
        except:
            return False
            
    def check_recent_activity(self) -> bool:
        """Check for recent integration activity"""
        try:
            # Check for recent files in output directories
            dirs_to_check = [
                self.project_root / "extension_outputs",
                self.project_root / "openai_outputs",
                self.project_root / "fullstack_features",
                self.project_root / "workflow_triggers"
            ]
            
            recent_files = []
            current_time = time.time()
            
            for dir_path in dirs_to_check:
                if dir_path.exists():
                    for file_path in dir_path.iterdir():
                        if file_path.is_file():
                            file_age = current_time - file_path.stat().st_mtime
                            if file_age < 3600:  # Files modified in last hour
                                recent_files.append(file_path)
                                
            self.health_status["recent_activity"] = len(recent_files) > 0
            return self.health_status["recent_activity"]
            
        except:
            return False
            
    def run_health_check(self) -> Dict[str, Any]:
        """Run complete health check"""
        print("🏥 Running Integration Health Check...")
        print("-" * 40)
        
        checks = [
            ("API Connection", self.check_api_connection),
            ("VS Code Running", self.check_vscode_status),
            ("Extensions Active", self.check_extensions),
            ("Monitoring Active", self.check_monitoring),
            ("Workflows Active", self.check_workflows),
            ("Recent Activity", self.check_recent_activity)
        ]
        
        for check_name, check_func in checks:
            status = check_func()
            icon = "✅" if status else "❌"
            print(f"{icon} {check_name}: {'Healthy' if status else 'Issue Detected'}")
            
        # Calculate health score
        health_score = sum(1 for v in self.health_status.values() if v) / len(self.health_status) * 100
        
        # Create health report
        health_report = {
            "timestamp": datetime.now().isoformat(),
            "health_score": health_score,
            "status": self.health_status,
            "overall": "Healthy" if health_score >= 80 else "Degraded" if health_score >= 50 else "Critical"
        }
        
        self.health_history.append(health_report)
        
        print("-" * 40)
        print(f"🏆 Health Score: {health_score:.0f}%")
        print(f"📊 Overall Status: {health_report['overall']}")
        
        return health_report
        
    def auto_fix_issues(self) -> List[str]:
        """Attempt to auto-fix detected issues"""
        fixes_applied = []
        
        if not self.health_status["api_connection"]:
            print("\n🔧 Attempting to fix API connection...")
            # Reload environment
            env_file = self.project_root / ".env"
            if env_file.exists():
                subprocess.run(f"source {env_file}", shell=True)
                fixes_applied.append("Reloaded environment variables")
                
        if not self.health_status["monitoring_active"]:
            print("\n🔧 Starting monitoring service...")
            monitor_script = self.project_root / "auto_capture_extension_output.py"
            if monitor_script.exists():
                subprocess.Popen([sys.executable, str(monitor_script)], 
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                fixes_applied.append("Started monitoring service")
                
        if not self.health_status["workflows_active"]:
            print("\n🔧 Starting workflow integration...")
            workflow_script = self.project_root / "openai_aican_workflow_integration.py"
            if workflow_script.exists():
                subprocess.Popen([sys.executable, str(workflow_script)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                fixes_applied.append("Started workflow integration")
                
        return fixes_applied
        
    def save_health_report(self, report: Dict[str, Any]):
        """Save health report to file"""
        reports_dir = self.project_root / "health_reports"
        reports_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"health_report_{timestamp}.json"
        
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)
            
        # Also save latest report
        latest_file = reports_dir / "latest_health_report.json"
        with open(latest_file, "w") as f:
            json.dump(report, f, indent=2)
            
        return report_file
        
    def continuous_monitoring(self, interval: int = 60):
        """Run continuous health monitoring"""
        print("🔄 Starting Continuous Health Monitoring")
        print(f"Checking every {interval} seconds...")
        print("Press Ctrl+C to stop\n")
        
        try:
            while True:
                report = self.run_health_check()
                
                # Auto-fix if needed
                if report["health_score"] < 100:
                    fixes = self.auto_fix_issues()
                    if fixes:
                        print(f"\n🔧 Applied {len(fixes)} fixes:")
                        for fix in fixes:
                            print(f"  - {fix}")
                            
                # Save report
                report_file = self.save_health_report(report)
                print(f"\n💾 Report saved: {report_file.name}")
                
                print(f"\n⏰ Next check in {interval} seconds...")
                print("=" * 50)
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n👋 Health monitoring stopped")
            self.generate_summary()
            
    def generate_summary(self):
        """Generate monitoring summary"""
        if not self.health_history:
            return
            
        print("\n" + "=" * 50)
        print("📊 Health Monitoring Summary")
        print("=" * 50)
        
        avg_score = sum(r["health_score"] for r in self.health_history) / len(self.health_history)
        
        print(f"Total checks: {len(self.health_history)}")
        print(f"Average health score: {avg_score:.1f}%")
        
        # Count issues
        issue_counts = {}
        for report in self.health_history:
            for key, value in report["status"].items():
                if not value:
                    issue_counts[key] = issue_counts.get(key, 0) + 1
                    
        if issue_counts:
            print("\nMost common issues:")
            for issue, count in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:3]:
                print(f"  - {issue}: {count} occurrences")
        else:
            print("\n✅ No issues detected during monitoring!")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="OpenAI Integration Health Check")
    parser.add_argument("--continuous", action="store_true", help="Run continuous monitoring")
    parser.add_argument("--interval", type=int, default=60, help="Check interval in seconds")
    parser.add_argument("--autofix", action="store_true", help="Auto-fix issues")
    
    args = parser.parse_args()
    
    checker = IntegrationHealthChecker()
    
    if args.continuous:
        checker.continuous_monitoring(args.interval)
    else:
        report = checker.run_health_check()
        
        if args.autofix and report["health_score"] < 100:
            print("\n🔧 Applying auto-fixes...")
            fixes = checker.auto_fix_issues()
            if fixes:
                print(f"Applied {len(fixes)} fixes")
                
                # Re-run check
                print("\n🔄 Re-running health check...")
                report = checker.run_health_check()
                
        # Save report
        report_file = checker.save_health_report(report)
        print(f"\n💾 Report saved to: {report_file}")
        
        # Exit code based on health
        sys.exit(0 if report["health_score"] >= 80 else 1)


if __name__ == "__main__":
    main()