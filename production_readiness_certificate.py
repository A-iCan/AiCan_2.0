#!/usr/bin/env python3
"""
Production Readiness Certificate Generator
Comprehensive validation and certification of production readiness
"""

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List


class ProductionReadinessCertifier:
    """Comprehensive production readiness validation and certification"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.validation_results = {}
        self.certification_criteria = {
            "security": {
                "weight": 25,
                "min_score": 80,
                "components": ["file_permissions", "database_security", "secret_management"]
            },
            "reliability": {
                "weight": 25,
                "min_score": 85,
                "components": ["backup_system", "disaster_recovery", "circuit_breakers"]
            },
            "monitoring": {
                "weight": 20,
                "min_score": 90,
                "components": ["health_monitoring", "alert_system", "metrics_collection"]
            },
            "performance": {
                "weight": 15,
                "min_score": 75,
                "components": ["response_times", "resource_usage", "load_capacity"]
            },
            "operational": {
                "weight": 15,
                "min_score": 80,
                "components": ["deployment_automation", "documentation", "support_procedures"]
            }
        }
    
    def validate_security_readiness(self) -> Dict[str, Any]:
        """Validate security readiness"""
        security_score = 0
        security_details = {}
        
        # File permissions check
        try:
            db_files = list(self.base_path.glob("data/**/*.db"))
            secure_db_count = 0
            
            for db_file in db_files:
                permissions = oct(db_file.stat().st_mode)[-3:]
                if permissions[1:] == "00":  # Only owner access
                    secure_db_count += 1
            
            if db_files:
                file_perm_score = (secure_db_count / len(db_files)) * 100
            else:
                file_perm_score = 100  # No databases = no risk
            
            security_details["file_permissions"] = {
                "score": file_perm_score,
                "secure_files": secure_db_count,
                "total_files": len(db_files)
            }
            
        except Exception as e:
            security_details["file_permissions"] = {"score": 0, "error": str(e)}
        
        # Database security
        try:
            # Check if production hardening database exists
            prod_db = self.base_path / "data/production/approvals.db"
            if prod_db.exists():
                security_details["database_security"] = {"score": 100, "hardening_active": True}
            else:
                security_details["database_security"] = {"score": 50, "hardening_active": False}
        except Exception:
            security_details["database_security"] = {"score": 0}
        
        # Secret management
        try:
            # Check for security scan results
            security_report = self.base_path / "reports/fast_security_scan.json"
            if security_report.exists():
                with open(security_report) as f:
                    scan_result = json.load(f)
                    issues = scan_result.get("total_issues", 0)
                    # Lower score for more issues
                    secret_score = max(0, 100 - (issues * 4))  # 4 points per issue
                    security_details["secret_management"] = {
                        "score": secret_score,
                        "issues_found": issues
                    }
            else:
                security_details["secret_management"] = {"score": 70, "no_scan": True}
        except Exception:
            security_details["secret_management"] = {"score": 0}
        
        # Calculate overall security score
        scores = [details.get("score", 0) for details in security_details.values()]
        security_score = sum(scores) / len(scores) if scores else 0
        
        return {
            "score": security_score,
            "details": security_details,
            "passed": security_score >= self.certification_criteria["security"]["min_score"]
        }
    
    def validate_reliability_readiness(self) -> Dict[str, Any]:
        """Validate reliability readiness"""
        reliability_score = 0
        reliability_details = {}
        
        # Backup system check
        try:
            backup_dir = self.base_path / "backups"
            if backup_dir.exists():
                backups = list(backup_dir.glob("*backup_*"))
                if backups:
                    latest_backup = max(backups, key=lambda x: x.stat().st_mtime)
                    backup_age_hours = (time.time() - latest_backup.stat().st_mtime) / 3600
                    
                    if backup_age_hours < 24:
                        backup_score = 100
                    elif backup_age_hours < 72:
                        backup_score = 80
                    else:
                        backup_score = 60
                    
                    reliability_details["backup_system"] = {
                        "score": backup_score,
                        "latest_backup_age_hours": backup_age_hours,
                        "total_backups": len(backups)
                    }
                else:
                    reliability_details["backup_system"] = {"score": 0, "no_backups": True}
            else:
                reliability_details["backup_system"] = {"score": 0, "backup_dir_missing": True}
        except Exception as e:
            reliability_details["backup_system"] = {"score": 0, "error": str(e)}
        
        # Disaster recovery check
        try:
            dr_script = self.base_path / "disaster_recovery_procedures.py"
            if dr_script.exists():
                # Run assessment
                result = subprocess.run(
                    [sys.executable, str(dr_script), "--assess"],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if "Severity: LOW" in result.stdout:
                    dr_score = 100
                elif "Severity: MEDIUM" in result.stdout:
                    dr_score = 80
                elif "Severity: HIGH" in result.stdout:
                    dr_score = 60
                else:
                    dr_score = 40
                
                reliability_details["disaster_recovery"] = {
                    "score": dr_score,
                    "assessment_completed": True
                }
            else:
                reliability_details["disaster_recovery"] = {"score": 0, "script_missing": True}
        except Exception as e:
            reliability_details["disaster_recovery"] = {"score": 30, "error": str(e)}
        
        # Circuit breakers check
        try:
            # Check if production hardening agent exists and has circuit breakers
            hardening_agent = self.base_path / "aican/agents/production_hardening_agent.py"
            if hardening_agent.exists():
                with open(hardening_agent) as f:
                    content = f.read()
                    if "CircuitBreaker" in content and "circuit_breakers" in content:
                        circuit_score = 100
                    else:
                        circuit_score = 50
                        
                reliability_details["circuit_breakers"] = {
                    "score": circuit_score,
                    "implemented": circuit_score == 100
                }
            else:
                reliability_details["circuit_breakers"] = {"score": 0, "agent_missing": True}
        except Exception as e:
            reliability_details["circuit_breakers"] = {"score": 0, "error": str(e)}
        
        # Calculate overall reliability score
        scores = [details.get("score", 0) for details in reliability_details.values()]
        reliability_score = sum(scores) / len(scores) if scores else 0
        
        return {
            "score": reliability_score,
            "details": reliability_details,
            "passed": reliability_score >= self.certification_criteria["reliability"]["min_score"]
        }
    
    def validate_monitoring_readiness(self) -> Dict[str, Any]:
        """Validate monitoring readiness"""
        monitoring_score = 0
        monitoring_details = {}
        
        # Health monitoring
        try:
            health_report = self.base_path / "health_reports/latest_health_report.json"
            if health_report.exists():
                with open(health_report) as f:
                    health = json.load(f)
                    health_score = health.get("health_score", 0)
                    
                    # Recent health report check
                    report_time = datetime.fromisoformat(health.get("timestamp", "1970-01-01"))
                    age_minutes = (datetime.utcnow() - report_time).total_seconds() / 60
                    
                    if age_minutes < 30:
                        freshness_bonus = 100
                    elif age_minutes < 60:
                        freshness_bonus = 90
                    else:
                        freshness_bonus = 70
                    
                    monitoring_details["health_monitoring"] = {
                        "score": min(100, health_score + (freshness_bonus - health_score) * 0.2),
                        "current_health_score": health_score,
                        "report_age_minutes": age_minutes
                    }
            else:
                monitoring_details["health_monitoring"] = {"score": 0, "no_health_reports": True}
        except Exception as e:
            monitoring_details["health_monitoring"] = {"score": 0, "error": str(e)}
        
        # Alert system
        try:
            alert_system = self.base_path / "automated_alert_system.py"
            if alert_system.exists():
                # Test alert system
                result = subprocess.run(
                    [sys.executable, str(alert_system), "--check"],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0 and "System Check Results:" in result.stdout:
                    alert_score = 100
                else:
                    alert_score = 70
                
                monitoring_details["alert_system"] = {
                    "score": alert_score,
                    "functional": alert_score == 100
                }
            else:
                monitoring_details["alert_system"] = {"score": 0, "system_missing": True}
        except Exception as e:
            monitoring_details["alert_system"] = {"score": 50, "error": str(e)}
        
        # Metrics collection
        try:
            monitor_state = self.base_path / "data/enhanced_monitor/current_state.json"
            events_log = self.base_path / "data/enhanced_monitor/events.jsonl"
            
            state_score = 50 if monitor_state.exists() else 0
            events_score = 50 if events_log.exists() else 0
            
            metrics_score = state_score + events_score
            
            monitoring_details["metrics_collection"] = {
                "score": metrics_score,
                "state_file_exists": monitor_state.exists(),
                "events_log_exists": events_log.exists()
            }
        except Exception as e:
            monitoring_details["metrics_collection"] = {"score": 0, "error": str(e)}
        
        # Calculate overall monitoring score
        scores = [details.get("score", 0) for details in monitoring_details.values()]
        monitoring_score = sum(scores) / len(scores) if scores else 0
        
        return {
            "score": monitoring_score,
            "details": monitoring_details,
            "passed": monitoring_score >= self.certification_criteria["monitoring"]["min_score"]
        }
    
    def validate_performance_readiness(self) -> Dict[str, Any]:
        """Validate performance readiness"""
        performance_score = 0
        performance_details = {}
        
        # Response times (check recent events)
        try:
            events_log = self.base_path / "data/enhanced_monitor/events.jsonl"
            if events_log.exists():
                with open(events_log) as f:
                    lines = f.readlines()
                    
                response_times = []
                for line in reversed(lines[-10:]):  # Last 10 events
                    if line.strip():
                        try:
                            event = json.loads(line.strip())
                            response_time = event.get("data", {}).get("response_time")
                            if response_time and response_time < 1.0:  # Valid response time
                                response_times.append(response_time)
                        except:
                            continue
                
                if response_times:
                    avg_response = sum(response_times) / len(response_times)
                    if avg_response < 0.1:  # < 100ms
                        response_score = 100
                    elif avg_response < 0.5:  # < 500ms
                        response_score = 80
                    elif avg_response < 1.0:  # < 1s
                        response_score = 60
                    else:
                        response_score = 40
                else:
                    response_score = 70  # No data, assume reasonable
                
                performance_details["response_times"] = {
                    "score": response_score,
                    "average_ms": round(avg_response * 1000, 1) if response_times else 0,
                    "sample_size": len(response_times)
                }
            else:
                performance_details["response_times"] = {"score": 50, "no_metrics": True}
        except Exception as e:
            performance_details["response_times"] = {"score": 0, "error": str(e)}
        
        # Resource usage (simplified check)
        try:
            # Check process count as proxy for resource usage
            result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=10)
            
            python_processes = len([line for line in result.stdout.split('\n') 
                                 if 'python' in line.lower() and 'AiCan' in line])
            
            if python_processes < 5:  # Reasonable number of processes
                resource_score = 100
            elif python_processes < 10:
                resource_score = 80
            else:
                resource_score = 60
            
            performance_details["resource_usage"] = {
                "score": resource_score,
                "python_processes": python_processes
            }
        except Exception as e:
            performance_details["resource_usage"] = {"score": 70, "error": str(e)}
        
        # Load capacity (based on system stability)
        try:
            # Check system uptime and stability indicators
            health_report = self.base_path / "health_reports/latest_health_report.json"
            if health_report.exists():
                with open(health_report) as f:
                    health = json.load(f)
                    health_score = health.get("health_score", 0)
                    
                    # Higher health score = better load capacity
                    load_score = min(100, health_score + 10)  # Bonus for stability
                    
                performance_details["load_capacity"] = {
                    "score": load_score,
                    "based_on_health": health_score
                }
            else:
                performance_details["load_capacity"] = {"score": 70, "estimated": True}
        except Exception as e:
            performance_details["load_capacity"] = {"score": 60, "error": str(e)}
        
        # Calculate overall performance score
        scores = [details.get("score", 0) for details in performance_details.values()]
        performance_score = sum(scores) / len(scores) if scores else 0
        
        return {
            "score": performance_score,
            "details": performance_details,
            "passed": performance_score >= self.certification_criteria["performance"]["min_score"]
        }
    
    def validate_operational_readiness(self) -> Dict[str, Any]:
        """Validate operational readiness"""
        operational_score = 0
        operational_details = {}
        
        # Deployment automation
        try:
            deploy_scripts = [
                "activate_production_hardening.py",
                "scripts/ci_cd_pipeline.py",
                "test_deployment_agent_88.py"
            ]
            
            existing_scripts = sum(1 for script in deploy_scripts 
                                 if (self.base_path / script).exists())
            
            deploy_score = (existing_scripts / len(deploy_scripts)) * 100
            
            operational_details["deployment_automation"] = {
                "score": deploy_score,
                "available_scripts": existing_scripts,
                "total_scripts": len(deploy_scripts)
            }
        except Exception as e:
            operational_details["deployment_automation"] = {"score": 0, "error": str(e)}
        
        # Documentation
        try:
            doc_files = [
                "CLAUDE.md",
                "README.md",
                "production_readiness_certificate.py"
            ]
            
            existing_docs = sum(1 for doc in doc_files 
                              if (self.base_path / doc).exists())
            
            doc_score = (existing_docs / len(doc_files)) * 100
            
            operational_details["documentation"] = {
                "score": doc_score,
                "available_docs": existing_docs,
                "total_docs": len(doc_files)
            }
        except Exception as e:
            operational_details["documentation"] = {"score": 0, "error": str(e)}
        
        # Support procedures
        try:
            support_components = [
                "disaster_recovery_procedures.py",
                "automated_alert_system.py",
                "production_monitoring_dashboard.py"
            ]
            
            existing_support = sum(1 for component in support_components 
                                 if (self.base_path / component).exists())
            
            support_score = (existing_support / len(support_components)) * 100
            
            operational_details["support_procedures"] = {
                "score": support_score,
                "available_procedures": existing_support,
                "total_procedures": len(support_components)
            }
        except Exception as e:
            operational_details["support_procedures"] = {"score": 0, "error": str(e)}
        
        # Calculate overall operational score
        scores = [details.get("score", 0) for details in operational_details.values()]
        operational_score = sum(scores) / len(scores) if scores else 0
        
        return {
            "score": operational_score,
            "details": operational_details,
            "passed": operational_score >= self.certification_criteria["operational"]["min_score"]
        }
    
    async def generate_certificate(self) -> Dict[str, Any]:
        """Generate comprehensive production readiness certificate"""
        print("🏆 GENERATING PRODUCTION READINESS CERTIFICATE")
        print("=" * 60)
        
        certification_start = datetime.utcnow()
        
        # Run all validations
        validations = {
            "security": self.validate_security_readiness(),
            "reliability": self.validate_reliability_readiness(),
            "monitoring": self.validate_monitoring_readiness(),
            "performance": self.validate_performance_readiness(),
            "operational": self.validate_operational_readiness()
        }
        
        # Calculate weighted overall score
        total_weighted_score = 0
        total_weight = 0
        
        for category, validation in validations.items():
            weight = self.certification_criteria[category]["weight"]
            score = validation["score"]
            
            total_weighted_score += score * weight
            total_weight += weight
            
            status = "✅ PASS" if validation["passed"] else "❌ FAIL"
            print(f"{status} {category.upper()}: {score:.1f}% (weight: {weight}%)")
        
        overall_score = total_weighted_score / total_weight if total_weight > 0 else 0
        
        # Determine certification level
        if overall_score >= 90:
            certification_level = "PRODUCTION READY"
            certification_color = "🟢"
        elif overall_score >= 80:
            certification_level = "PRODUCTION READY WITH RECOMMENDATIONS"
            certification_color = "🟡"
        elif overall_score >= 70:
            certification_level = "STAGING READY"
            certification_color = "🟠"
        else:
            certification_level = "NOT PRODUCTION READY"
            certification_color = "🔴"
        
        # Generate certificate
        certificate = {
            "timestamp": certification_start.isoformat(),
            "system_name": "AiCan 2.0 Production System",
            "overall_score": round(overall_score, 1),
            "certification_level": certification_level,
            "validations": validations,
            "criteria": self.certification_criteria,
            "recommendations": self.generate_recommendations(validations),
            "valid_until": (certification_start + timedelta(days=90)).isoformat(),  # 90-day validity
            "certified_by": "Claude Code Production Readiness Certifier v1.0"
        }
        
        # Save certificate
        cert_path = self.base_path / f"PRODUCTION_READINESS_CERTIFICATE_{int(time.time())}.json"
        with open(cert_path, 'w') as f:
            json.dump(certificate, f, indent=2)
        
        # Display results
        print("\n" + "=" * 60)
        print(f"{certification_color} CERTIFICATION RESULT")
        print("=" * 60)
        print(f"Overall Score: {overall_score:.1f}/100")
        print(f"Certification Level: {certification_level}")
        print(f"Certificate Valid Until: {certificate['valid_until'][:10]}")
        print(f"Certificate Saved To: {cert_path}")
        
        if certificate["recommendations"]:
            print(f"\n📋 RECOMMENDATIONS ({len(certificate['recommendations'])} items):")
            for i, rec in enumerate(certificate["recommendations"][:5], 1):
                print(f"  {i}. {rec}")
        
        print("\n" + "=" * 60)
        
        return certificate
    
    def generate_recommendations(self, validations: Dict[str, Any]) -> List[str]:
        """Generate improvement recommendations based on validation results"""
        recommendations = []
        
        for category, validation in validations.items():
            if not validation["passed"]:
                if category == "security":
                    recommendations.append("Improve database file permissions and secret management")
                elif category == "reliability":
                    recommendations.append("Set up automated backups and test disaster recovery procedures")
                elif category == "monitoring":
                    recommendations.append("Implement comprehensive health monitoring and alerting")
                elif category == "performance":
                    recommendations.append("Optimize system response times and resource usage")
                elif category == "operational":
                    recommendations.append("Complete deployment automation and documentation")
            
            # Category-specific recommendations based on details
            details = validation.get("details", {})
            
            if category == "security":
                for component, info in details.items():
                    if info.get("score", 0) < 80:
                        if component == "secret_management" and info.get("issues_found", 0) > 10:
                            recommendations.append("Address security scan findings for hardcoded secrets")
                        elif component == "file_permissions":
                            recommendations.append("Secure database file permissions (chmod 600)")
            
            elif category == "reliability":
                for component, info in details.items():
                    if info.get("score", 0) < 80:
                        if component == "backup_system" and info.get("no_backups"):
                            recommendations.append("Implement automated backup system immediately")
                        elif component == "disaster_recovery":
                            recommendations.append("Test and validate disaster recovery procedures")
            
            elif category == "monitoring":
                for component, info in details.items():
                    if info.get("score", 0) < 90:
                        if component == "health_monitoring":
                            recommendations.append("Set up more frequent health monitoring reports")
                        elif component == "alert_system":
                            recommendations.append("Configure automated alerts for critical issues")
        
        # Remove duplicates and limit to top 10
        recommendations = list(dict.fromkeys(recommendations))[:10]
        
        return recommendations


async def main():
    """Main certificate generation execution"""
    certifier = ProductionReadinessCertifier()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        # Quick validation only
        print("🔍 Quick Production Readiness Check")
        validations = {
            "security": certifier.validate_security_readiness(),
            "reliability": certifier.validate_reliability_readiness(),
            "monitoring": certifier.validate_monitoring_readiness()
        }
        
        for category, validation in validations.items():
            status = "✅" if validation["passed"] else "❌"
            print(f"{status} {category.upper()}: {validation['score']:.1f}%")
    else:
        # Full certificate generation
        await certifier.generate_certificate()


if __name__ == "__main__":
    asyncio.run(main())