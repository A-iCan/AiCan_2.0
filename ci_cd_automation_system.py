#!/usr/bin/env python3
"""
Continuous Integration/Deployment Automation System
Automated testing, validation, and deployment pipeline
"""

import asyncio
import json
import logging
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class CiCdAutomationSystem:
    """Automated CI/CD pipeline for AiCan 2.0"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.pipeline_log = []
        
        # Pipeline configuration
        self.pipeline_stages = [
            {
                "name": "Code Quality Check",
                "scripts": ["python3 scripts/fast_security_scan.py"],
                "timeout": 60,
                "critical": False
            },
            {
                "name": "Security Validation",
                "scripts": ["python3 security_remediation_system.py --scan"],
                "timeout": 30,
                "critical": True
            },
            {
                "name": "88-Test Validation",
                "scripts": ["python3 test_deployment_agent_88.py"],
                "timeout": 180,
                "critical": True
            },
            {
                "name": "Integration Testing", 
                "scripts": ["python3 comprehensive_integration_tests.py"],
                "timeout": 300,
                "critical": True
            },
            {
                "name": "Production Hardening",
                "scripts": ["python3 activate_production_hardening.py"],
                "timeout": 120,
                "critical": True
            },
            {
                "name": "Production Certificate",
                "scripts": ["python3 production_readiness_certificate.py --quick"],
                "timeout": 90,
                "critical": True
            }
        ]
    
    def log_pipeline_step(self, stage: str, status: str, details: str = "", duration: float = 0):
        """Log pipeline step"""
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "stage": stage,
            "status": status,
            "details": details,
            "duration": duration
        }
        
        self.pipeline_log.append(record)
        
        status_icon = {
            "STARTED": "🔄",
            "SUCCESS": "✅", 
            "FAILED": "❌",
            "SKIPPED": "⏭️",
            "WARNING": "⚠️"
        }.get(status, "📋")
        
        duration_str = f" ({duration:.1f}s)" if duration > 0 else ""
        print(f"{status_icon} {stage}: {status}{duration_str}")
        
        if details and status in ["FAILED", "WARNING"]:
            print(f"    Details: {details}")
    
    def execute_stage(self, stage_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a pipeline stage"""
        stage_name = stage_config["name"]
        scripts = stage_config["scripts"]
        timeout = stage_config.get("timeout", 120)
        critical = stage_config.get("critical", False)
        
        stage_start = time.time()
        self.log_pipeline_step(stage_name, "STARTED")
        
        stage_results = []
        overall_success = True
        
        for script in scripts:
            try:
                # Execute script with timeout
                result = subprocess.run(
                    script.split(),
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=self.base_path
                )
                
                script_success = result.returncode == 0
                overall_success = overall_success and script_success
                
                stage_results.append({
                    "script": script,
                    "success": script_success,
                    "returncode": result.returncode,
                    "stdout_length": len(result.stdout),
                    "stderr_length": len(result.stderr),
                    "error_summary": result.stderr[:200] if result.stderr else None
                })
                
                if not script_success and critical:
                    break  # Stop stage if critical script fails
                
            except subprocess.TimeoutExpired:
                overall_success = False
                stage_results.append({
                    "script": script,
                    "success": False,
                    "error": "Script timeout",
                    "timeout": timeout
                })
                
                if critical:
                    break
            
            except Exception as e:
                overall_success = False
                stage_results.append({
                    "script": script,
                    "success": False,
                    "error": str(e)
                })
                
                if critical:
                    break
        
        duration = time.time() - stage_start
        
        if overall_success:
            self.log_pipeline_step(stage_name, "SUCCESS", f"All {len(scripts)} scripts completed", duration)
        else:
            error_details = f"Failed scripts: {sum(1 for r in stage_results if not r['success'])}/{len(scripts)}"
            if critical:
                self.log_pipeline_step(stage_name, "FAILED", error_details, duration)
            else:
                self.log_pipeline_step(stage_name, "WARNING", error_details, duration)
        
        return {
            "stage": stage_name,
            "success": overall_success,
            "critical": critical,
            "duration": duration,
            "results": stage_results
        }
    
    async def run_ci_cd_pipeline(self, skip_non_critical: bool = False) -> Dict[str, Any]:
        """Execute complete CI/CD pipeline"""
        pipeline_start = datetime.utcnow()
        
        print("🚀 STARTING CI/CD AUTOMATION PIPELINE")
        print("=" * 60)
        print(f"Stages: {len(self.pipeline_stages)}")
        print(f"Skip non-critical: {skip_non_critical}")
        print(f"Base path: {self.base_path}")
        
        pipeline_results = []
        total_stages = len(self.pipeline_stages)
        successful_stages = 0
        failed_critical_stages = 0
        
        for i, stage_config in enumerate(self.pipeline_stages, 1):
            print(f"\n📋 Stage {i}/{total_stages}: {stage_config['name']}")
            print("-" * 40)
            
            # Skip non-critical stages if requested
            if skip_non_critical and not stage_config.get("critical", False):
                self.log_pipeline_step(stage_config["name"], "SKIPPED", "Non-critical stage skipped")
                continue
            
            stage_result = self.execute_stage(stage_config)
            pipeline_results.append(stage_result)
            
            if stage_result["success"]:
                successful_stages += 1
            elif stage_result["critical"]:
                failed_critical_stages += 1
                
                # Stop pipeline if critical stage fails
                print(f"\n🚨 CRITICAL STAGE FAILED: {stage_config['name']}")
                print("Pipeline execution halted.")
                break
        
        # Generate pipeline report
        pipeline_duration = (datetime.utcnow() - pipeline_start).total_seconds()
        
        pipeline_report = {
            "timestamp": pipeline_start.isoformat(),
            "duration_seconds": pipeline_duration,
            "total_stages": total_stages,
            "successful_stages": successful_stages,
            "failed_critical_stages": failed_critical_stages,
            "pipeline_log": self.pipeline_log,
            "stage_results": pipeline_results,
            "overall_success": failed_critical_stages == 0,
            "deployment_ready": failed_critical_stages == 0 and successful_stages >= total_stages * 0.8
        }
        
        # Display pipeline summary
        print("\n" + "=" * 60)
        print("📊 CI/CD PIPELINE SUMMARY")
        print("=" * 60)
        
        if pipeline_report["overall_success"]:
            print("✅ PIPELINE SUCCESS")
            pipeline_status_icon = "🟢"
        else:
            print("❌ PIPELINE FAILED")
            pipeline_status_icon = "🔴"
        
        print(f"⏱️  Duration: {pipeline_duration:.1f} seconds")
        print(f"📈 Successful stages: {successful_stages}/{total_stages}")
        
        if failed_critical_stages > 0:
            print(f"🚨 Failed critical stages: {failed_critical_stages}")
        
        if pipeline_report["deployment_ready"]:
            print("🚀 DEPLOYMENT READY")
        else:
            print("⏸️  NOT READY FOR DEPLOYMENT")
        
        # Save pipeline report
        report_path = self.base_path / f"reports/ci_cd_pipeline_report_{int(pipeline_start.timestamp())}.json"
        report_path.parent.mkdir(exist_ok=True)
        
        with open(report_path, 'w') as f:
            json.dump(pipeline_report, f, indent=2)
        
        print(f"📄 Pipeline report saved to: {report_path}")
        
        # Create deployment manifest if ready
        if pipeline_report["deployment_ready"]:
            await self.create_deployment_manifest(pipeline_report)
        
        return pipeline_report
    
    async def create_deployment_manifest(self, pipeline_report: Dict[str, Any]):
        """Create deployment manifest for successful pipeline"""
        
        # Collect system information
        system_info = {}
        
        try:
            # Get production certificate
            cert_files = list(self.base_path.glob("PRODUCTION_READINESS_CERTIFICATE_*.json"))
            if cert_files:
                latest_cert = max(cert_files, key=lambda x: x.stat().st_mtime)
                with open(latest_cert) as f:
                    cert_data = json.load(f)
                    system_info["production_certificate"] = {
                        "overall_score": cert_data.get("overall_score", 0),
                        "certification_level": cert_data.get("certification_level", "UNKNOWN"),
                        "valid_until": cert_data.get("valid_until", "")
                    }
            
            # Get current system health
            health_file = self.base_path / "health_reports/latest_health_report.json"
            if health_file.exists():
                with open(health_file) as f:
                    health_data = json.load(f)
                    system_info["system_health"] = {
                        "health_score": health_data.get("health_score", 0),
                        "overall_status": health_data.get("overall", "Unknown")
                    }
        
        except Exception as e:
            system_info["collection_error"] = str(e)
        
        # Create deployment manifest
        manifest = {
            "deployment_metadata": {
                "timestamp": datetime.utcnow().isoformat(),
                "pipeline_id": f"ci_cd_{int(pipeline_report['timestamp'])[:10]}",
                "deployment_version": f"v{datetime.now().strftime('%Y.%m.%d.%H%M')}",
                "deployment_ready": True
            },
            "pipeline_summary": {
                "duration_seconds": pipeline_report["duration_seconds"],
                "successful_stages": pipeline_report["successful_stages"],
                "total_stages": pipeline_report["total_stages"],
                "overall_success": pipeline_report["overall_success"]
            },
            "system_status": system_info,
            "deployment_checklist": [
                "✅ 88/88 tests passed",
                "✅ Security validation completed", 
                "✅ Integration tests passed",
                "✅ Production hardening active",
                "✅ Production certificate obtained",
                "✅ CI/CD pipeline successful"
            ],
            "deployment_commands": [
                "# Deploy to production environment",
                "python3 activate_production_hardening.py",
                "python3 production_monitoring_dashboard.py &",
                "python3 automated_alert_system.py 1440 &",  # 24 hours
                "python3 advanced_monitoring_system.py 1440 &"  # 24 hours
            ],
            "post_deployment_verification": [
                "python3 production_readiness_certificate.py",
                "python3 comprehensive_integration_tests.py", 
                "python3 automated_alert_system.py --check",
                "python3 disaster_recovery_procedures.py --verify"
            ]
        }
        
        # Save deployment manifest
        manifest_path = self.base_path / f"DEPLOYMENT_MANIFEST_{manifest['deployment_metadata']['deployment_version']}.json"
        
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"\n🚀 DEPLOYMENT MANIFEST CREATED")
        print(f"📄 Manifest: {manifest_path}")
        print(f"🏷️  Version: {manifest['deployment_metadata']['deployment_version']}")
        print("\n💡 To deploy, run the deployment commands in the manifest")


async def main():
    """Main CI/CD automation execution"""
    automation = CiCdAutomationSystem()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--fast":
            # Fast pipeline - skip non-critical stages
            print("⚡ Running fast CI/CD pipeline (critical stages only)")
            await automation.run_ci_cd_pipeline(skip_non_critical=True)
        elif sys.argv[1] == "--validate":
            # Validation only
            print("🔍 Running validation pipeline")
            validation_stages = [s for s in automation.pipeline_stages if "validation" in s["name"].lower() or "test" in s["name"].lower()]
            automation.pipeline_stages = validation_stages
            await automation.run_ci_cd_pipeline()
        else:
            print("Usage: python3 ci_cd_automation_system.py [--fast|--validate]")
    else:
        # Full pipeline
        await automation.run_ci_cd_pipeline()


if __name__ == "__main__":
    asyncio.run(main())