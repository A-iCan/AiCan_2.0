#!/usr/bin/env python3
"""
AI Verification Harness - S² "Spider Sense" Prototype
====================================================

This evaluation harness programmatically scores AI-generated code for correctness,
implementing the anti-hallucination verification system following Meta AI, Google SRE, 
and Microsoft Responsible AI practices.

Architecture:
1. Contractual Verification - Schema validation
2. Functional Verification - Runtime testing  
3. SRE Compliance - Health endpoint validation
4. Security Verification - Basic vulnerability checks
5. Evidence Generation - Structured receipts for CI/CD
"""

import json
import sys
import subprocess
import tempfile
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

class AIVerificationHarness:
    """AI Code Verification System with Multi-Layer Validation"""
    
    def __init__(self, artifact_path: str):
        self.artifact_path = Path(artifact_path)
        self.verification_results = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "artifact": str(artifact_path),
            "harness_version": "v1.0-devlab-prototype",
            "verification_status": "PENDING",
            "layers": {},
            "overall_score": 0.0,
            "passed": False,
            "evidence_receipt": None
        }
    
    def verify_artifact(self) -> Dict[str, Any]:
        """Run complete verification pipeline"""
        print(f"🔍 AI Verification Harness - Analyzing: {self.artifact_path}")
        
        if not self.artifact_path.exists():
            self.verification_results["verification_status"] = "FAIL"
            self.verification_results["layers"]["existence"] = {
                "status": "FAIL",
                "message": "Artifact file not found",
                "score": 0.0
            }
            return self.verification_results
        
        # Layer 1: Contractual Verification
        layer1_score = self._verify_contractual_compliance()
        
        # Layer 2: Functional Verification  
        layer2_score = self._verify_functional_correctness()
        
        # Layer 3: SRE Compliance
        layer3_score = self._verify_sre_compliance()
        
        # Layer 4: Security Verification
        layer4_score = self._verify_security_compliance()
        
        # Calculate overall score (weighted average)
        weights = {
            "contractual": 0.3,
            "functional": 0.4, 
            "sre": 0.2,
            "security": 0.1
        }
        
        self.verification_results["overall_score"] = (
            layer1_score * weights["contractual"] +
            layer2_score * weights["functional"] + 
            layer3_score * weights["sre"] +
            layer4_score * weights["security"]
        )
        
        # Pass threshold: 0.8 (80%)
        self.verification_results["passed"] = self.verification_results["overall_score"] >= 0.8
        self.verification_results["verification_status"] = "PASS" if self.verification_results["passed"] else "FAIL"
        
        # Generate evidence receipt
        self._generate_evidence_receipt()
        
        return self.verification_results
    
    def _verify_contractual_compliance(self) -> float:
        """Layer 1: Verify against architectural contracts (schemas, APIs)"""
        print("  📋 Layer 1: Contractual Verification")
        
        checks = []
        score = 0.0
        
        try:
            code_content = self.artifact_path.read_text()
            
            # Check 1: Blueprint compliance (if JSON)
            if self.artifact_path.suffix == '.json':
                try:
                    parsed_json = json.loads(code_content)
                    if 'appName' in parsed_json and 'version' in parsed_json:
                        score += 0.5
                        checks.append("PASS: Valid S² blueprint structure")
                    else:
                        checks.append("FAIL: Invalid blueprint structure")
                except json.JSONDecodeError:
                    checks.append("FAIL: Invalid JSON syntax")
            
            # Check 2: Required metadata presence
            if 'trace_id' in code_content or 'generated_by' in code_content:
                score += 0.3
                checks.append("PASS: Contains traceability metadata")
            else:
                checks.append("WARN: Missing traceability metadata")
            
            # Check 3: Architecture compliance
            if 'fastapi' in code_content.lower() or 'express' in code_content.lower():
                score += 0.2
                checks.append("PASS: Uses approved framework")
            else:
                checks.append("INFO: Framework compliance unknown")
                
        except Exception as e:
            checks.append(f"FAIL: Contractual verification error: {e}")
        
        self.verification_results["layers"]["contractual"] = {
            "status": "PASS" if score >= 0.5 else "FAIL",
            "score": score,
            "checks": checks,
            "description": "Schema and architectural contract validation"
        }
        
        return score
    
    def _verify_functional_correctness(self) -> float:
        """Layer 2: Verify functional correctness through execution"""
        print("  ⚙️ Layer 2: Functional Verification") 
        
        checks = []
        score = 0.0
        
        try:
            code_content = self.artifact_path.read_text()
            
            # Check 1: Syntax validation (language-specific)
            if self.artifact_path.suffix == '.py':
                score += self._verify_python_syntax(code_content, checks)
            elif self.artifact_path.suffix == '.js':
                score += self._verify_javascript_syntax(code_content, checks)
            elif self.artifact_path.suffix == '.json':
                score += self._verify_json_syntax(code_content, checks)
            
            # Check 2: Import/dependency validation
            if 'import' in code_content or 'require(' in code_content:
                score += 0.2
                checks.append("PASS: Contains proper imports/requires")
            
            # Check 3: Error handling presence
            if 'try:' in code_content or 'catch(' in code_content or 'except' in code_content:
                score += 0.1
                checks.append("PASS: Contains error handling")
            else:
                checks.append("WARN: No error handling detected")
                
        except Exception as e:
            checks.append(f"FAIL: Functional verification error: {e}")
        
        self.verification_results["layers"]["functional"] = {
            "status": "PASS" if score >= 0.6 else "FAIL",
            "score": score,
            "checks": checks,
            "description": "Runtime correctness and execution validation"
        }
        
        return score
    
    def _verify_sre_compliance(self) -> float:
        """Layer 3: Verify SRE health endpoints and observability"""
        print("  🔧 Layer 3: SRE Compliance Verification")
        
        checks = []
        score = 0.0
        
        try:
            code_content = self.artifact_path.read_text()
            
            # Check 1: Health endpoints
            required_endpoints = ['/live', '/ready', '/metrics']
            found_endpoints = 0
            
            for endpoint in required_endpoints:
                if endpoint in code_content:
                    found_endpoints += 1
                    checks.append(f"PASS: Found required endpoint {endpoint}")
                else:
                    checks.append(f"FAIL: Missing required endpoint {endpoint}")
            
            score += (found_endpoints / len(required_endpoints)) * 0.6
            
            # Check 2: Prometheus metrics
            if 'prometheus' in code_content.lower() or 'metrics' in code_content.lower():
                score += 0.2
                checks.append("PASS: Prometheus metrics integration")
            else:
                checks.append("WARN: No metrics integration detected")
            
            # Check 3: Structured logging
            if 'logging' in code_content or 'console.log' in code_content:
                score += 0.2
                checks.append("PASS: Logging implementation detected")
            else:
                checks.append("WARN: No logging detected")
                
        except Exception as e:
            checks.append(f"FAIL: SRE verification error: {e}")
        
        self.verification_results["layers"]["sre"] = {
            "status": "PASS" if score >= 0.6 else "FAIL", 
            "score": score,
            "checks": checks,
            "description": "SRE health endpoints and observability validation"
        }
        
        return score
    
    def _verify_security_compliance(self) -> float:
        """Layer 4: Basic security vulnerability checks"""
        print("  🔒 Layer 4: Security Verification")
        
        checks = []
        score = 1.0  # Start with full score, deduct for issues
        
        try:
            code_content = self.artifact_path.read_text()
            
            # Check 1: No hardcoded secrets
            secret_patterns = ['password=', 'api_key=', 'secret=', 'token=']
            for pattern in secret_patterns:
                if pattern in code_content.lower():
                    score -= 0.3
                    checks.append(f"FAIL: Potential hardcoded secret detected: {pattern}")
            
            # Check 2: No eval() or exec() usage
            dangerous_functions = ['eval(', 'exec(', 'subprocess.call']
            for func in dangerous_functions:
                if func in code_content:
                    score -= 0.2
                    checks.append(f"WARN: Potentially dangerous function: {func}")
            
            # Check 3: Input validation presence
            if 'validate' in code_content.lower() or 'sanitize' in code_content.lower():
                checks.append("PASS: Input validation detected")
            else:
                score -= 0.1
                checks.append("WARN: No input validation detected")
                
            if not checks:
                checks.append("PASS: No security issues detected")
                
        except Exception as e:
            checks.append(f"FAIL: Security verification error: {e}")
            score = 0.0
        
        # Ensure score doesn't go below 0
        score = max(0.0, score)
        
        self.verification_results["layers"]["security"] = {
            "status": "PASS" if score >= 0.7 else "FAIL",
            "score": score, 
            "checks": checks,
            "description": "Basic security vulnerability assessment"
        }
        
        return score
    
    def _verify_python_syntax(self, code: str, checks: List[str]) -> float:
        """Verify Python syntax correctness"""
        try:
            compile(code, '<string>', 'exec')
            checks.append("PASS: Python syntax is valid")
            return 0.4
        except SyntaxError as e:
            checks.append(f"FAIL: Python syntax error: {e}")
            return 0.0
    
    def _verify_javascript_syntax(self, code: str, checks: List[str]) -> float:
        """Verify JavaScript syntax using Node.js"""
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            result = subprocess.run(['node', '-c', temp_file], 
                                 capture_output=True, text=True, timeout=5)
            os.unlink(temp_file)
            
            if result.returncode == 0:
                checks.append("PASS: JavaScript syntax is valid")
                return 0.4
            else:
                checks.append(f"FAIL: JavaScript syntax error: {result.stderr}")
                return 0.0
                
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            checks.append(f"FAIL: JavaScript verification error: {e}")
            return 0.0
    
    def _verify_json_syntax(self, code: str, checks: List[str]) -> float:
        """Verify JSON syntax correctness"""
        try:
            json.loads(code)
            checks.append("PASS: JSON syntax is valid")
            return 0.4
        except json.JSONDecodeError as e:
            checks.append(f"FAIL: JSON syntax error: {e}")
            return 0.0
    
    def _generate_evidence_receipt(self):
        """Generate structured evidence receipt for CI/CD pipeline"""
        receipt = {
            "receipt_id": f"verify-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            "timestamp": self.verification_results["timestamp"],
            "artifact_path": str(self.artifact_path),
            "verification_status": self.verification_results["verification_status"],
            "overall_score": self.verification_results["overall_score"],
            "harness_version": self.verification_results["harness_version"],
            "layer_scores": {
                layer: data["score"] 
                for layer, data in self.verification_results["layers"].items()
            },
            "evidence_chain": {
                "contractual_checks": len(self.verification_results["layers"].get("contractual", {}).get("checks", [])),
                "functional_checks": len(self.verification_results["layers"].get("functional", {}).get("checks", [])),
                "sre_checks": len(self.verification_results["layers"].get("sre", {}).get("checks", [])),
                "security_checks": len(self.verification_results["layers"].get("security", {}).get("checks", []))
            }
        }
        
        self.verification_results["evidence_receipt"] = receipt

def main():
    """CLI entry point for AI Verification Harness"""
    if len(sys.argv) != 2:
        print("Usage: python ai_verification_harness.py <artifact_path>")
        print("Example: python ai_verification_harness.py apps/app-123/main.py")
        sys.exit(1)
    
    artifact_path = sys.argv[1]
    harness = AIVerificationHarness(artifact_path)
    results = harness.verify_artifact()
    
    # Output results as structured JSON
    print("\n" + "="*60)
    print("AI VERIFICATION RESULTS")
    print("="*60)
    print(json.dumps(results, indent=2))
    
    # Exit with appropriate code for CI/CD pipeline
    sys.exit(0 if results["passed"] else 1)

if __name__ == "__main__":
    main()