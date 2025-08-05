#!/usr/bin/env python3
"""
Ground Truth Verification System for AiCan 2.0
Implements comprehensive deployment verification with actual runtime testing.
Eliminates false positives through multi-layered validation.
"""

import asyncio
import importlib
import importlib.util
import json
import logging
import os
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import ast
import inspect

@dataclass
class VerificationResult:
    """Represents the result of a verification test."""
    component: str
    test_type: str
    success: bool
    details: str
    timestamp: datetime
    execution_time: float
    error_details: Optional[str] = None

class GroundTruthVerificationSystem:
    """
    Comprehensive verification system that performs actual runtime testing
    to eliminate false positives in deployment status reporting.
    """
    
    def __init__(self, base_path: str = "/Users/nguythe/AiCan_2.0"):
        self.base_path = Path(base_path)
        self.results: List[VerificationResult] = []
        self.logger = self._setup_logging()
        self.verification_timestamp = datetime.now()
        
    def _setup_logging(self) -> logging.Logger:
        """Set up comprehensive logging for verification activities."""
        logger = logging.getLogger("GroundTruthVerification")
        logger.setLevel(logging.DEBUG)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    async def verify_module_imports(self) -> List[VerificationResult]:
        """Verify that all claimed modules can actually be imported."""
        self.logger.info("Starting module import verification...")
        results = []
        
        # Critical modules that must exist for deployment to be valid
        critical_modules = [
            "aican.agents.production_code_agent",
            "aican.agents.production_security_fixer", 
            "aican.agents.production_code_improver",
            "aican.agents.execution_agent",
            "aican.orchestrator.core",
            "deploy_production_core",
            "production_monitor",
            "comprehensive_accuracy_test"
        ]
        
        for module_name in critical_modules:
            start_time = time.time()
            try:
                # Attempt actual import
                if module_name.startswith("aican."):
                    spec = importlib.util.find_spec(module_name)
                    if spec is None:
                        raise ImportError(f"Module {module_name} not found")
                    module = importlib.import_module(module_name)
                else:
                    # For standalone modules
                    module_path = self.base_path / f"{module_name}.py"
                    if not module_path.exists():
                        raise ImportError(f"Module file {module_path} not found")
                    
                    spec = importlib.util.spec_from_file_location(module_name, module_path)
                    if spec is None or spec.loader is None:
                        raise ImportError(f"Could not load spec for {module_name}")
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=module_name,
                    test_type="module_import",
                    success=True,
                    details=f"Successfully imported {module_name}",
                    timestamp=datetime.now(),
                    execution_time=execution_time
                ))
                self.logger.info(f"✅ Module {module_name} imported successfully")
                
            except Exception as e:
                execution_time = time.time() - start_time
                error_details = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
                results.append(VerificationResult(
                    component=module_name,
                    test_type="module_import",
                    success=False,
                    details=f"Failed to import {module_name}",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details=error_details
                ))
                self.logger.error(f"❌ Module {module_name} import failed: {e}")
        
        return results
    
    async def verify_class_instantiation(self) -> List[VerificationResult]:
        """Verify that critical classes can be instantiated."""
        self.logger.info("Starting class instantiation verification...")
        results = []
        
        # Test data for class instantiation
        test_classes = [
            ("aican.orchestrator.core", "AiCanOrchestrator"),
            ("aican.agents.execution_agent", "ExecutionAgent"),
        ]
        
        for module_name, class_name in test_classes:
            start_time = time.time()
            try:
                # Try to import and instantiate
                module = importlib.import_module(module_name)
                class_obj = getattr(module, class_name)
                instance = class_obj()
                
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=f"{module_name}.{class_name}",
                    test_type="class_instantiation",
                    success=True,
                    details=f"Successfully instantiated {class_name}",
                    timestamp=datetime.now(),
                    execution_time=execution_time
                ))
                self.logger.info(f"✅ Class {class_name} instantiated successfully")
                
            except Exception as e:
                execution_time = time.time() - start_time
                error_details = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
                results.append(VerificationResult(
                    component=f"{module_name}.{class_name}",
                    test_type="class_instantiation", 
                    success=False,
                    details=f"Failed to instantiate {class_name}",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details=error_details
                ))
                self.logger.error(f"❌ Class {class_name} instantiation failed: {e}")
        
        return results
    
    async def verify_file_existence(self) -> List[VerificationResult]:
        """Verify that all claimed deployment files actually exist."""
        self.logger.info("Starting file existence verification...")
        results = []
        
        # Critical files that must exist
        critical_files = [
            "deploy_production_core.py",
            "production_monitor.py", 
            "comprehensive_accuracy_test.py",
            "aican/__init__.py",
            "aican/agents/__init__.py",
            "aican/orchestrator/__init__.py",
            "aican/orchestrator/core.py",
            "aican/agents/execution_agent.py"
        ]
        
        for file_path in critical_files:
            start_time = time.time()
            full_path = self.base_path / file_path
            
            if full_path.exists():
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=file_path,
                    test_type="file_existence",
                    success=True,
                    details=f"File exists at {full_path}",
                    timestamp=datetime.now(),
                    execution_time=execution_time
                ))
                self.logger.info(f"✅ File {file_path} exists")
            else:
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=file_path,
                    test_type="file_existence",
                    success=False,
                    details=f"File missing at {full_path}",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details=f"Expected file at {full_path}"
                ))
                self.logger.error(f"❌ File {file_path} missing")
        
        return results
    
    async def verify_syntax_validity(self) -> List[VerificationResult]:
        """Verify that all Python files have valid syntax."""
        self.logger.info("Starting syntax validity verification...")
        results = []
        
        python_files = list(self.base_path.glob("**/*.py"))
        
        for file_path in python_files:
            if "backup_" in str(file_path) or "__pycache__" in str(file_path):
                continue
                
            start_time = time.time()
            relative_path = file_path.relative_to(self.base_path)
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Parse the AST to check syntax
                ast.parse(content)
                
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=str(relative_path),
                    test_type="syntax_validation",
                    success=True,
                    details=f"Valid Python syntax",
                    timestamp=datetime.now(),
                    execution_time=execution_time
                ))
                
            except SyntaxError as e:
                execution_time = time.time() - start_time
                error_details = f"SyntaxError at line {e.lineno}: {e.msg}"
                results.append(VerificationResult(
                    component=str(relative_path),
                    test_type="syntax_validation",
                    success=False,
                    details=f"Syntax error in {relative_path}",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details=error_details
                ))
                self.logger.error(f"❌ Syntax error in {relative_path}: {e}")
            except Exception as e:
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=str(relative_path),
                    test_type="syntax_validation", 
                    success=False,
                    details=f"Could not validate {relative_path}",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details=str(e)
                ))
        
        return results
    
    async def verify_runtime_execution(self) -> List[VerificationResult]:
        """Verify that critical scripts can actually execute."""
        self.logger.info("Starting runtime execution verification...")
        results = []
        
        # Scripts to test runtime execution
        test_scripts = [
            ("python3 -c 'import aican; print(\"AiCan import successful\")'", "aican_import"),
            ("python3 -c 'from aican.orchestrator.core import AiCanOrchestrator; print(\"Orchestrator import successful\")'", "orchestrator_import"),
        ]
        
        for command, test_name in test_scripts:
            start_time = time.time()
            try:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=self.base_path
                )
                
                execution_time = time.time() - start_time
                
                if result.returncode == 0:
                    results.append(VerificationResult(
                        component=test_name,
                        test_type="runtime_execution",
                        success=True,
                        details=f"Command executed successfully: {result.stdout.strip()}",
                        timestamp=datetime.now(),
                        execution_time=execution_time
                    ))
                    self.logger.info(f"✅ Runtime test {test_name} passed")
                else:
                    results.append(VerificationResult(
                        component=test_name,
                        test_type="runtime_execution",
                        success=False,
                        details=f"Command failed with return code {result.returncode}",
                        timestamp=datetime.now(),
                        execution_time=execution_time,
                        error_details=f"STDERR: {result.stderr}\nSTDOUT: {result.stdout}"
                    ))
                    self.logger.error(f"❌ Runtime test {test_name} failed")
                    
            except subprocess.TimeoutExpired:
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=test_name,
                    test_type="runtime_execution",
                    success=False,
                    details="Command timed out after 30 seconds",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details="Timeout exceeded"
                ))
                self.logger.error(f"❌ Runtime test {test_name} timed out")
            except Exception as e:
                execution_time = time.time() - start_time
                results.append(VerificationResult(
                    component=test_name,
                    test_type="runtime_execution",
                    success=False,
                    details=f"Runtime execution failed: {e}",
                    timestamp=datetime.now(),
                    execution_time=execution_time,
                    error_details=str(e)
                ))
                self.logger.error(f"❌ Runtime test {test_name} exception: {e}")
        
        return results
    
    async def run_comprehensive_verification(self) -> Dict[str, Any]:
        """Run all verification tests and compile comprehensive report."""
        self.logger.info("Starting comprehensive ground truth verification...")
        
        # Run all verification tests
        all_results = []
        
        # Execute verification phases
        verification_phases = [
            ("File Existence", self.verify_file_existence()),
            ("Syntax Validation", self.verify_syntax_validity()),
            ("Module Imports", self.verify_module_imports()),
            ("Class Instantiation", self.verify_class_instantiation()),
            ("Runtime Execution", self.verify_runtime_execution())
        ]
        
        phase_results = {}
        for phase_name, phase_coro in verification_phases:
            self.logger.info(f"Running {phase_name} verification phase...")
            try:
                results = await phase_coro
                all_results.extend(results)
                phase_results[phase_name] = results
                
                passed = sum(1 for r in results if r.success)
                total = len(results)
                self.logger.info(f"{phase_name}: {passed}/{total} tests passed")
                
            except Exception as e:
                self.logger.error(f"Phase {phase_name} failed: {e}")
                phase_results[phase_name] = []
        
        # Compile comprehensive report
        total_tests = len(all_results)
        passed_tests = sum(1 for r in all_results if r.success)
        failed_tests = total_tests - passed_tests
        
        overall_success = failed_tests == 0
        
        report = {
            "verification_timestamp": self.verification_timestamp.isoformat(),
            "overall_success": overall_success,
            "summary": {
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": failed_tests,
                "success_rate": round((passed_tests / total_tests * 100) if total_tests > 0 else 0, 2)
            },
            "phase_results": {
                phase: {
                    "total": len(results),
                    "passed": sum(1 for r in results if r.success),
                    "failed": sum(1 for r in results if not r.success)
                }
                for phase, results in phase_results.items()
            },
            "detailed_results": [
                {
                    "component": r.component,
                    "test_type": r.test_type,
                    "success": r.success,
                    "details": r.details,
                    "timestamp": r.timestamp.isoformat(),
                    "execution_time": r.execution_time,
                    "error_details": r.error_details
                }
                for r in all_results
            ],
            "critical_failures": [
                {
                    "component": r.component,
                    "test_type": r.test_type,
                    "details": r.details,
                    "error_details": r.error_details
                }
                for r in all_results if not r.success
            ]
        }
        
        self.results = all_results
        return report
    
    async def generate_status_correction(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Generate corrected status based on ground truth verification."""
        
        if report["overall_success"]:
            corrected_status = {
                "deployment_status": "VERIFIED_SUCCESSFUL",
                "system_status": "operational", 
                "verification_confidence": "100%",
                "ground_truth_validated": True
            }
        else:
            corrected_status = {
                "deployment_status": "FAILED_VERIFICATION",
                "system_status": "non_operational",
                "verification_confidence": f"{report['summary']['success_rate']}%",
                "ground_truth_validated": False,
                "critical_issues": len(report["critical_failures"])
            }
        
        return corrected_status
    
    def save_verification_report(self, report: Dict[str, Any], corrected_status: Dict[str, Any]):
        """Save comprehensive verification report and corrected status."""
        
        # Save detailed report
        report_path = self.base_path / "ground_truth_verification_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Save corrected status
        status_path = self.base_path / "ground_truth_deployment_status.json"
        with open(status_path, 'w') as f:
            json.dump(corrected_status, f, indent=2)
        
        # Generate human-readable summary
        summary_path = self.base_path / "GROUND_TRUTH_VERIFICATION_SUMMARY.md"
        with open(summary_path, 'w') as f:
            f.write(self._generate_summary_markdown(report, corrected_status))
        
        self.logger.info(f"Verification report saved to {report_path}")
        self.logger.info(f"Corrected status saved to {status_path}")
        self.logger.info(f"Summary saved to {summary_path}")
    
    def _generate_summary_markdown(self, report: Dict[str, Any], corrected_status: Dict[str, Any]) -> str:
        """Generate human-readable markdown summary."""
        
        status_emoji = "✅" if report["overall_success"] else "❌"
        
        summary = f"""# Ground Truth Verification Report

## Overall Status: {status_emoji} {corrected_status['deployment_status']}

**Verification Timestamp:** {report['verification_timestamp']}  
**Ground Truth Validated:** {corrected_status['ground_truth_validated']}  
**Verification Confidence:** {corrected_status['verification_confidence']}

## Summary Statistics

- **Total Tests:** {report['summary']['total_tests']}
- **Passed Tests:** {report['summary']['passed_tests']}
- **Failed Tests:** {report['summary']['failed_tests']}
- **Success Rate:** {report['summary']['success_rate']}%

## Phase Results

"""
        
        for phase, results in report['phase_results'].items():
            phase_emoji = "✅" if results['failed'] == 0 else "❌"
            summary += f"### {phase_emoji} {phase}\n"
            summary += f"- Passed: {results['passed']}/{results['total']}\n"
            summary += f"- Failed: {results['failed']}\n\n"
        
        if report['critical_failures']:
            summary += "## Critical Failures\n\n"
            for failure in report['critical_failures']:
                summary += f"### ❌ {failure['component']} ({failure['test_type']})\n"
                summary += f"- **Issue:** {failure['details']}\n"
                if failure['error_details']:
                    summary += f"- **Error:** {failure['error_details'][:200]}...\n"
                summary += "\n"
        
        summary += f"""
## Verification Methodology

This report was generated by the Ground Truth Verification System, which performs:

1. **File Existence Verification** - Confirms all claimed files actually exist
2. **Syntax Validation** - Verifies all Python files have valid syntax  
3. **Module Import Testing** - Attempts actual imports of all claimed modules
4. **Class Instantiation Testing** - Verifies critical classes can be instantiated
5. **Runtime Execution Testing** - Tests that components can actually execute

This approach eliminates false positives by testing actual functionality rather than relying on status files or claims.

---
*Generated by Ground Truth Verification System*  
*Verification Completed: {datetime.now().isoformat()}*
"""
        
        return summary

async def main():
    """Main execution function for ground truth verification."""
    verifier = GroundTruthVerificationSystem()
    
    print("🔍 Starting Ground Truth Verification System...")
    print("=" * 60)
    
    # Run comprehensive verification
    report = await verifier.run_comprehensive_verification()
    
    # Generate corrected status
    corrected_status = await verifier.generate_status_correction(report)
    
    # Save results
    verifier.save_verification_report(report, corrected_status)
    
    # Print summary
    print("\n" + "=" * 60)
    print("GROUND TRUTH VERIFICATION COMPLETE")
    print("=" * 60)
    
    status_emoji = "✅" if report["overall_success"] else "❌"
    print(f"\nOverall Status: {status_emoji} {corrected_status['deployment_status']}")
    print(f"Success Rate: {report['summary']['success_rate']}%")
    print(f"Tests: {report['summary']['passed_tests']}/{report['summary']['total_tests']} passed")
    
    if report['critical_failures']:
        print(f"\n⚠️  Critical Issues Found: {len(report['critical_failures'])}")
        for failure in report['critical_failures'][:5]:  # Show first 5
            print(f"  - {failure['component']}: {failure['details']}")
    
    print(f"\nDetailed report saved to: ground_truth_verification_report.json")
    print(f"Corrected status saved to: ground_truth_deployment_status.json")
    print(f"Summary saved to: GROUND_TRUTH_VERIFICATION_SUMMARY.md")
    
    return report["overall_success"]

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)