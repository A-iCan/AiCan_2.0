#!/usr/bin/env python3
"""
Verify AiCan 2.0 Workflow System Deployment
Production verification and status check
"""

import json
import os
from datetime import datetime
from pathlib import Path
import subprocess
import sys

print("🔍 AiCan 2.0 Workflow System - Deployment Verification")
print("="*70)

class DeploymentVerifier:
    def __init__(self):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.checks_passed = 0
        self.checks_total = 0
        
    def verify(self):
        """Run all verification checks"""
        
        # 1. Check deployment files
        print("\n📁 Checking Deployment Files:")
        print("-"*50)
        self.check_deployment_files()
        
        # 2. Check configuration
        print("\n⚙️ Checking Configuration:")
        print("-"*50)
        self.check_configuration()
        
        # 3. Check system components
        print("\n🔧 Checking System Components:")
        print("-"*50)
        self.check_components()
        
        # 4. Check data directories
        print("\n💾 Checking Data Directories:")
        print("-"*50)
        self.check_data_directories()
        
        # 5. Display deployment status
        print("\n📊 Deployment Status:")
        print("-"*50)
        self.display_deployment_status()
        
        # Final verdict
        print("\n" + "="*70)
        success_rate = (self.checks_passed / self.checks_total * 100) if self.checks_total > 0 else 0
        
        if success_rate == 100:
            print("✅ DEPLOYMENT VERIFICATION: PASSED")
            print("   The AiCan 2.0 Workflow System is fully deployed and ready!")
        elif success_rate >= 80:
            print("⚠️ DEPLOYMENT VERIFICATION: MOSTLY COMPLETE")
            print(f"   {self.checks_passed}/{self.checks_total} checks passed ({success_rate:.0f}%)")
        else:
            print("❌ DEPLOYMENT VERIFICATION: FAILED")
            print(f"   Only {self.checks_passed}/{self.checks_total} checks passed ({success_rate:.0f}%)")
        
        print("="*70)
        
        # Show how to start the system
        if success_rate >= 80:
            print("\n🚀 To start the workflow system:")
            print("   1. Fix any import issues with: pip install redis")
            print("   2. Or run in simulation mode: python3 demonstrate_complete_workflow.py")
            print("\n📚 Quick Start Guide:")
            print("   - Configuration: workflow_config.json")
            print("   - Deployment Report: deployment_report_*.json")
            print("   - Documentation: WORKFLOW_DEPLOYMENT_README.md")
    
    def check_deployment_files(self):
        """Check if deployment files exist"""
        files = [
            ("Deployment Script", "deploy_workflow_system.py"),
            ("Startup Script", "start_workflow_services.py"),
            ("Configuration", "workflow_config.json"),
            ("Environment File", ".env"),
            ("Service File", "aican-workflow.service"),
            ("Deployment README", "WORKFLOW_DEPLOYMENT_README.md")
        ]
        
        for name, filename in files:
            path = self.base_dir / filename
            exists = path.exists()
            self.check(name, exists)
    
    def check_configuration(self):
        """Check configuration validity"""
        config_file = self.base_dir / "workflow_config.json"
        
        if config_file.exists():
            try:
                with open(config_file) as f:
                    config = json.load(f)
                
                # Check key configuration items
                self.check("Valid JSON", True)
                self.check("Version", config.get("workflow_system", {}).get("version") == "2.0.0")
                self.check("Environment", config.get("workflow_system", {}).get("environment") == "production")
                self.check("Monitoring Enabled", config.get("workflow_system", {}).get("settings", {}).get("enable_monitoring", False))
                
                # Check deployment report
                reports = list(self.base_dir.glob("deployment_report_*.json"))
                self.check("Deployment Report", len(reports) > 0)
                
            except Exception as e:
                self.check("Configuration Valid", False)
        else:
            self.check("Configuration File", False)
    
    def check_components(self):
        """Check workflow system components"""
        components = [
            ("Tool Registry", "aican/tools/tool_registry.py"),
            ("Complete Tool Set", "aican/tools/complete_tool_set.py"),
            ("Workflow System", "aican/workflows/complete_workflow_system.py"),
            ("Event System", "aican/workflows/event_driven_workflow.py"),
            ("Monitoring System", "aican/workflows/workflow_monitoring_analytics.py"),
            ("Workflow Agents", "aican/agents/complete_workflow_agents.py"),
            ("Workflow Templates", "aican/workflows/workflow_templates.py"),
            ("Integration Tests", "test_workflow_integration.py")
        ]
        
        for name, path in components:
            full_path = self.base_dir / path
            exists = full_path.exists()
            self.check(name, exists)
    
    def check_data_directories(self):
        """Check data directories"""
        dirs = [
            ("Workflows Data", "data/workflows"),
            ("Metrics Data", "data/metrics"),
            ("Reports Data", "data/reports"),
            ("Logs Directory", "logs"),
            ("Temp Directory", "temp")
        ]
        
        for name, path in dirs:
            full_path = self.base_dir / path
            exists = full_path.exists()
            self.check(name, exists)
        
        # Check workflow state
        state_file = self.base_dir / "data" / "workflow_state.json"
        if state_file.exists():
            try:
                with open(state_file) as f:
                    state = json.load(f)
                self.check("Workflow State", state.get("status") == "active")
            except:
                self.check("Workflow State", False)
        else:
            self.check("Workflow State File", False)
    
    def display_deployment_status(self):
        """Display deployment status summary"""
        # Load deployment report if exists
        reports = list(self.base_dir.glob("deployment_report_*.json"))
        
        if reports:
            latest_report = max(reports, key=lambda p: p.stat().st_mtime)
            
            try:
                with open(latest_report) as f:
                    report = json.load(f)
                
                print(f"Deployment ID: {report.get('deployment_id', 'N/A')}")
                print(f"Deployed At: {report.get('timestamp', 'N/A')}")
                print(f"Version: {report.get('version', 'N/A')}")
                print(f"Status: {report.get('status', 'N/A')}")
                
                # Component status
                components = report.get('components', {})
                if components:
                    print("\nComponent Status:")
                    for comp, info in components.items():
                        status = info.get('status', 'unknown')
                        print(f"  - {comp}: {status}")
                
            except Exception as e:
                print(f"Error reading deployment report: {e}")
        else:
            print("No deployment report found")
    
    def check(self, name, passed):
        """Record check result"""
        self.checks_total += 1
        if passed:
            self.checks_passed += 1
            print(f"  ✅ {name}")
        else:
            print(f"  ❌ {name}")

def main():
    verifier = DeploymentVerifier()
    verifier.verify()

if __name__ == "__main__":
    main()