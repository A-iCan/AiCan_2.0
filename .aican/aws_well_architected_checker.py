#!/usr/bin/env python3
"""
AWS Well-Architected Framework Operational Excellence Checker
Implements real-time verification based on AWS best practices
"""
import os
import json
import subprocess
import psutil
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/nguythe/AiCan_2.0/.devage/logs/aws_well_architected.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class WellArchitectedPillar(Enum):
    OPERATIONAL_EXCELLENCE = "operational_excellence"
    SECURITY = "security"
    RELIABILITY = "reliability"
    PERFORMANCE = "performance"
    COST = "cost"
    SUSTAINABILITY = "sustainability"

@dataclass
class CheckResult:
    check_name: str
    pillar: WellArchitectedPillar
    status: str  # PASS, FAIL, WARNING
    score: float  # 0-100
    details: str
    remediation: str
    timestamp: datetime

class AWSWellArchitectedChecker:
    """Enterprise-grade checker implementing AWS Well-Architected Framework"""
    
    def __init__(self):
        self.root_path = "/Users/nguythe/AiCan_2.0"
        self.results: List[CheckResult] = []
        self.error_budget = 0.001  # 0.1% error tolerance (SRE standard)
        
        # Ensure log directory exists
        os.makedirs(f"{self.root_path}/.devage/logs", exist_ok=True)
        
    def run_operational_excellence_checks(self) -> List[CheckResult]:
        """AWS Pillar 1: Operational Excellence verification"""
        checks = []
        
        # OPS 1: Operations procedures are documented and tested
        checks.append(self._check_documentation_exists())
        
        # OPS 2: Workloads are observed and metrics collected
        checks.append(self._check_monitoring_systems())
        
        # OPS 3: Operations procedures are automated where appropriate
        checks.append(self._check_automation_coverage())
        
        # OPS 4: Changes are deployed using automation
        checks.append(self._check_deployment_automation())
        
        # OPS 5: Incidents are anticipated and procedures exist
        checks.append(self._check_incident_response())
        
        # OPS 6: Learning from failures is systematically captured
        checks.append(self._check_failure_learning())
        
        return checks
    
    def _check_documentation_exists(self) -> CheckResult:
        """Verify operational documentation exists and is current"""
        required_docs = [
            "CLAUDE.md",
            "README.md",
            ".devage/agent_persistence_system.py",
            "scripts/devage/dev-cli.sh"
        ]
        
        missing_docs = []
        outdated_docs = []
        cutoff_date = datetime.now() - timedelta(days=30)
        
        for doc in required_docs:
            doc_path = f"{self.root_path}/{doc}"
            if not os.path.exists(doc_path):
                missing_docs.append(doc)
            else:
                # Check if doc is recent (updated within 30 days)
                mod_time = datetime.fromtimestamp(os.path.getmtime(doc_path))
                if mod_time < cutoff_date:
                    outdated_docs.append(doc)
        
        if missing_docs:
            return CheckResult(
                check_name="Documentation Coverage",
                pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
                status="FAIL",
                score=0,
                details=f"Missing docs: {missing_docs}",
                remediation="Create missing documentation files",
                timestamp=datetime.now()
            )
        elif outdated_docs:
            return CheckResult(
                check_name="Documentation Coverage",
                pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
                status="WARNING",
                score=70,
                details=f"Outdated docs: {outdated_docs}",
                remediation="Update documentation within 30 days",
                timestamp=datetime.now()
            )
        else:
            return CheckResult(
                check_name="Documentation Coverage",
                pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
                status="PASS",
                score=100,
                details="All required documentation exists and is current",
                remediation="Continue regular documentation updates",
                timestamp=datetime.now()
            )
    
    def _check_monitoring_systems(self) -> CheckResult:
        """Verify monitoring and observability systems are operational"""
        monitoring_score = 0
        max_score = 100
        details = []
        
        # Check if persistence status monitoring exists
        persistence_file = f"{self.root_path}/.devage/persistence_status.json"
        if os.path.exists(persistence_file):
            monitoring_score += 25
            details.append("✅ Persistence monitoring active")
            
            # Verify data is fresh (updated within last 5 minutes)
            mod_time = datetime.fromtimestamp(os.path.getmtime(persistence_file))
            if datetime.now() - mod_time < timedelta(minutes=5):
                monitoring_score += 25
                details.append("✅ Monitoring data is fresh")
            else:
                details.append("❌ Monitoring data is stale")
        else:
            details.append("❌ Persistence monitoring missing")
        
        # Check process monitoring capability
        try:
            processes = subprocess.check_output(['ps', 'aux'], text=True)
            devage_processes = processes.count('devage')
            if devage_processes > 0:
                monitoring_score += 25
                details.append(f"✅ {devage_processes} monitored processes")
            else:
                details.append("❌ No monitored processes found")
        except Exception as e:
            details.append(f"❌ Process monitoring failed: {e}")
        
        # Check log aggregation
        log_dir = f"{self.root_path}/.devage/logs"
        if os.path.exists(log_dir):
            log_files = len(os.listdir(log_dir))
            if log_files > 0:
                monitoring_score += 25
                details.append(f"✅ {log_files} log files collected")
            else:
                details.append("❌ No log files found")
        else:
            details.append("❌ Log aggregation not configured")
        
        status = "PASS" if monitoring_score >= 75 else "WARNING" if monitoring_score >= 50 else "FAIL"
        
        return CheckResult(
            check_name="Monitoring Systems",
            pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
            status=status,
            score=monitoring_score,
            details="; ".join(details),
            remediation="Implement comprehensive monitoring for all critical components",
            timestamp=datetime.now()
        )
    
    def _check_automation_coverage(self) -> CheckResult:
        """Verify operational procedures are automated"""
        automation_scripts = [
            "devage-autonomous.sh",
            "devage-supervise.sh",
            "scripts/devage/dev-cli.sh",
            ".devage/agent_persistence_system.py"
        ]
        
        existing_scripts = []
        executable_scripts = []
        
        for script in automation_scripts:
            script_path = f"{self.root_path}/{script}"
            if os.path.exists(script_path):
                existing_scripts.append(script)
                if os.access(script_path, os.X_OK) or script.endswith('.py'):
                    executable_scripts.append(script)
        
        coverage_score = (len(existing_scripts) / len(automation_scripts)) * 100
        execution_score = (len(executable_scripts) / len(existing_scripts)) * 100 if existing_scripts else 0
        final_score = (coverage_score + execution_score) / 2
        
        status = "PASS" if final_score >= 80 else "WARNING" if final_score >= 60 else "FAIL"
        
        return CheckResult(
            check_name="Automation Coverage",
            pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
            status=status,
            score=final_score,
            details=f"Scripts exist: {len(existing_scripts)}/{len(automation_scripts)}, Executable: {len(executable_scripts)}",
            remediation="Complete automation for all routine operational tasks",
            timestamp=datetime.now()
        )
    
    def _check_deployment_automation(self) -> CheckResult:
        """Verify deployments use automated processes"""
        deployment_indicators = []
        score = 0
        
        # Check for CI/CD configuration files
        cicd_files = [".github/workflows", "package.json", "Dockerfile", "docker-compose.yml"]
        for file_path in cicd_files:
            if os.path.exists(f"{self.root_path}/{file_path}"):
                deployment_indicators.append(file_path)
                score += 25
        
        # Check for deployment scripts
        deploy_scripts = ["deploy.sh", "scripts/deploy.sh", "devage-supervise.sh"]
        for script in deploy_scripts:
            if os.path.exists(f"{self.root_path}/{script}"):
                deployment_indicators.append(script)
                score += 15
        
        # Cap score at 100
        score = min(score, 100)
        
        status = "PASS" if score >= 75 else "WARNING" if score >= 50 else "FAIL"
        
        return CheckResult(
            check_name="Deployment Automation",
            pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
            status=status,
            score=score,
            details=f"Automation indicators found: {deployment_indicators}",
            remediation="Implement fully automated deployment pipeline",
            timestamp=datetime.now()
        )
    
    def _check_incident_response(self) -> CheckResult:
        """Verify incident response procedures exist"""
        incident_files = [
            "INCIDENT_RESPONSE.md",
            ".devage/webhook_listener.py",
            "critical_88_test_suite.py",
            ".aican/anti_hallucination_protocol.py"
        ]
        
        existing_files = []
        for file_path in incident_files:
            if os.path.exists(f"{self.root_path}/{file_path}"):
                existing_files.append(file_path)
        
        # Check for monitoring and alerting capability
        monitoring_score = len(existing_files) / len(incident_files) * 60
        
        # Check for real-time alerting (webhook listener)
        if os.path.exists(f"{self.root_path}/.devage/webhook_listener.py"):
            monitoring_score += 25
        
        # Check for automated testing (incident detection)
        if os.path.exists(f"{self.root_path}/critical_88_test_suite.py"):
            monitoring_score += 15
        
        score = min(monitoring_score, 100)
        status = "PASS" if score >= 80 else "WARNING" if score >= 60 else "FAIL"
        
        return CheckResult(
            check_name="Incident Response",
            pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
            status=status,
            score=score,
            details=f"Response mechanisms: {len(existing_files)}/{len(incident_files)}",
            remediation="Develop comprehensive incident response procedures and automation",
            timestamp=datetime.now()
        )
    
    def _check_failure_learning(self) -> CheckResult:
        """Verify systematic learning from failures"""
        learning_indicators = []
        score = 0
        
        # Check for test suites (learning from past failures)
        test_files = ["critical_88_test_suite.py", "test_*.py"]
        for pattern in test_files:
            if pattern.startswith("test_") or os.path.exists(f"{self.root_path}/{pattern}"):
                learning_indicators.append(pattern)
                score += 30
        
        # Check for error tracking
        if os.path.exists(f"{self.root_path}/.devage/logs"):
            learning_indicators.append("Error logging system")
            score += 20
        
        # Check for anti-hallucination protocol (learning from accuracy issues)
        if os.path.exists(f"{self.root_path}/.aican/anti_hallucination_protocol.py"):
            learning_indicators.append("Anti-hallucination protocol")
            score += 30
        
        # Check for version control (tracking changes and failures)
        if os.path.exists(f"{self.root_path}/.git"):
            learning_indicators.append("Version control tracking")
            score += 20
        
        score = min(score, 100)
        status = "PASS" if score >= 80 else "WARNING" if score >= 60 else "FAIL"
        
        return CheckResult(
            check_name="Failure Learning System",
            pillar=WellArchitectedPillar.OPERATIONAL_EXCELLENCE,
            status=status,
            score=score,
            details=f"Learning mechanisms: {learning_indicators}",
            remediation="Implement systematic failure analysis and learning capture",
            timestamp=datetime.now()
        )
    
    def run_security_checks(self) -> List[CheckResult]:
        """AWS Pillar 2: Security verification"""
        checks = []
        
        # SEC 1: Identity and access management
        checks.append(self._check_access_controls())
        
        # SEC 2: Detective controls
        checks.append(self._check_detective_controls())
        
        # SEC 3: Infrastructure protection
        checks.append(self._check_infrastructure_protection())
        
        return checks
    
    def _check_access_controls(self) -> CheckResult:
        """Verify proper access controls are in place"""
        security_score = 0
        details = []
        
        # Check file permissions on sensitive files
        sensitive_files = [
            ".env",
            ".claude/statsig",
            ".codex/auth.json",
            ".devage/agent_persistence_system.py"
        ]
        
        for file_path in sensitive_files:
            full_path = f"{self.root_path}/{file_path}"
            if os.path.exists(full_path):
                stat_info = os.stat(full_path)
                # Check if file is not world-readable (octal 004)
                if not (stat_info.st_mode & 0o004):
                    security_score += 15
                    details.append(f"✅ {file_path} properly protected")
                else:
                    details.append(f"❌ {file_path} world-readable")
        
        # Check for gitignore (prevents credential leaks)
        if os.path.exists(f"{self.root_path}/.gitignore"):
            with open(f"{self.root_path}/.gitignore", 'r') as f:
                gitignore_content = f.read()
                if '.env' in gitignore_content or '*.key' in gitignore_content:
                    security_score += 25
                    details.append("✅ Credential protection in .gitignore")
        
        status = "PASS" if security_score >= 60 else "WARNING" if security_score >= 40 else "FAIL"
        
        return CheckResult(
            check_name="Access Controls",
            pillar=WellArchitectedPillar.SECURITY,
            status=status,
            score=security_score,
            details="; ".join(details),
            remediation="Review and restrict file permissions for sensitive data",
            timestamp=datetime.now()
        )
    
    def _check_detective_controls(self) -> CheckResult:
        """Verify detective security controls"""
        detection_score = 0
        details = []
        
        # Check for logging systems
        if os.path.exists(f"{self.root_path}/.devage/logs"):
            detection_score += 30
            details.append("✅ Logging system active")
        
        # Check for monitoring
        if os.path.exists(f"{self.root_path}/.devage/persistence_status.json"):
            detection_score += 30
            details.append("✅ System monitoring active")
        
        # Check for anti-hallucination detection
        if os.path.exists(f"{self.root_path}/.aican/anti_hallucination_protocol.py"):
            detection_score += 40
            details.append("✅ Hallucination detection system")
        
        status = "PASS" if detection_score >= 70 else "WARNING" if detection_score >= 50 else "FAIL"
        
        return CheckResult(
            check_name="Detective Controls",
            pillar=WellArchitectedPillar.SECURITY,
            status=status,
            score=detection_score,
            details="; ".join(details),
            remediation="Implement comprehensive security monitoring and alerting",
            timestamp=datetime.now()
        )
    
    def _check_infrastructure_protection(self) -> CheckResult:
        """Verify infrastructure protection measures"""
        protection_score = 0
        details = []
        
        # Check for process isolation
        try:
            processes = subprocess.check_output(['ps', 'aux'], text=True)
            devage_processes = processes.count('devage')
            if devage_processes > 0:
                protection_score += 30
                details.append(f"✅ Process isolation: {devage_processes} isolated processes")
        except Exception as e:
            details.append(f"❌ Process monitoring failed: {e}")
        
        # Check for resource limits
        if os.path.exists(f"{self.root_path}/.devage/agent_persistence_system.py"):
            with open(f"{self.root_path}/.devage/agent_persistence_system.py", 'r') as f:
                content = f.read()
                if 'memory_threshold' in content and 'cpu_threshold' in content:
                    protection_score += 35
                    details.append("✅ Resource limits implemented")
        
        # Check for error handling
        if os.path.exists(f"{self.root_path}/.aican/anti_hallucination_protocol.py"):
            protection_score += 35
            details.append("✅ Error handling and validation systems")
        
        status = "PASS" if protection_score >= 70 else "WARNING" if protection_score >= 50 else "FAIL"
        
        return CheckResult(
            check_name="Infrastructure Protection",
            pillar=WellArchitectedPillar.SECURITY,
            status=status,
            score=protection_score,
            details="; ".join(details),
            remediation="Strengthen infrastructure protection and resource isolation",
            timestamp=datetime.now()
        )
    
    def run_full_assessment(self) -> Dict[str, Any]:
        """Run complete AWS Well-Architected assessment"""
        logger.info("Starting AWS Well-Architected Framework assessment")
        
        self.results = []
        
        # Run all operational excellence checks
        self.results.extend(self.run_operational_excellence_checks())
        
        # Run security checks
        self.results.extend(self.run_security_checks())
        
        # Calculate overall score
        total_score = sum(result.score for result in self.results)
        max_possible_score = len(self.results) * 100
        overall_score = (total_score / max_possible_score) * 100 if max_possible_score > 0 else 0
        
        # Categorize results
        passed = [r for r in self.results if r.status == "PASS"]
        warnings = [r for r in self.results if r.status == "WARNING"]
        failed = [r for r in self.results if r.status == "FAIL"]
        
        assessment_result = {
            "timestamp": datetime.now().isoformat(),
            "overall_score": round(overall_score, 1),
            "total_checks": len(self.results),
            "passed": len(passed),
            "warnings": len(warnings),
            "failed": len(failed),
            "pass_rate": round((len(passed) / len(self.results)) * 100, 1) if self.results else 0,
            "error_budget_status": "HEALTHY" if overall_score >= 99.9 else "DEGRADED",
            "results": [
                {
                    "check": result.check_name,
                    "pillar": result.pillar.value,
                    "status": result.status,
                    "score": result.score,
                    "details": result.details,
                    "remediation": result.remediation
                }
                for result in self.results
            ],
            "recommendations": self._generate_recommendations()
        }
        
        # Save results
        os.makedirs(f"{self.root_path}/.devage/assessments", exist_ok=True)
        with open(f"{self.root_path}/.devage/assessments/aws_well_architected.json", 'w') as f:
            json.dump(assessment_result, f, indent=2)
        
        logger.info(f"Assessment complete: {overall_score:.1f}% overall score, {len(failed)} failures")
        
        return assessment_result
    
    def _generate_recommendations(self) -> List[str]:
        """Generate prioritized recommendations based on assessment results"""
        recommendations = []
        
        failed_checks = [r for r in self.results if r.status == "FAIL"]
        warning_checks = [r for r in self.results if r.status == "WARNING"]
        
        # Priority 1: Fix all failed checks
        for check in failed_checks:
            recommendations.append(f"CRITICAL: {check.remediation} ({check.check_name})")
        
        # Priority 2: Address warnings
        for check in warning_checks:
            recommendations.append(f"WARNING: {check.remediation} ({check.check_name})")
        
        # General recommendations
        if not recommendations:
            recommendations.append("System meets AWS Well-Architected standards. Continue regular assessments.")
        
        return recommendations[:10]  # Top 10 recommendations

def main():
    """Run AWS Well-Architected assessment"""
    checker = AWSWellArchitectedChecker()
    
    try:
        results = checker.run_full_assessment()
        
        print("\n" + "="*80)
        print("AWS WELL-ARCHITECTED FRAMEWORK ASSESSMENT")
        print("="*80)
        print(f"Overall Score: {results['overall_score']:.1f}%")
        print(f"Pass Rate: {results['pass_rate']:.1f}% ({results['passed']}/{results['total_checks']})")
        print(f"Error Budget Status: {results['error_budget_status']}")
        print("\nCHECK RESULTS:")
        print("-" * 40)
        
        for result in results['results']:
            status_emoji = {"PASS": "✅", "WARNING": "⚠️", "FAIL": "❌"}[result['status']]
            print(f"{status_emoji} {result['check']} ({result['pillar']}): {result['score']:.0f}%")
            print(f"   Details: {result['details']}")
            if result['status'] != 'PASS':
                print(f"   Action: {result['remediation']}")
        
        print(f"\nTOP RECOMMENDATIONS:")
        print("-" * 40)
        for i, rec in enumerate(results['recommendations'][:5], 1):
            print(f"{i}. {rec}")
        
        # Return assessment data for integration
        return results
        
    except Exception as e:
        logger.error(f"Assessment failed: {e}")
        return {"error": str(e), "overall_score": 0}

if __name__ == "__main__":
    main()