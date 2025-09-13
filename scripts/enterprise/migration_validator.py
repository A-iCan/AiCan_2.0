#!/usr/bin/env python3
"""
Enterprise Migration Validator - Tu Agent Orchestration Framework
Validates the S² transformation from multi-lane to 5-lane enterprise architecture.
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Any

class EnterpriseMigrationValidator:
    """Validates S² enterprise transformation following MANU execution-first principles"""
    
    def __init__(self):
        self.repo_root = Path.cwd()
        self.s2_coordination = self.repo_root / ".s2_coordination"
        self.migration_status_file = self.s2_coordination / "migration_status.json"
        self.validation_results = {
            "timestamp": datetime.now().isoformat(),
            "validator": "EnterpriseMigrationValidator",
            "overall_status": "unknown",
            "validations": {},
            "enterprise_compliance": {},
            "rollback_ready": False
        }
    
    def validate_schema_migration(self) -> Tuple[bool, str]:
        """Validate schema files exist and have correct enterprise structure"""
        try:
            # Check enterprise schema exists
            enterprise_schema_path = self.s2_coordination / "enterprise_schema.json"
            if not enterprise_schema_path.exists():
                return False, "enterprise_schema.json not found"
            
            # Check schema v2.0 migration
            schema_path = self.s2_coordination / "schema.json"
            if not schema_path.exists():
                return False, "schema.json not found"
            
            with open(schema_path) as f:
                schema = json.load(f)
            
            # Validate enterprise lanes structure
            expected_lanes = ["T1.Tu", "T2.DevArch", "T3.DevAge", "T4.DevOps", "T5.DevLabs"]
            actual_lanes = list(schema.get("lanes", {}).keys())
            
            if not all(lane in actual_lanes for lane in expected_lanes):
                return False, f"Missing enterprise lanes. Expected: {expected_lanes}, Got: {actual_lanes}"
            
            # Validate version upgrade
            if schema.get("version") != "2.0":
                return False, f"Schema version not upgraded. Got: {schema.get('version')}"
            
            return True, "Schema migration validated successfully"
            
        except Exception as e:
            return False, f"Schema validation error: {e}"
    
    def validate_bootstrap_upgrade(self) -> Tuple[bool, str]:
        """Validate enterprise bootstrap script exists and is executable"""
        try:
            bootstrap_path = self.repo_root / "s2_enterprise_bootstrap_v80.sh"
            
            if not bootstrap_path.exists():
                return False, "Enterprise bootstrap script not found"
            
            if not bootstrap_path.is_file():
                return False, "Bootstrap path is not a file"
            
            # Check if executable
            if not bootstrap_path.stat().st_mode & 0o111:
                return False, "Bootstrap script is not executable"
            
            # Basic syntax check
            result = subprocess.run(
                ["bash", "-n", str(bootstrap_path)], 
                capture_output=True, text=True
            )
            
            if result.returncode != 0:
                return False, f"Bootstrap syntax error: {result.stderr}"
            
            return True, "Enterprise bootstrap validated successfully"
            
        except Exception as e:
            return False, f"Bootstrap validation error: {e}"
    
    def validate_lane_architecture(self) -> Tuple[bool, str]:
        """Validate enterprise lane architecture compliance"""
        try:
            # Check if each lane has its designated role and pattern
            enterprise_schema_path = self.s2_coordination / "enterprise_schema.json"
            
            if not enterprise_schema_path.exists():
                return False, "Enterprise schema not found for lane validation"
            
            with open(enterprise_schema_path) as f:
                schema = json.load(f)
            
            lanes = schema.get("lanes", {})
            required_patterns = {
                "T1_Tu": "OpenAI-style",
                "T2_DevArch": "Google-style", 
                "T3_DevAge": "Meta-style",
                "T4_DevOps": "AWS-style",
                "T5_DevLabs": "Apple-style"
            }
            
            for lane_key, expected_pattern in required_patterns.items():
                if lane_key not in lanes:
                    return False, f"Lane {lane_key} not found in enterprise schema"
                
                lane_data = lanes[lane_key]
                if "patterns" not in lane_data or expected_pattern not in str(lane_data["patterns"]):
                    return False, f"Lane {lane_key} missing {expected_pattern} pattern"
            
            return True, "Enterprise lane architecture validated"
            
        except Exception as e:
            return False, f"Lane architecture validation error: {e}"
    
    def validate_migration_tracking(self) -> Tuple[bool, str]:
        """Validate migration status tracking is functioning"""
        try:
            if not self.migration_status_file.exists():
                return False, "Migration status file not found"
            
            with open(self.migration_status_file) as f:
                migration_status = json.load(f)
            
            # Check required fields
            required_fields = ["migration_id", "status", "phases", "enterprise_lanes"]
            for field in required_fields:
                if field not in migration_status:
                    return False, f"Migration status missing field: {field}"
            
            # Check if phases are tracked
            phases = migration_status.get("phases", {})
            if len(phases) < 2:  # Should have at least 2 phases completed
                return False, f"Insufficient migration phases tracked: {len(phases)}"
            
            return True, "Migration tracking validated successfully"
            
        except Exception as e:
            return False, f"Migration tracking validation error: {e}"
    
    def validate_enterprise_compliance(self) -> Dict[str, Any]:
        """Validate MANU enterprise compliance requirements"""
        compliance = {
            "solid_principles": False,
            "execution_first_testing": False,
            "approval_chain": False,
            "resource_protection": False
        }
        
        try:
            # Check for SOLID compliance tools
            solid_checker = self.repo_root / "scripts" / "architecture" / "solid_checker.py"
            if solid_checker.exists():
                compliance["solid_principles"] = True
            
            # Check for Tu approval system
            tu_approve = self.repo_root / "bin" / "tu-approve"
            if tu_approve.exists():
                compliance["approval_chain"] = True
            
            # Check for resource monitoring
            resource_monitor = self.repo_root / "scripts" / "enterprise" / "resource_monitor.sh"
            if resource_monitor.exists():
                compliance["resource_protection"] = True
            
            # Check for test suites (execution-first principle)
            test_files = list(self.repo_root.rglob("test_*.py"))
            if len(test_files) > 0:
                compliance["execution_first_testing"] = True
            
        except Exception as e:
            print(f"Enterprise compliance check error: {e}")
        
        return compliance
    
    def validate_operational_continuity(self) -> Tuple[bool, str]:
        """Validate that existing operations are maintained during migration"""
        try:
            # Check if key services are still accessible
            service_checks = {
                "s2_core": self.repo_root / ".devage" / "services" / "s2-core",
                "coordination": self.s2_coordination,
                "state_tracking": self.repo_root / "state" / "gps"
            }
            
            failed_services = []
            for service_name, service_path in service_checks.items():
                if not service_path.exists():
                    failed_services.append(service_name)
            
            if failed_services:
                return False, f"Critical services missing: {', '.join(failed_services)}"
            
            return True, "Operational continuity validated"
            
        except Exception as e:
            return False, f"Operational continuity check error: {e}"
    
    def run_full_validation(self) -> Dict[str, Any]:
        """Execute complete enterprise migration validation suite"""
        print("🔍 Tu Agent: Running Enterprise Migration Validation...")
        
        validations = [
            ("schema_migration", self.validate_schema_migration),
            ("bootstrap_upgrade", self.validate_bootstrap_upgrade), 
            ("lane_architecture", self.validate_lane_architecture),
            ("migration_tracking", self.validate_migration_tracking),
            ("operational_continuity", self.validate_operational_continuity)
        ]
        
        passed_count = 0
        total_count = len(validations)
        
        for validation_name, validation_func in validations:
            try:
                success, message = validation_func()
                self.validation_results["validations"][validation_name] = {
                    "passed": success,
                    "message": message,
                    "timestamp": datetime.now().isoformat()
                }
                
                if success:
                    passed_count += 1
                    print(f"  ✅ {validation_name}: {message}")
                else:
                    print(f"  ❌ {validation_name}: {message}")
                    
            except Exception as e:
                self.validation_results["validations"][validation_name] = {
                    "passed": False,
                    "message": f"Validation failed with exception: {e}",
                    "timestamp": datetime.now().isoformat()
                }
                print(f"  ❌ {validation_name}: Validation failed with exception: {e}")
        
        # Enterprise compliance check
        compliance = self.validate_enterprise_compliance()
        self.validation_results["enterprise_compliance"] = compliance
        compliance_score = sum(compliance.values()) / len(compliance) * 100
        
        print(f"\n📊 Enterprise Compliance Score: {compliance_score:.1f}%")
        for requirement, status in compliance.items():
            status_icon = "✅" if status else "❌"
            print(f"  {status_icon} {requirement}: {'Compliant' if status else 'Non-compliant'}")
        
        # Overall assessment
        validation_percentage = (passed_count / total_count) * 100
        overall_success = validation_percentage >= 80 and compliance_score >= 75
        
        self.validation_results["overall_status"] = "passed" if overall_success else "failed"
        self.validation_results["validation_percentage"] = validation_percentage
        self.validation_results["compliance_score"] = compliance_score
        self.validation_results["rollback_ready"] = not overall_success
        
        print(f"\n🎯 Migration Validation Results:")
        print(f"   Validations Passed: {passed_count}/{total_count} ({validation_percentage:.1f}%)")
        print(f"   Enterprise Compliance: {compliance_score:.1f}%")
        print(f"   Overall Status: {'✅ PASSED' if overall_success else '❌ FAILED'}")
        
        if not overall_success:
            print(f"   🔄 Rollback Recommended: {self.validation_results['rollback_ready']}")
        
        return self.validation_results
    
    def save_validation_report(self) -> str:
        """Save validation results to file"""
        report_path = self.s2_coordination / "enterprise_validation_report.json"
        
        with open(report_path, 'w') as f:
            json.dump(self.validation_results, f, indent=2)
        
        return str(report_path)

def main():
    """Main validation entry point"""
    validator = EnterpriseMigrationValidator()
    results = validator.run_full_validation()
    report_path = validator.save_validation_report()
    
    print(f"\n📋 Validation report saved: {report_path}")
    
    # Exit with appropriate code for CI/CD integration
    exit_code = 0 if results["overall_status"] == "passed" else 1
    sys.exit(exit_code)

if __name__ == "__main__":
    main()